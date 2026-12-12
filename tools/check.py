"""Lint fresh renders and run the bundled synthetic fixture."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from project import write_project
from recipes import NEXTFLOW_VERSION
from scaffold import EXAMPLE


def check_project(spec, *, run_fixture=False):
    """Lint a fresh render in a temporary directory and optionally verify the bundled fixture."""
    # Check a trusted fresh render rather than executing files in a user project.
    with tempfile.TemporaryDirectory(prefix="nextflow-author-check-") as root:
        directory = Path(root) / "project"

        def nextflow(*arguments):
            """Run the pinned Nextflow toolchain offline with a per-command timeout."""
            return subprocess.run(
                ["nextflow", *arguments],
                cwd=directory,
                env={**os.environ, "NXF_OFFLINE": "true"},
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=True,
            ).stdout

        try:
            result = write_project(spec, directory)
            if not result["valid"]:
                return {"passed": False, "diagnostics": result["diagnostics"]}

            version = re.search(r"\bversion\s+(\S+)", nextflow("-version"))
            if version is None or version[1] != NEXTFLOW_VERSION:
                raise ValueError(f"The checker requires Nextflow {NEXTFLOW_VERSION}.")
            nextflow("lint", ".")
            if not run_fixture:
                return {"passed": True, "nextflow": NEXTFLOW_VERSION, "check": "lint"}

            nextflow("run", ".", "-profile", "test")
            expected = {
                "normalize/letters.normalized.txt": b"alpha\nbeta\n",
                "count/letters.normalized.count.txt": b"2\n",
            }
            for name, content in expected.items():
                if (directory / "results" / "test" / name).read_bytes() != content:
                    raise ValueError(f"Unexpected fixture output in {name}.")
            return {"passed": True, "nextflow": NEXTFLOW_VERSION, "fixture": "lines"}
        except subprocess.CalledProcessError as error:
            message = "\n".join(part for part in (str(error), error.stdout, error.stderr) if part)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            message = str(error)
        return {"passed": False, "message": message}


def check_example():
    """Render, lint, and run the reviewed example against its expected outputs."""
    spec = json.loads((EXAMPLE / "spec.json").read_text(encoding="utf-8"))
    return check_project(spec, run_fixture=True)
