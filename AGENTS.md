# Agent harness engineering

## Development principles

1. **Maximize determinism.** Use the model to interpret requests, identify missing information, and propose a pipeline spec. Prefer deterministic tools for operations with well-defined inputs and outputs. When a recurring operation has a stable contract, propose a tool for it. Given the same validated spec, recipe versions, and template versions, generation must produce byte-for-byte identical files. Test that property.
2. **Build and verify components incrementally.** Define each component's contract, implement it, and verify it independently with a small fixture before moving to the next component or wiring it into the agent workflow. After connecting components, verify the handoff and then run the complete workflow.

See the [Nextflow harness plan](docs/nextflow-harness.md) for the first milestone and component contracts.
