# Agent harness engineering

## Development principles

1. **Maximize determinism.** Use the model to interpret requests, identify missing information, and propose a pipeline spec. Prefer deterministic tools for operations with well-defined inputs and outputs. When a recurring operation has a stable contract, propose a tool for it. Given the same validated spec, recipe versions, and template versions, generation must produce byte-for-byte identical files. Test that property.
2. **Build and verify components incrementally.** Define each component's contract, implement it, and verify it independently with a small fixture before moving to the next component or wiring it into the agent workflow. After connecting components, verify the handoff and then run the complete workflow.
3. **Ask the user to make decisions.** Whenever a design or implementation decision is needed, explain the choice and its trade-offs, then ask the user to decide. This includes how each tool is designed and implemented, such as the interfaces, defaults, templates, and behavior of tools that write Nextflow modules or pipelines. Wait for the user's decision before implementing the affected work. Proceed with decisions the user has already explicitly made.

## Python documentation

- Give each module a docstring that explains its responsibility and how it fits into the harness.
- Give each function and method a docstring that explains its purpose. Document inputs, outputs, side effects, and errors when they matter to callers.
- Use comments to explain the reasoning behind non-obvious design decisions, invariants, and interactions between components. Keep comments and docstrings current when behavior changes.

## Nextflow development

- When adding recipes, writing validators, or developing Nextflow code, use Seqera's guidance for the target Nextflow version. Start with the workflow guide and consult the related pages for processes, modules, files, and configuration. Follow the pipeline spec or explicit user request when it overrides a default convention. [Seqera Nextflow workflow guide](https://docs.seqera.io/nextflow/workflow)
- Follow the applicable nf-core development guidelines for modules and pipelines, including conventions for reusable components, dependencies, metadata, and testing. A validator should enforce the conventions relevant to the pipeline it targets. [nf-core development overview](https://nf-co.re/docs/developing/overview)
- Use nf-core tools where applicable, such as for discovering, installing, or linting modules. On this machine, invoke the installation in the `bioinfo` Conda environment with `conda run -n bioinfo nf-core ...`.

For generated pipelines, run module lint from the generated project root. If nf-core prompts for the repository type, select **Pipeline**. For a non-interactive check, a disposable generated project can use `repository_type: pipeline` in `.nf-core.yml`.

```sh
conda run -n bioinfo nf-core modules lint --local --all --plain-text
```

If the existing nf-core registry checkout is read-only, copy it from `${XDG_CONFIG_HOME:-$HOME/.config}/nfcore/nf-core/modules` into the same relative location under a writable temporary `XDG_CONFIG_HOME`. Set `XDG_CACHE_HOME` to a writable temporary directory as well. With those settings, run `conda run -n bioinfo nf-core modules --no-pull lint --local --all --plain-text`. This uses the copied registry without pulling updates. Report warnings and failures separately, since warnings can accompany a successful exit.

See the [Nextflow harness plan](docs/nextflow-harness.md) for the first milestone and component contracts.
