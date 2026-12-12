import { spawnSync } from 'node:child_process';
import { python, tool } from './python.mjs';

// The Python CLI imports types that require 3.10. Report bootstrap failures
// here so even a missing or incompatible interpreter can produce JSON.
export function doctor(args) {
  const probe = spawnSync(python, ['--version'], { encoding: 'utf8', timeout: 5000 });
  const version = /Python (\d+)\.(\d+)/.exec(probe.stdout || probe.stderr || '');
  if (probe.status === 0 && version && (+version[1] > 3 || (+version[1] === 3 && +version[2] >= 10))) {
    const result = spawnSync(python, [tool, 'doctor', ...args], {
      stdio: 'inherit',
      env: { ...process.env, NEXTFLOW_AUTHOR_NODE_EXECUTABLE: process.execPath },
    });
    if (result.error) throw result.error;
    return result.status ?? 1;
  }

  if (args.includes('--help') || args.includes('-h')) {
    console.log('Usage: nextflow-author doctor [--json]');
    return 0;
  }
  if (args.some(arg => arg !== '--json')) {
    console.error('Usage: nextflow-author doctor [--json]');
    return 2;
  }
  const nodeSupported = Number.parseInt(process.versions.node, 10) >= 22;
  const core = [
    {
      name: 'Python',
      status: 'fail',
      detail: (version ? `Found ${version[0]}. ` : '') +
        'Install Python 3.10 or newer and set NEXTFLOW_AUTHOR_PYTHON to its path.',
    },
    {
      name: 'Node.js',
      status: nodeSupported ? 'ok' : 'fail',
      detail: nodeSupported ? process.version : 'Install Node.js 22 or newer.',
    },
  ];
  if (args.includes('--json')) {
    console.log(JSON.stringify({ passed: false, groups: { core, pipeline: [], chat: [], development: [] } }, null, 2));
  } else {
    console.log('Core');
    for (const item of core) console.log(`  [${item.status}] ${item.name}  ${item.detail}`);
    console.log('Install a supported Python interpreter to check optional tools.');
  }
  return 1;
}
