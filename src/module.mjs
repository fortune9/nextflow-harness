import { recipes } from './recipes.mjs';

export function renderModule(id, version) {
  if (typeof id !== 'string' || !Object.hasOwn(recipes, id) || recipes[id].version !== version) {
    throw new Error('Choose a known recipe and its catalog version.');
  }
  const recipe = recipes[id];
  const output = '${source.baseName}' + recipe.suffix;
  return `process ${recipe.process} {
    input:
    path source
${recipe.parameter ? '    val drop_blank\n' : ''}
    output:
    path "${output}", emit: result

    script:
    """
    ${recipe.command}
    """

    stub:
    """
    touch "${output}"
    """
}
`;
}
