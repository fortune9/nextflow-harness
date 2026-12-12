# Nextflow pipeline development

Use this guide when designing a pipeline, changing the workflow renderer or scaffold, or validating a generated project.

For implementation, follow the [planner, generator, and evaluator handoffs](task-completion.md).

1. Gather inputs, steps, outputs, parameters, and runtime requirements. Confirm unresolved choices with the user and validate the agreed spec before rendering. The [spec validator](../tools/spec.py) should enforce the conventions relevant to the target pipeline.
2. Follow the workflow guide and its related file and configuration guidance for the target Nextflow version. Apply the relevant nf-core conventions for layout, metadata, dependencies, and testing. [Nextflow workflows](https://docs.seqera.io/nextflow/workflow) · [nf-core development overview](https://nf-co.re/docs/developing/overview) · [nf-core pipeline file structure](https://nf-co.re/docs/developing/pipelines/template-files)
3. Verify [modules](nf-module.md) independently. Then connect their channels, expose the agreed parameters, and publish the selected outputs. The [project renderer](../tools/project.py) builds the workflow and the [scaffold renderer](../tools/scaffold.py) supplies its support files.
4. Compare repeated renders byte for byte. Lint a fresh render, run the generated test profile with suitable fixture data, and compare the published outputs with expectations. Use applicable nf-core checks, including [module lint](nf-module.md#run-nf-core-module-lint).

## Harness commands

From the harness checkout, use the [Nextflow Author CLI](../tools/nextflow-author) to validate a draft, render the accepted spec to a new directory, and lint a fresh render.

```sh
tools/nextflow-author validate spec.json
tools/nextflow-author render spec.json new-pipeline
tools/nextflow-author check spec.json
tools/nextflow-author check-example
```

`check-example` runs the bundled synthetic fixture. For pipeline-specific verification, run the test profile from the generated project directory and inspect its published outputs.
