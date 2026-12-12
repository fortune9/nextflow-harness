# Prerequisites

Start with [Core](#core). Add the other tools only for the tasks you plan to perform. The commands below assume a POSIX shell on Linux, macOS, or Windows Subsystem for Linux (WSL). Run checkout commands from the repository root.

## Core

Install [Python 3.10 or newer](https://www.python.org/downloads/) and make sure `python3` is on your PATH. The Python tools use only the standard library. There are no pip dependencies for authoring. You can list recipes, validate specs, and render projects without Nextflow or model credentials.

### Python-only checkout

Keep the checkout in place and add its tools directory to the shell that launches your host agent.

```sh
python3 --version
export PATH="$PWD/tools:$PATH"
command -v nextflow-author
nextflow-author recipes
```

### npm installation

Install [Node.js 22 or newer with npm](https://nodejs.org/en/download). Use a fresh shell if you previously added the checkout's `tools/` directory to PATH so that it doesn't hide the npm command.

```sh
python3 --version
node --version
npm --version
archive=$(npm pack --silent)
npm install -g "./$archive"
command -v nextflow-author
nextflow-author recipes
```

The npm command starts `python3` by default. To use a different interpreter, set `NEXTFLOW_AUTHOR_PYTHON` to its absolute path and rerun `nextflow-author recipes`. Both installation methods should print the recipe catalog as JSON.

## Check your installation

After either installation, run the command in the same shell as your agent.

```sh
nextflow-author doctor
nextflow-author doctor --json
```

The text report groups checks by task. JSON contains `passed` and `groups` with `core`, `pipeline`, `chat`, and `development` lists. Each item includes a name, status (`ok`, `warn`, or `fail`), and details.

- Exit 0 means the active core is ready. Python 3.10+ is required for both installations. Node.js 22+ is also required for the npm command.
- Exit 1 indicates a core failure. If the npm command cannot start a supported Python interpreter, it reports the core checks only. The direct command needs a working Python interpreter to start.
- Exit 2 indicates invalid arguments.

Optional warnings never change the exit status. A Nextflow mismatch can still block `check`. The doctor uses local probes only. It does not download runtimes, execute pipelines, or test provider credentials. It checks whether the SDK resolves from this package and whether nf-core is on PATH. A successful lookup does not verify native SDK bindings or run nf-core. Activate any separate development environment before checking it.

## Pipeline checks and execution

Install Bash 3.2 or newer and a supported Java runtime such as Java 21. The bundled text recipes also require POSIX `awk` for execution. Use your system package manager for missing tools. For example, on Ubuntu 24.04 run `sudo apt install bash openjdk-21-jre-headless gawk curl`. Verify them in the shell that will run the checks.

```sh
bash --version
java -version
awk 'BEGIN { print "awk works" }'
```

Use the [Nextflow installation guide](https://docs.seqera.io/nextflow/install) to install the launcher. For a new installation, run the following in an empty directory with network access. If `nextflow` is already on PATH, skip this block.

```sh
curl -fsSL https://get.nextflow.io | bash
mkdir -p "$HOME/.local/bin"
chmod +x nextflow
mv nextflow "$HOME/.local/bin/"
export PATH="$HOME/.local/bin:$PATH"
```

The checks set `NXF_OFFLINE=true`. Before checking, let the launcher download the pinned runtime once with network access under the same user account. Keep `NXF_VER` set in each shell where you want the pinned version.

```sh
export NXF_VER=26.10.7
unset NXF_OFFLINE
nextflow -version
NXF_OFFLINE=true nextflow -version
nextflow-author check-example
```

Both version probes should report 26.10.7. The example should report `"passed": true` after linting, running the synthetic profile, and checking its output. If the offline probe fails, check your PATH and repeat the online download with the same Nextflow home directory.

Generated projects target Nextflow 26.10.7. From the checkout, run `nextflow-author check examples/lines/spec.json` for a lint-only check that requires this exact version. Only `check-example` continues after warning about a different detected version. Its JSON reports the version used on success. An unreadable version or failed lint, run, or output comparison still fails the check.

## Standalone chat

Use the npm installation and complete the pipeline setup for the final lint check. Chat requires the optional OpenWorker SDK and its matching native runtime. If npm omitted optional packages, reinstall the archive in the same shell where you packed it.

```sh
npm install -g --include=optional "./$archive"
npm ls -g --all @openworkerai/harness-sdk
nextflow-author --help
```

Look for the SDK in npm's output and the chat command in the help text. Choose a provider and set `NEXTFLOW_AUTHOR_MODEL` to a model ID that supports tool calling. For OpenAI or Anthropic, supply the corresponding `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in your environment. For local use, install [Ollama](https://ollama.com/download), start its server on port 11434, and run `ollama list` to find an installed model.

Follow the [chat examples](../README.md#use-standalone-chat) to start a session. Enter `/quit` to exit. A coding-agent skill uses the host's model setup and can use the Python-only installation.

## Development

From the checkout, run `python3 test/test_tools.py` for the Python suite or `npm test` for both Python and Node tests. The real Nextflow checks above run separately.

For optional static analysis, install [mypy](https://mypy.readthedocs.io/en/stable/getting_started.html) in a separate environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install mypy
.venv/bin/mypy --python-version 3.10 --strict tools/*.py tools/nextflow-author test/test_tools.py
```

For additional module and schema checks, follow the [nf-core tools installation guide](https://nf-co.re/docs/nf-core-tools/CLI/installation). With Conda installed, create a dedicated environment if you do not already have one.

```sh
conda create -n bioinfo -c conda-forge -c bioconda nf-core nextflow
conda run -n bioinfo nf-core --version
```

Use the module lint instructions in the checkout's `docs/nf-module.md` when reviewing generated modules.
