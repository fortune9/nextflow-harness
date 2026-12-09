#!/usr/bin/env node
import { copyFile, mkdir, readFile } from 'node:fs/promises';
import { constants } from 'node:fs';
import { resolve } from 'node:path';
import { validateSpec } from './spec.mjs';
import { listRecipes } from './recipes.mjs';
import { writeProject } from './project.mjs';
import { checkExample, checkSpec } from './check.mjs';

const usage = `Usage: nextflow-author <command>

  recipes
  validate SPEC.json
  render SPEC.json NEW_PROJECT
  check SPEC.json
  check-example
  install-skill claude|antigravity|codex
  chat NEW_PROJECT

For chat, set NEXTFLOW_AUTHOR_PROVIDER to openai, anthropic, or ollama,
and NEXTFLOW_AUTHOR_MODEL to the exact model ID.`;

const counts = new Map([
  ['recipes', 0], ['validate', 1], ['render', 2], ['check', 1], ['check-example', 0],
  ['install-skill', 1], ['chat', 1],
]);

async function main([command, ...args]) {
  if (command === undefined || command === '--help') {
    console.log(usage);
    return;
  }
  if (counts.get(command) !== args.length) throw new Error(usage);
  if (command === 'chat') {
    const { chat } = await import('./chat.mjs');
    await chat(args[0]);
    return;
  }
  let result;
  if (command === 'install-skill') {
    const [host] = args;
    if (!['claude', 'antigravity', 'codex'].includes(host)) throw new Error(usage);
    const directory = resolve(host === 'claude' ? '.claude' : '.agents', 'skills', 'nextflow-author');
    await mkdir(directory, { recursive: true });
    const path = resolve(directory, 'SKILL.md');
    await copyFile(new URL('../skills/nextflow-author/SKILL.md', import.meta.url), path, constants.COPYFILE_EXCL);
    result = { installed: path };
  } else if (command === 'recipes') {
    result = listRecipes();
  } else if (command === 'check-example') {
    result = await checkExample();
  } else {
    const spec = JSON.parse(await readFile(args[0], 'utf8'));
    if (command === 'validate') result = validateSpec(spec);
    if (command === 'render') result = await writeProject(spec, args[1]);
    if (command === 'check') result = await checkSpec(spec);
  }
  console.log(JSON.stringify(result, null, 2));
  if (result.valid === false || result.passed === false) process.exitCode = 1;
}

try {
  await main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
