"""Reviewed process recipes and the supported Nextflow version."""

SPEC_VERSION = 1
TEMPLATE_VERSION = 3
NEXTFLOW_VERSION = "26.10.7"

RECIPES = {
    "normalize_text": {
        "version": 1,
        "input": "text",
        "output": "text",
        "parameter": {"type": "boolean", "meaning": "Drop blank lines"},
        "process": "NORMALIZE_TEXT",
        "description": "Trim trailing whitespace and optionally drop blank lines.",
        "requires": {"awk": "POSIX awk available on PATH"},
        "suffix": ".normalized.txt",
        "command": r"""awk -v drop='${drop_blank}' '{ sub(/[[:space:]]+\$/, ""); if (length || drop == "false") print }' "${source}" > "${source.baseName}.normalized.txt" """.rstrip(),
    },
    "count_lines": {
        "version": 1,
        "input": "text",
        "output": "count",
        "parameter": None,
        "process": "COUNT_LINES",
        "description": "Write the input line count as one decimal number.",
        "requires": {"awk": "POSIX awk available on PATH"},
        "suffix": ".count.txt",
        "command": """awk 'END { print NR }' "${source}" > "${source.baseName}.count.txt" """.rstrip(),
    },
}


def list_recipes():
    """Expose the recipe input and output contracts to the CLI and its host agents."""
    fields = ("version", "description", "input", "output", "parameter", "requires")
    return [
        {"id": name, **{field: recipe[field] for field in fields}}
        for name, recipe in RECIPES.items()
    ]
