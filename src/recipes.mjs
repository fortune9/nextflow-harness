export const standard = Object.freeze({ version: 1, nextflow: '26.10.7' });

export const recipes = Object.freeze({
  normalize_text: Object.freeze({
    version: 1,
    input: 'text',
    output: 'text',
    parameter: true,
    process: 'NORMALIZE_TEXT',
    suffix: '.normalized.txt',
    command: "awk -v drop='\${drop_blank}' '{ sub(/[[:space:]]+\\$/, \"\"); if (length || drop == \"false\") print }' \"\${source}\" > \"\${source.baseName}.normalized.txt\"",
  }),
  count_lines: Object.freeze({
    version: 1,
    input: 'text',
    output: 'count',
    parameter: false,
    process: 'COUNT_LINES',
    suffix: '.count.txt',
    command: "awk 'END { print NR }' \"\${source}\" > \"\${source.baseName}.count.txt\"",
  }),
});

export function listRecipes() {
  return Object.entries(recipes).map(([id, recipe]) => ({
    id,
    version: recipe.version,
    input: recipe.input,
    output: recipe.output,
    parameter: recipe.parameter ? { type: 'boolean', meaning: 'Drop blank lines' } : null,
  }));
}
