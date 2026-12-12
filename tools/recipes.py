"""Reviewed process recipes and the supported Nextflow version."""

from typing import Literal, TypedDict


class RecipeParameter(TypedDict):
    """Describe the boolean input accepted by a configurable recipe."""

    type: Literal["boolean"]
    meaning: str


class RecipeContract(TypedDict):
    """Describe the public fields shared by recipes and catalog entries."""

    version: int
    description: str
    input: str
    output: str
    parameter: RecipeParameter | None
    requires: dict[str, str]


class Recipe(RecipeContract):
    """Include the private rendering instructions for a reviewed process."""

    process: str
    suffix: str
    command: str


class CatalogEntry(RecipeContract):
    """Identify a recipe in the public CLI catalog."""

    id: str


SPEC_VERSION = 1
TEMPLATE_VERSION = 3
NEXTFLOW_VERSION = "26.10.7"

RECIPES: dict[str, Recipe] = {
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


def list_recipes() -> list[CatalogEntry]:
    """List reviewed recipes in catalog order.

    Returns:
        Public contracts with process commands and template details omitted.
    """
    return [
        {
            "id": name,
            "version": recipe["version"],
            "description": recipe["description"],
            "input": recipe["input"],
            "output": recipe["output"],
            "parameter": recipe["parameter"],
            "requires": recipe["requires"],
        }
        for name, recipe in RECIPES.items()
    ]
