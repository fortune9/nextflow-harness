# Nextflow module development

Use this guide when adding a recipe, writing a process module, or reviewing a generated module.

For implementation, follow the [planner, generator, and evaluator handoffs](task-completion.md).

1. Confirm the tool, dependency version, input and output channels, and any configurable parameters with the user. Check for an existing nf-core module where applicable.
2. Follow the process and module guidance for the target Nextflow version. Apply the relevant nf-core conventions for reusable components, dependencies, metadata, and testing. [Nextflow processes](https://docs.seqera.io/nextflow/process) · [Nextflow modules](https://docs.seqera.io/nextflow/modules) · [nf-core development overview](https://nf-co.re/docs/developing/overview)
3. Review the [recipe catalog](../tools/recipes.py) and the module renderer in [project.py](../tools/project.py). Verify the module independently with a small fixture before wiring it into a workflow.

## Run nf-core module lint

Use nf-core tools where applicable for discovering, installing, or linting modules. On this machine, invoke them with `conda run -n bioinfo nf-core ...`.

For generated pipelines, run module lint from the generated project root. If nf-core prompts for the repository type, select **Pipeline**. For a non-interactive check, a disposable generated project can use `repository_type: pipeline` in `.nf-core.yml`.

```sh
conda run -n bioinfo nf-core modules lint --local --all --plain-text
```

If the existing nf-core registry checkout is read-only, copy it from `${XDG_CONFIG_HOME:-$HOME/.config}/nfcore/nf-core/modules` into the same relative location under a writable temporary `XDG_CONFIG_HOME`. Set `XDG_CACHE_HOME` to a writable temporary directory as well. With those settings, run `conda run -n bioinfo nf-core modules --no-pull lint --local --all --plain-text`. This uses the copied registry without pulling updates. Report warnings and failures separately, since warnings can accompany a successful exit.
