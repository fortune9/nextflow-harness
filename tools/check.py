"""Lint fresh renders and run the bundled synthetic fixture."""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Literal, TypedDict

from project import write_project
from recipes import NEXTFLOW_VERSION
from scaffold import EXAMPLE
from spec import Diagnostic


class LintSuccess(TypedDict):
    """Identify the Nextflow version used for a successful lint."""

    passed: Literal[True]
    nextflow: str
    check: Literal["lint"]


class FixtureSuccess(TypedDict):
    """Identify the verified fixture and Nextflow version."""

    passed: Literal[True]
    nextflow: str
    fixture: str


class ValidationFailure(TypedDict):
    """Return field diagnostics when validation prevents checking."""

    passed: Literal[False]
    diagnostics: list[Diagnostic]


class CheckFailure(TypedDict):
    """Report an execution or fixture comparison error."""

    passed: Literal[False]
    message: str


CheckResult = LintSuccess | FixtureSuccess | ValidationFailure | CheckFailure


def check_project(spec: object, *, run_fixture: bool = False) -> CheckResult:
    """Lint a fresh render in a temporary directory.

    Args:
        spec: Arbitrary decoded JSON.
        run_fixture: Verify the bundled example, warning if Nextflow differs
            from the pinned version. Lint-only checks require the exact pin.

    Returns:
        Check status with verification metadata, diagnostics, or an error message.
    """
    # Check a trusted fresh render rather than executing files in a user project.
    with tempfile.TemporaryDirectory(prefix="nextflow-author-check-") as root:
        directory = Path(root) / "project"

        def nextflow(*arguments: str) -> str:
            """Run Nextflow offline in the fresh project.

            Args:
                *arguments: Nextflow command and flags.

            Returns:
                Decoded standard output.

            Raises:
                subprocess.CalledProcessError: The command failed.
                subprocess.TimeoutExpired: The command exceeded its time limit.
                OSError: Nextflow could not be started.
            """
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
            if not run_fixture and (version is None or version[1] != NEXTFLOW_VERSION):
                raise ValueError(f"The checker requires Nextflow {NEXTFLOW_VERSION}.")
            if version is None or not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+]\S+)?", version[1]):
                raise ValueError("Could not determine the installed Nextflow version.")
            detected = version[1]
            if detected != NEXTFLOW_VERSION:
                print(
                    f"Warning: Running check-example with Nextflow {detected} "
                    f"instead of the pinned {NEXTFLOW_VERSION}. Results may differ.",
                    file=sys.stderr,
                    flush=True,
                )
            nextflow("lint", ".")
            if not run_fixture:
                return {"passed": True, "nextflow": detected, "check": "lint"}

            nextflow("run", ".", "-profile", "test")
            expected = {
                "normalize/letters.normalized.txt": b"alpha\nbeta\n",
                "count/letters.normalized.count.txt": b"2\n",
            }
            for name, content in expected.items():
                if (directory / "results" / "test" / name).read_bytes() != content:
                    raise ValueError(f"Unexpected fixture output in {name}.")
            return {"passed": True, "nextflow": detected, "fixture": "lines"}
        except subprocess.CalledProcessError as error:
            message = "\n".join(part for part in (str(error), error.stdout, error.stderr) if part)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            message = str(error)
        return {"passed": False, "message": message}


def check_example() -> CheckResult:
    """Render, lint, and run the reviewed example.

    Returns:
        Check status after comparing published results with expected bytes.

    Raises:
        OSError: The bundled specification could not be read.
        ValueError: The bundled specification could not be decoded.
    """
    spec = json.loads((EXAMPLE / "spec.json").read_text(encoding="utf-8"))
    return check_project(spec, run_fixture=True)
