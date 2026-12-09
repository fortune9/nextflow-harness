import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { stdin, stdout } from 'node:process';
import { createInterface } from 'node:readline/promises';
import { checkSpec } from './check.mjs';
import { writeProject } from './project.mjs';
import { listRecipes } from './recipes.mjs';
import { validateSpec } from './spec.mjs';

const providers = {
  openai: { name: 'OpenAI', api: 'responses', credentials: { apiKeyEnv: 'OPENAI_API_KEY', storage: 'memory' } },
  anthropic: { name: 'Anthropic', api: 'anthropic', credentials: { apiKeyEnv: 'ANTHROPIC_API_KEY', storage: 'memory' } },
  ollama: { name: 'Ollama', api: 'chat-completions', baseUrl: 'http://127.0.0.1:11434/v1' },
};

const specArgument = {
  type: 'object',
  properties: { spec_json: { type: 'string', description: 'Complete draft spec serialized as JSON.' } },
  required: ['spec_json'],
  additionalProperties: false,
};

function parseSpec(json) {
  try {
    const spec = JSON.parse(json);
    return { spec, validation: validateSpec(spec) };
  } catch {
    return { validation: { valid: false, diagnostics: [{ path: '$', message: 'Provide valid JSON.' }] } };
  }
}

export async function runChat({ harness, provider, model, destination, prompt, print, signal }) {
  let proposal;
  await harness.setModelProvider(provider);
  await harness.registerTools({ namespace: 'nextflow', tools: {
    recipes: {
      description: 'List the reviewed module recipes.',
      inputSchema: { type: 'object', properties: {}, additionalProperties: false },
      execute: () => listRecipes(),
    },
    validate_spec: {
      description: 'Validate a draft spec and return field-level diagnostics.',
      inputSchema: specArgument,
      execute: ({ spec_json }) => parseSpec(spec_json).validation,
    },
    propose_spec: {
      description: 'Present the completed draft to the CLI user for approval. This writes no project files.',
      inputSchema: specArgument,
      execute: ({ spec_json }) => {
        const { spec, validation } = parseSpec(spec_json);
        proposal = validation.valid ? spec : undefined;
        return validation;
      },
    },
  } });
  const instructions = await readFile(new URL('../skills/nextflow-author/SKILL.md', import.meta.url), 'utf8');
  const agent = harness.createAgent({
    name: 'nextflow-author-v1',
    instructions: instructions.split('## Shell commands for host agents')[0] +
      '\nUse the registered Nextflow tools. Ask incomplete questions in your reply. When the requirements are complete, call propose_spec. The terminal collects approval, renders the project, and runs the checker.',
    defaultModel: { provider: provider.name, name: model },
    tools: ['nextflow.recipes', 'nextflow.validate_spec', 'nextflow.propose_spec'],
    approvals: { mode: 'never' },
    planning: false, memory: false, scheduling: false,
    builtinTools: { askUser: false, readHistory: false },
  });
  await agent.ready();
  const session = await agent.newSession({ workspace: dirname(destination), scratch: false });
  const cancel = () => { void session.cancel().catch(() => {}); };
  signal.addEventListener('abort', cancel, { once: true });
  try {
    while (!signal.aborted) {
      const message = await prompt('You> ');
      if (message.trim() === '/quit') return;
      if (!message.trim()) continue;
      proposal = undefined;
      const run = await session.send(message);
      for await (const event of run.events()) {
        signal.throwIfAborted();
        if (event.event.type === 'tool_started') print('Checking pipeline requirements…');
      }
      const result = await run.result();
      if (result.status !== 'completed') throw new Error(`Agent run ended with status ${result.status}.`);
      if (result.finalOutput) print(result.finalOutput);
      if (!proposal) continue;
      print(JSON.stringify(proposal, null, 2));
      const confirmation = await prompt(`Write this project to ${destination}? [y/N] `);
      if (!/^y(?:es)?$/i.test(confirmation.trim())) {
        print('Project declined. Describe any changes or enter /quit.');
        continue;
      }
      const project = await writeProject(proposal, destination);
      print(JSON.stringify(project, null, 2));
      const check = await checkSpec(proposal, { signal });
      print(JSON.stringify(check, null, 2));
      if (!check.passed) process.exitCode = 1;
      return;
    }
  } finally {
    signal.removeEventListener('abort', cancel);
  }
}

export async function chat(destination) {
  const providerName = process.env.NEXTFLOW_AUTHOR_PROVIDER ?? 'openai';
  const model = process.env.NEXTFLOW_AUTHOR_MODEL;
  if (!Object.hasOwn(providers, providerName) || !model) {
    throw new Error('Set NEXTFLOW_AUTHOR_PROVIDER to openai, anthropic, or ollama and NEXTFLOW_AUTHOR_MODEL to an exact model ID.');
  }
  const provider = providers[providerName];
  if (provider.credentials && !process.env[provider.credentials.apiKeyEnv]) {
    throw new Error(`Set ${provider.credentials.apiKeyEnv} for the selected provider.`);
  }
  let Harness;
  try {
    ({ Harness } = await import('@openworkerai/harness-sdk'));
  } catch (error) {
    if (error.code !== 'ERR_MODULE_NOT_FOUND') throw error;
    throw new Error('Chat requires @openworkerai/harness-sdk@0.1.0-beta.6 and its matching native runtime. Install with optional dependencies enabled.');
  }

  const stateDir = await mkdtemp(join(tmpdir(), 'nextflow-author-chat-'));
  const terminal = createInterface({ input: stdin, output: stdout });
  const controller = new AbortController();
  const stop = () => controller.abort();
  terminal.on('SIGINT', stop);
  terminal.on('close', stop);
  process.on('SIGINT', stop);
  let harness;
  try {
    harness = await Harness.start({ stateDir, sandbox: 'off' });
    await runChat({
      harness, provider, model, destination: resolve(destination),
      prompt: question => terminal.question(question, { signal: controller.signal }),
      print: text => console.log(text),
      signal: controller.signal,
    });
  } catch (error) {
    if (!controller.signal.aborted) throw error;
  } finally {
    process.removeListener('SIGINT', stop);
    terminal.close();
    try {
      await harness?.shutdown();
    } finally {
      await rm(stateDir, { recursive: true, force: true });
    }
  }
}
