import { recipes, standard } from './recipes.mjs';

const identifier = /^[a-z][a-z0-9_]*$/;
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);

export function validateSpec(spec) {
  const diagnostics = [];
  const issue = (path, message) => diagnostics.push({ path, message });
  function fields(value, path, allowed) {
    if (!object(value)) {
      issue(path, 'Provide an object.');
      return false;
    }
    for (const key of Object.keys(value)) {
      if (!allowed.includes(key)) issue(`${path}.${key}`, 'Unknown field.');
    }
    return true;
  }

  if (!fields(spec, '$', ['version', 'input', 'parameters', 'steps', 'outputs'])) {
    return { valid: false, diagnostics };
  }
  if (spec.version !== standard.version) issue('version', 'Use spec version 1.');
  if (fields(spec.input, 'input', ['glob'])) {
    if (typeof spec.input.glob !== 'string' || !/^[a-zA-Z0-9_./*-]+\.txt$/.test(spec.input.glob)) {
      issue('input.glob', 'Provide a .txt path or glob without spaces.');
    }
  }

  const parameters = new Map();
  if (fields(spec.parameters, 'parameters', Object.keys(spec.parameters ?? {}))) {
    for (const [name, value] of Object.entries(spec.parameters)) {
      if (!identifier.test(name) || name === 'input' || typeof value !== 'boolean') {
        issue(`parameters.${name}`, 'Use a lowercase identifier other than input and provide a boolean default.');
      } else {
        parameters.set(name, value);
      }
    }
  }

  const ports = new Map([['input', 'text']]);
  if (!Array.isArray(spec.steps) || spec.steps.length === 0) {
    issue('steps', 'Provide at least one step in dependency order.');
  } else {
    for (const [index, step] of spec.steps.entries()) {
      const path = `steps[${index}]`;
      if (!fields(step, path, ['id', 'recipe', 'version', 'from', 'parameter'])) continue;
      const recipe = typeof step.recipe === 'string' && Object.hasOwn(recipes, step.recipe) ? recipes[step.recipe] : undefined;
      if (!recipe) issue(`${path}.recipe`, 'Choose a recipe from the catalog.');
      if (recipe && step.version !== recipe.version) issue(`${path}.version`, 'Use the catalog recipe version.');
      if (!ports.has(step.from) || (recipe && ports.get(step.from) !== recipe.input)) {
        issue(`${path}.from`, 'Reference the input or an earlier step with a compatible output.');
      }
      if (recipe?.parameter && !parameters.has(step.parameter)) {
        issue(`${path}.parameter`, 'Reference a declared boolean parameter.');
      }
      if (recipe && !recipe.parameter && Object.hasOwn(step, 'parameter')) {
        issue(`${path}.parameter`, 'This recipe takes no parameter.');
      }
      if (typeof step.id !== 'string' || !identifier.test(step.id) || ports.has(step.id)) {
        issue(`${path}.id`, 'Provide a unique lowercase identifier other than input.');
      } else {
        ports.set(step.id, recipe?.output);
      }
    }
  }
  if (!Array.isArray(spec.outputs) || spec.outputs.length === 0) {
    issue('outputs', 'Choose at least one step output to publish.');
  } else {
    const seen = new Set();
    for (const [index, id] of spec.outputs.entries()) {
      if (!ports.has(id) || id === 'input' || seen.has(id)) {
        issue(`outputs[${index}]`, 'Reference a unique step ID.');
      }
      seen.add(id);
    }
  }
  return { valid: diagnostics.length === 0, diagnostics };
}
