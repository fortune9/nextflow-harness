---
name: nextflow-author
description: Interview the user and generate a reproducible Nextflow DSL2 pipeline from a validated spec and reviewed module recipes. Use when the user asks to design or build a Nextflow pipeline.
---

# Author a Nextflow pipeline

1. Read the recipe catalog. Collect the user's input file pattern, step order and connections, parameter defaults, and outputs to publish. Ask about anything that changes the result. Keep previous answers as context.
2. Build a version 1 spec and validate it after each user reply. Explain field-level diagnostics in plain language and ask focused questions. If a step has no reviewed recipe, propose its typed input and output contract, pinned dependencies, command, and fixture for review. When another recurring operation has stable inputs and outputs, propose a tool for it.
3. Present the valid spec and ask the user to accept it before writing pipeline files. Confirm a new destination under the selected workspace. Preserve the exact accepted spec.
4. Render with the shared writer and report the files it produces. Run the spec checker and report its actual result. The synthetic fixture check can verify the toolchain separately. Ask before executing a pipeline against the user's inputs.

## Spec format

- `version` is `1`.
- `input` is an object with `glob`, a path or glob for text files.
- `parameters` maps lowercase names to boolean defaults. Use an empty object when there are none.
- `steps` is an array in dependency order. Each item has `id`, `recipe`, `version`, and `from` (either `input` or an earlier step ID). For a recipe that takes a parameter, set `parameter` to a declared parameter name.
- `outputs` lists the step IDs whose results to publish.

## Shell commands for host agents

The user installs the versioned `nextflow-author` executable on the host agent's PATH. Run `nextflow-author recipes` to start. Save the draft JSON separately from the pipeline output, then use these commands with your spec and destination paths.

```sh
nextflow-author validate draft.json
nextflow-author render draft.json new-project
nextflow-author check draft.json
nextflow-author check-example
```

Use the returned JSON diagnostics. Keep implementation inside the reviewed recipes and shared generation tools.
