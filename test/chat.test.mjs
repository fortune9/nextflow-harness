import assert from 'node:assert/strict';
import { access, mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { runChat } from '../src/chat.mjs';

test('chat asks for missing inputs and does not write a declined proposal', async () => {
  const spec = await readFile(new URL('../examples/lines/spec.json', import.meta.url), 'utf8');
  const root = await mkdtemp(join(tmpdir(), 'nextflow-chat-test-'));
  const destination = join(root, 'project');
  const replies = ['Build a text pipeline', 'Use the example settings', 'no', '/quit'];
  const messages = [];
  let tools;
  const harness = {
    async setModelProvider(provider) { assert.equal(provider.name, 'Ollama'); },
    async registerTools(registration) { tools = registration.tools; },
    createAgent() {
      return {
        async ready() {},
        async newSession() {
          return {
            async send(message) {
              let finalOutput;
              if (message === 'Build a text pipeline') {
                const validation = await tools.validate_spec.execute({ spec_json: '{}' });
                assert.ok(validation.diagnostics.some(item => item.path === 'input'));
                finalOutput = 'Which files should the pipeline read?';
              } else {
                const proposal = await tools.propose_spec.execute({ spec_json: spec });
                assert.equal(proposal.valid, true);
              }
              return {
                async *events() {},
                async result() { return { status: 'completed', finalOutput }; },
              };
            },
          };
        },
      };
    },
  };
  try {
    await runChat({
      harness, provider: { name: 'Ollama' }, model: 'test-model', destination,
      prompt: async question => {
        messages.push(question);
        return replies.shift();
      },
      print: message => messages.push(message),
      signal: new AbortController().signal,
    });
    assert.equal(replies.length, 0);
    assert.ok(messages.includes('Which files should the pipeline read?'));
    assert.ok(messages.some(message => message.startsWith('Write this project')));
    await assert.rejects(access(destination), { code: 'ENOENT' });
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
