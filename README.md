# Nextflow Author

Turn a pipeline request into a validated spec and a reproducible Nextflow DSL2 project. The first release supports text normalization and line counts with a boolean option to drop blank lines. It uses reviewed recipes for process commands.

## Install from this checkout

See the [prerequisites guide](docs/prerequisites.md) for setup and verification by task. All commands require Python 3.10 or newer. For the npm installation, also install Node.js 22 or newer and npm. Run these commands from the checkout root.

```sh
archive=$(npm pack --silent)
npm install -g "./$archive"
```

The npm package includes the Python tool files and pins the OpenWorker SDK as an optional dependency. Enable optional dependencies for standalone chat. The npm command looks for `python3` on your PATH. Set `NEXTFLOW_AUTHOR_PYTHON` to an interpreter path if needed.

For Python-only use, add the checkout's `tools/` directory to PATH before opening your host agent. Run this from the checkout root.

```sh
export PATH="$PWD/tools:$PATH"
nextflow-author recipes
```

Use a separate shell for the Python-only setup if you also use the npm-installed chat command. The first `nextflow-author` on PATH is the one your shell runs.

## Check prerequisites

Run `nextflow-author doctor` for a grouped local report or `nextflow-author doctor --json` for automation. Only missing or incompatible core requirements fail this check. Optional warnings identify which tasks need additional setup. See the [prerequisites guide](docs/prerequisites.md#check-your-installation) for details.

## Use a coding-agent skill

In the workspace where you want to build pipelines, install the skill for your host.

```sh
nextflow-author install-skill claude
# Or use: nextflow-author install-skill antigravity
# Or use: nextflow-author install-skill codex
```

Open the agent in that workspace with `nextflow-author` on its PATH. Ask it to use the Nextflow Author skill. For example, say “Normalize each text file and count its lines.” The agent should collect what is missing and present a valid spec before rendering. The skill uses the host's existing model setup.

## Use standalone chat

Choose one of the following. Set `NEXTFLOW_AUTHOR_MODEL` to an exact model ID available to your provider. For Ollama, start the server locally on port 11434 and install a model that supports tool calling.

```sh
# Uses OPENAI_API_KEY from the environment.
NEXTFLOW_AUTHOR_PROVIDER=openai NEXTFLOW_AUTHOR_MODEL=YOUR_MODEL nextflow-author chat new-pipeline

# Uses ANTHROPIC_API_KEY from the environment.
NEXTFLOW_AUTHOR_PROVIDER=anthropic NEXTFLOW_AUTHOR_MODEL=YOUR_MODEL nextflow-author chat new-pipeline

NEXTFLOW_AUTHOR_PROVIDER=ollama NEXTFLOW_AUTHOR_MODEL=YOUR_LOCAL_MODEL nextflow-author chat new-pipeline
```

The terminal displays the validated spec and asks before creating the destination. It lints the spec's generated files in a disposable directory. Enter `/quit` to exit.

## Use the deterministic tools directly

```sh
nextflow-author recipes
nextflow-author validate examples/lines/spec.json
nextflow-author render examples/lines/spec.json new-pipeline
nextflow-author check examples/lines/spec.json
nextflow-author check-example
```

Run these examples from this checkout. The commands return JSON and work without model credentials.

| Subcommand | What it does |
| --- | --- |
| `recipes` | Lists the reviewed recipes, including their versions, input and output types, configurable parameters, and software requirements. Use the catalog to choose recipes when writing a spec. |
| `validate SPEC.json` | Checks the spec for missing fields, invalid parameter values, unknown recipe versions, and incompatible step connections. Reports diagnostics at the affected JSON fields before any project files are written. |
| `render SPEC.json NEW_PROJECT` | Validates the spec and writes a pipeline to a new directory. The project includes Nextflow code, the accepted spec, a runtime parameter schema, usage and output docs, and a synthetic test profile. An existing destination is refused. |
| `check SPEC.json` | Renders the spec in a temporary directory and lints the result with the pinned Nextflow version. Use it to check generated code without running pipeline tasks. |
| `check-example` | Renders and lints the bundled example, runs its synthetic test profile, and compares the published normalized text and line count against the expected values. If the detected Nextflow version differs from 26.10.7, it warns on stderr before linting and continues. Results may differ. Successful JSON output reports the version used. |

`validate`, `render`, and `check` also accept `-` in place of the spec path to read JSON from standard input.

Run `python3 test/test_tools.py` for the Python tests or `npm test` to also test the chat adapter. Exit status 0 indicates success, 1 indicates a failed validation or verification with JSON diagnostics, and 2 indicates invalid CLI arguments or an input/output error. See the [implementation plan](docs/nextflow-harness.md) for the tool contracts and release checks.

## Uninstall

Remove the globally installed CLI with npm.

```sh
npm uninstall -g nextflow-author
```

For a project-local npm install, run `npm uninstall nextflow-author` from that project instead.

For Python-only use, remove the checkout’s `tools/` directory from PATH.

If you installed the skill, remove its `SKILL.md` from each workspace where you installed it. Run the command for your host from the workspace root.

- Claude Code — `rm -f .claude/skills/nextflow-author/SKILL.md`
- Antigravity or Codex — `rm -f .agents/skills/nextflow-author/SKILL.md`
