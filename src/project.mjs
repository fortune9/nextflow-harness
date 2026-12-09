import { mkdir, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { renderModule } from './module.mjs';
import { recipes, standard } from './recipes.mjs';
import { validateSpec } from './spec.mjs';

const alias = id => 'STEP_' + id.toUpperCase();
const variable = id => 'ch_' + id;

export function renderProject(spec) {
  const validation = validateSpec(spec);
  if (!validation.valid) return validation;

  const files = new Map();
  const imports = [];
  const calls = [];
  const config = [];
  for (const step of spec.steps) {
    const modulePath = `modules/${step.recipe}/main.nf`;
    files.set(modulePath, renderModule(step.recipe, step.version));
    imports.push(`include { ${recipes[step.recipe].process} as ${alias(step.id)} } from './${modulePath}'`);
    const parameter = step.parameter ? `, params.${step.parameter}` : '';
    calls.push(`    ${variable(step.id)} = ${alias(step.id)}(${variable(step.from)}${parameter}).result`);
    if (spec.outputs.includes(step.id)) {
      config.push(`    withName: ${alias(step.id)} { publishDir = [path: "\${projectDir}/results/${step.id}", mode: 'copy'] }`);
    }
  }
  files.set('main.nf', `${imports.join('\n')}

workflow {
    ch_input = channel.fromPath(params.input, checkIfExists: true).toList().flatMap { paths ->
        def names = paths.collect { it.name }
        if (names.any { !(it ==~ /[A-Za-z0-9_][A-Za-z0-9_.-]*[.]txt/) } ||
            names.toSet().size() != names.size()) {
            error 'Input filenames must be unique and contain only letters, digits, underscores, dots, and hyphens.'
        }
        paths
    }
${calls.join('\n')}
}
`);
  const params = Object.keys(spec.parameters).sort().map(name => `params.${name} = ${spec.parameters[name]}`);
  files.set('nextflow.config', `manifest.nextflowVersion = '${standard.nextflow}'
params.input = '${spec.input.glob}'
${params.join('\n')}

process {
    executor = 'local'
${config.join('\n')}
}
`);
  const canonical = value => {
    if (Array.isArray(value)) return value.map(canonical);
    if (value && typeof value === 'object') {
      return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
    }
    return value;
  };
  files.set('pipeline-spec.json', JSON.stringify(canonical(spec), null, 2) + '\n');
  files.set('README.md', `# Generated Nextflow pipeline

Requires Nextflow ${standard.nextflow}, Java supported by that release, and awk.

Run from this directory after supplying the configured inputs:

\`\`\`sh
nextflow run .
\`\`\`

Override the input with \`--input 'path/*.txt'\`. Find published files under \`results/\`.
`);
  return { valid: true, files };
}

export async function writeProject(spec, destination) {
  const project = renderProject(spec);
  if (!project.valid) return project;
  const root = resolve(destination);
  await mkdir(root);
  try {
    for (const [name, contents] of project.files) {
      const path = join(root, name);
      await mkdir(resolve(path, '..'), { recursive: true });
      await writeFile(path, contents, { flag: 'wx' });
    }
  } catch (error) {
    await rm(root, { recursive: true, force: true });
    throw error;
  }
  return { valid: true, directory: root, files: [...project.files.keys()] };
}
