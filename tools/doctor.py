"""Inspect local prerequisites without running pipelines or contacting providers."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, TypedDict

from recipes import NEXTFLOW_VERSION


class Check(TypedDict):
    """Describe one installed prerequisite or the action needed to use it."""

    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str


class Groups(TypedDict):
    """Separate active command requirements from optional capabilities."""

    core: list[Check]
    pipeline: list[Check]
    chat: list[Check]
    development: list[Check]


class Report(TypedDict):
    """Report whether the current entry point meets its core requirements."""

    passed: bool
    groups: Groups


def probe(*command: str, cwd: Path | None = None) -> str:
    """Run a bounded, local availability or version probe.

    Args:
        *command: Executable and arguments, without a shell.
        cwd: Package directory for Node module resolution.

    Returns:
        Combined output, or an empty string if the probe failed.
    """
    # The launcher can fetch a missing runtime even in offline mode. Point
    # bootstrap requests at an unavailable local file as a second safeguard.
    env = {
        **os.environ,
        "NXF_OFFLINE": "true",
        "NXF_DISABLE_CHECK_LATEST": "true",
        "NXF_URL": "file:///dev/null/nextflow",
        "NXF_BASE": "file:///dev/null",
        "npm_config_offline": "true",
        "npm_config_update_notifier": "false",
    }
    try:
        result = subprocess.run(
            command, cwd=cwd, env=env, timeout=8, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
            errors="replace", check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def check(name: str, detected: str, remedy: str, *, required: bool = False) -> Check:
    """Classify one prerequisite.

    Args:
        name: Display name of the dependency.
        detected: Verified version or availability, empty on failure.
        remedy: Advice for a failed probe.
        required: Whether failure blocks the active entry point.

    Returns:
        A successful check, optional warning, or core failure.
    """
    return {
        "name": name,
        "status": "ok" if detected else "fail" if required else "warn",
        "detail": detected or remedy,
    }


def pipeline_checks() -> list[Check]:
    """Inspect tools needed for generated pipelines.

    Returns:
        Local runtime checks with the exact lint version requirement.
    """
    java = re.search(r'\bversion "(\d+)[^"]*"', probe("java", "-version"))
    bash = re.search(r"\bversion (\d+)\.(\d+)", probe("bash", "--version"))
    # A launcher missing its cached runtime may create nxf-tmp files.
    try:
        with TemporaryDirectory(prefix="nextflow-author-doctor-") as directory:
            output = probe("nextflow", "-version", cwd=Path(directory))
    except OSError:
        output = ""
    version = re.search(r"\bversion\s+(\d+\.\d+\.\d+[-+\w.]*)", output)
    detected = version[1] if version else ""
    remedy = f"Install Nextflow and cache {NEXTFLOW_VERSION} with nextflow -version."
    if detected and detected != NEXTFLOW_VERSION:
        remedy = f"Found {detected}. check requires {NEXTFLOW_VERSION}. check-example warns and continues."
    return [
        check("Nextflow", detected if detected == NEXTFLOW_VERSION else "", remedy),
        check("Java", java[1] if java and 17 <= int(java[1]) <= 26 else "", "Install Java 17–26."),
        check("Bash", f"{bash[1]}.{bash[2]}" if bash and (int(bash[1]), int(bash[2])) >= (3, 2)
              else "", "Install Bash 3.2 or newer."),
        check("awk", "available" if probe("awk", 'BEGIN { print 1 }') == "1" else "",
              "Install a POSIX awk implementation."),
    ]


def diagnose(node_path: str | None = None) -> Report:
    """Inspect the dependencies for each CLI capability.

    Args:
        node_path: Running Node executable when invoked through the npm wrapper.

    Returns:
        Grouped checks with success determined by the active core only.
    """
    python_version = sys.version.split()[0] if sys.version_info >= (3, 10) else ""
    core = [check("Python", python_version, "Install Python 3.10 or newer.", required=True)]
    chat: list[Check] = []
    node = node_path or "node"
    version = re.fullmatch(r"v(\d+)\.\d+\.\d+.*", probe(node, "--version"))
    active = node_path is not None
    supported = version and int(version[1]) >= 22
    (core if active else chat).append(check(
        "Node.js", version[0] if version and supported else "",
        "Install Node.js 22 or newer.", required=active,
    ))
    npm = probe("npm", "--version")
    chat.append(check("npm", npm if re.fullmatch(r"\d+\.\d+\.\d+.*", npm) else "",
                      "Install npm with Node.js."))
    # Resolve as an ES module from the package, without loading SDK or native code.
    sdk = probe(
        node, "--input-type=module", "-e",
        "import { statSync } from 'node:fs'; "
        "if (statSync(new URL(import.meta.resolve('@openworkerai/harness-sdk'))).isFile()) "
        "console.log('resolved')",
        cwd=Path(__file__).resolve().parents[1] / "src",
    ) if supported else ""
    chat.append(check("@openworkerai/harness-sdk", "resolved" if sdk == "resolved" else "",
                      "Use Node.js 22+ and install the npm package with --include=optional."))
    mypy = re.search(r"\bmypy (\d+\.\d+[.\w-]*)", probe("mypy", "--version"))
    # nf-core can check for updates during startup. Only inspect PATH.
    development = [
        check("mypy", mypy[1] if mypy else "", "Install mypy for static analysis."),
        check("nf-core", "on PATH" if shutil.which("nf-core") else "",
              "Activate the environment containing nf-core tools."),
    ]
    groups: Groups = {
        "core": core, "pipeline": pipeline_checks(), "chat": chat, "development": development,
    }
    return {"passed": all(item["status"] == "ok" for item in core), "groups": groups}


def doctor(as_json: bool) -> int:
    """Print a local prerequisite report.

    Args:
        as_json: Emit machine-readable JSON instead of grouped text.

    Returns:
        Zero if core requirements are met, otherwise one.
    """
    report = diagnose(os.environ.get("NEXTFLOW_AUTHOR_NODE_EXECUTABLE"))
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        groups = report["groups"]
        for heading, checks in (
            ("Core", groups["core"]), ("Pipeline checks and execution", groups["pipeline"]),
            ("Standalone chat", groups["chat"]), ("Development", groups["development"]),
        ):
            print(heading)
            for item in checks:
                print(f"  [{item['status']}] {item['name']}  {item['detail']}")
        print("See docs/prerequisites.md for setup instructions.")
    return int(not report["passed"])
