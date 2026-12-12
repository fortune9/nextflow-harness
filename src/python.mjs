import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const python = process.env.NEXTFLOW_AUTHOR_PYTHON ?? 'python3';
export const tool = fileURLToPath(new URL('../tools/nextflow-author', import.meta.url));

export function pythonError(error) {
  if (error.code === 'ENOENT') {
    return new Error(`Python 3 is required. Could not run ${python}. Set NEXTFLOW_AUTHOR_PYTHON to its path.`);
  }
  return error;
}

export function runTool(args, { input, signal } = {}) {
  return new Promise((resolve, reject) => {
    const child = execFile(python, [tool, ...args], { signal }, (error, stdout, stderr) => {
      if (error && error.code !== 1) {
        reject(error.code === 2 && stderr.trim() ? new Error(stderr.trim()) : pythonError(error));
        return;
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (parseError) {
        reject(error ?? parseError);
      }
    });
    // The callback reports early subprocess exits, including a missing interpreter.
    child.stdin.on('error', () => {});
    child.stdin.end(input);
  });
}
