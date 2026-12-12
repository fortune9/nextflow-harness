# Agent harness engineering

## Development principles

1. **Maximize determinism.** Use the model to interpret requests, identify missing information, and propose a pipeline spec. Prefer deterministic tools for operations with well-defined inputs and outputs. When a recurring operation has a stable contract, propose a tool for it. Given the same validated spec, recipe versions, and template versions, generation must produce byte-for-byte identical files. Test that property.
2. **Build and verify components incrementally.** Define each component's contract, implement it, and verify it independently with a small fixture before moving to the next component or wiring it into the agent workflow. After connecting components, verify the handoff and then run the complete workflow.
3. **Ask the user to make decisions.** Whenever a design or implementation decision is needed, explain the choice and its trade-offs, then ask the user to decide. This includes how each tool is designed and implemented, such as the interfaces, defaults, templates, and behavior of tools that write Nextflow modules or pipelines. Wait for the user's decision before implementing the affected work. Proceed with decisions the user has already explicitly made.

## Nextflow development

Validate the agreed spec. Develop and verify modules individually before wiring them into the workflow, then verify the complete pipeline with a fixture. Follow Seqera's guidance for the target Nextflow version and applicable nf-core conventions. Follow the pipeline spec or explicit user request when it overrides a default. [Seqera Nextflow workflow guide](https://docs.seqera.io/nextflow/workflow) · [nf-core development overview](https://nf-co.re/docs/developing/overview)

## Task completion framework

For implementation tasks such as writing a Nextflow module or pipeline, use the [project subagents](docs/task-completion.md) in order. The parent agent coordinates the handoffs and asks the user to resolve open decisions.

1. **Plan.** The planner collects required inputs, expected outputs, implementation and verification steps, and tools to use or propose. Resolve pending decisions with the user before generation.
2. **Generate.** The generator creates the code and assets from the agreed plan and reports what changed and which checks ran.
3. **Evaluate.** The evaluator independently checks the code and assets against the plan. If a check fails, send the evidence to the planner for a fix plan, then repeat generation and evaluation. Report any checks that remain blocked.

## Task guides and tools

- [Python development](docs/python.md) for type hints, docstrings, and comments.
- [Module development](docs/nf-module.md) and the [recipe catalog](tools/recipes.py).
- [Pipeline development](docs/nf-pipeline.md) and the [Nextflow Author CLI](tools/nextflow-author).
- [Harness plan](docs/nextflow-harness.md) for architecture and tool contracts.
- [Harness evolution](docs/harness-evolution.md) for known gaps and follow-up requirements.
