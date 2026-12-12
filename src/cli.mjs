#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { python, pythonError, tool } from './python.mjs';

const [command, ...args] = process.argv.slice(2);

try {
  if (command === 'doctor') {
    const { doctor } = await import('./doctor.mjs');
    process.exitCode = doctor(args);
  } else if (command === 'chat') {
    if (args.length !== 1) throw new Error('Usage: nextflow-author chat NEW_PROJECT');
    const { chat } = await import('./chat.mjs');
    await chat(args[0]);
  } else {
    const result = spawnSync(python, [tool, ...(command ? [command, ...args] : ['--help'])], { stdio: 'inherit' });
    if (result.error) throw pythonError(result.error);
    process.exitCode = result.status ?? 1;
    if (!command || command === '--help' || command === '-h') {
      console.log('\nStandalone OpenWorker chat: nextflow-author chat NEW_PROJECT');
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
