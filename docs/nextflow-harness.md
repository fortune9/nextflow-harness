# Nextflow harness plan

See [Harness evolution](harness-evolution.md) for issues found in generated pipelines and proposed fixes.

Build a shared toolset that turns a user's pipeline request into a validated spec and a reproducible Nextflow DSL2 project. The first example normalizes synthetic text files and counts the lines in each normalized file. It exercises file inputs, a configurable parameter, two modules, channel wiring, and published outputs. Ship two entry points for the same tools. The standalone OpenWorker CLI uses a cloud API provider or a local Ollama model. A portable skill uses its host agent for the conversation and invokes the deterministic CLI commands.

## Request and specification

The agent translates a free-form request into a draft spec and validates it after each user reply. It retains prior answers and asks focused questions when unresolved details affect pipeline behavior. It uses documented defaults for routine choices. Once validation passes, the agent presents the proposed pipeline for acceptance and includes the accepted spec with the generated project.

| Area | Information to capture |
| --- | --- |
| Inputs | Names, file or value types, examples, and whether inputs arrive individually or as a collection |
| Steps | Recipe and version, arguments, input and output ports, dependencies, and processing granularity |
| Parameters | Names, types, required status, defaults, and allowed values where applicable |
| Outputs | Results to publish, file layout, and expected contents |
| Runtime | Target Nextflow version, execution profile, and software or container requirements |

## Tool contracts

| Tool | Responsibility |
| --- | --- |
| `validate_spec` | Return field-level diagnostics for missing information, invalid values, duplicate names, graph cycles, and incompatible connections. |
| `list_module_recipes` | Return available recipe versions, typed arguments, and input and output contracts. |
| `write_module` | Render a DSL2 module from a versioned recipe and validated arguments. The template controls naming, layout, declarations, named outputs, and the stub. |
| `write_workflow` | Render `main.nf`, configuration, and usage instructions from the accepted spec and module contracts. |
| `check_pipeline` | Validate the generated project with pinned Nextflow tooling and check a synthetic fixture against expected outputs. Report the outcome of each check. |

Reviewed recipes supply process commands and dependencies. The agent supplies a recipe identifier and typed arguments. For an unsupported step, the agent proposes a recipe with its command, inputs, outputs, dependencies, and fixture for review. For other recurring operations with stable inputs and outputs, it proposes a tool.

## Python tools and OpenWorker adapter

Recipe discovery, spec validation, module and workflow rendering, and Nextflow verification live in Python under `tools/` so maintainers can develop and test new tools in their preferred language. The `tools/nextflow-author` executable accepts JSON specs by file path or standard input and returns JSON results with field-level diagnostics and documented exit codes. The tools run without model credentials.

The portable skill calls the Python CLI directly. The standalone OpenWorker CLI keeps a thin JavaScript adapter that handles model configuration, the conversation, and user approval, then invokes the same Python commands. Skill mode requires Python for the toolset. Standalone mode requires Python and Node.js.

The original JavaScript implementation served as the migration reference. Port and verify one component at a time, beginning with spec validation. Compare diagnostics on valid, incomplete, and incompatible specs. Port recipe discovery and module rendering next, then workflow rendering and Nextflow verification. Compare generated files byte for byte for the same accepted spec and pinned versions, and run the existing synthetic fixture to confirm its expected outputs. Switch the skill and standalone adapter to the Python CLI after those checks pass, then verify both entry points before removing the superseded JavaScript tool implementations.

## Project standard and workspace

Follow the [repository's Nextflow development guidance](../AGENTS.md#nextflow-development) when changing recipes, validators, or generated Nextflow code.

Version the project conventions and templates alongside the recipe catalog. For the first release, use a small project-specific DSL2 standard covering directory layout, process and port names, channel shapes, pinned dependencies, and published outputs. Include one generated example that illustrates the standard.

Template version 3 places the bundled recipes under `modules/local/<recipe>/main.nf`. The entry workflow publishes the spec's selected channels through Nextflow's `publish:` and `output` blocks. The text recipes use a host POSIX `awk` dependency documented in the recipe catalog. Use nf-core tooling for registry components and applicable lint checks. The synthetic fixture is a local DSL2 project with its own spec checker and execution test.

Scope file writers to the chosen project directory. Treat overwriting an existing project and executing a pipeline as separate user actions. Run verification fixtures in a disposable workspace. Before any stub run, verify that every process has a stub because Nextflow can execute the real command for a process that lacks one.

## Implementation and verification order

Complete each component's independent check before moving to the next. Use a hand-written spec until the model-driven interview is ready.

1. **Spec and validator.** Check valid, incomplete, and incompatible specs. Verify that diagnostics point to the fields the user can clarify.
2. **Recipe catalog and module renderer.** Verify each recipe's contract and rendered module with a fixture. Render the same input twice and compare file bytes.
3. **Workflow renderer.** Verify module imports, channel wiring, parameter defaults, and output publication against known module contracts. Compare repeated project generation byte for byte.
4. **Nextflow checker.** Verify that a broken fixture fails and that a real run of the two-step synthetic fixture produces the expected outputs.
5. **Portable skill.** Package one canonical skill for host discovery. Exercise incomplete requests through spec acceptance and verification in each supported host.
6. **Standalone OpenWorker CLI.** Exercise the same interview and accepted-spec handoff with a cloud API provider and a tool-capable local Ollama model. Confirm that only explicit acceptance triggers a write.
7. **Release.** Package the CLI, skill, templates, recipes, and example. Test installation in a clean environment and compare the two modes byte for byte using the same accepted spec and pinned versions.

The first milestone is complete when someone can ask to normalize text files and count their lines, resolve any missing requirements, and receive a reproducible DSL2 project with verified fixture outputs.
