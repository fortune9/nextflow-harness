import { execFile } from 'node:child_process';
import { cp, mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { standard } from './recipes.mjs';
import { writeProject } from './project.mjs';

const exec = promisify(execFile);
const example = new URL('../examples/lines/', import.meta.url);

async function checkProject(spec, check, signal) {
  const root = await mkdtemp(join(tmpdir(), 'nextflow-author-check-'));
  const directory = join(root, 'project');
  const run = args => exec('nextflow', args, {
    cwd: directory,
    env: { ...process.env, NXF_OFFLINE: 'true' },
    timeout: 120_000,
    signal,
  });
  try {
    const result = await writeProject(spec, directory);
    if (!result.valid) return { passed: false, diagnostics: result.diagnostics };
    const { stdout } = await run(['-version']);
    if (/\bversion\s+(\S+)/.exec(stdout)?.[1] !== standard.nextflow) {
      throw new Error(`The example requires Nextflow ${standard.nextflow}.`);
    }
    await run(['lint', '.']);
    return await check(directory, run);
  } catch (error) {
    return { passed: false, message: [error.message, error.stdout, error.stderr].filter(Boolean).join('\n') };
  } finally {
    await rm(root, { recursive: true, force: true });
  }
}

export function checkSpec(spec, { signal } = {}) {
  return checkProject(spec, () => ({ passed: true, nextflow: standard.nextflow, check: 'lint' }), signal);
}

export async function checkExample({ signal } = {}) {
  const spec = JSON.parse(await readFile(new URL('spec.json', example), 'utf8'));
  return checkProject(spec, async (directory, run) => {
    await cp(new URL('input/', example), join(directory, 'input'), { recursive: true });
    await run(['run', '.']);
    for (const [file, expected] of [
      ['normalize/letters.normalized.txt', 'alpha\nbeta\n'],
      ['count/letters.normalized.count.txt', '2\n'],
    ]) {
      const actual = await readFile(join(directory, 'results', file), 'utf8');
      if (actual !== expected) throw new Error(`Unexpected fixture output in ${file}.`);
    }
    return { passed: true, nextflow: standard.nextflow, fixture: 'lines' };
  }, signal);
}
