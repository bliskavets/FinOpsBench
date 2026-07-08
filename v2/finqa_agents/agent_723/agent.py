import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation harness installs deps
    raise ImportError(
        "The 'smolagents' package is required for the agent to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers that query the augmented DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_intangible_categories,
    get_category_id,
    get_primary_name_for_category_id,
    list_stat_types_for_category,
    get_useful_life_stat,
    list_individual_assets_in_category,
)

# ---------------------------------------------------------------------------
# smolagents-compatible TOOL WRAPPERS
# ---------------------------------------------------------------------------


@_make_tool
def list_all_intangible_categories_tool() -> List[str]:
    """Return the *primary* names of every intangible-asset category that
    appears in the synthetic database.

    Returns:
        List[str]: Canonical category names sorted lexicographically.
    """

    return list_all_intangible_categories()


@_make_tool
def get_category_id_tool(name_or_alias: str) -> Optional[int]:
    """Resolve a textual category *name_or_alias* to its internal identifier.

    Args:
        name_or_alias (str): The category name (e.g. "purchased technology") or
            any recorded alias (case-insensitive).

    Returns:
        Optional[int]: ``category_id`` when a match exists, otherwise **None**.
    """

    return get_category_id(name_or_alias)


@_make_tool
def get_primary_name_for_category_id_tool(category_id: int) -> Optional[str]:
    """Return the canonical name for a given *category_id*.

    Args:
        category_id (int): Internal numeric identifier of the category.

    Returns:
        Optional[str]: The canonical category name, or **None** if the id does
        not exist.
    """

    return get_primary_name_for_category_id(category_id)


@_make_tool
def list_stat_types_for_category_tool(category_id: int) -> List[str]:
    """List all statistic-type labels stored for *category_id*.

    Args:
        category_id (int): Internal numeric identifier of the category.

    Returns:
        List[str]: Statistic labels (e.g., ["median", "weighted_average"].)
    """

    return list_stat_types_for_category(category_id)


@_make_tool
def get_useful_life_stat_tool(category_id: int, stat_type: str) -> Optional[int]:
    """Retrieve the number of *years* associated with a (category, stat_type).

    Args:
        category_id (int): Internal numeric identifier of the category.
        stat_type (str): Statistic label, for example "weighted_average".

    Returns:
        Optional[int]: Useful-life figure in years, or **None** if absent.
    """

    return get_useful_life_stat(category_id, stat_type)


# ----------------------------- DISTRACTOR TOOL -----------------------------

@_make_tool
def list_individual_assets_in_category_tool(category_name: str) -> List[str]:
    """Return names of individual intangible assets that belong to a category.

    This tool is *not* required for solving the target question; it merely adds
    noise to the toolset.

    Args:
        category_name (str): Canonical name (or alias) of the category.

    Returns:
        List[str]: Asset names sorted alphabetically. Empty list when the
        category does not exist or has no assets.
    """

    return list_individual_assets_in_category(category_name)


# ---------------------------------------------------------------------------
# Helper to assemble the agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to the toolset."""

    tool_registry = [
        list_all_intangible_categories_tool,
        get_category_id_tool,
        get_primary_name_for_category_id_tool,
        list_stat_types_for_category_tool,
        get_useful_life_stat_tool,
        list_individual_assets_in_category_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,  # ample headroom for the task
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the agent with the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure/OpenAI etc.)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results (plain answer + verbose JSON)
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "final_output": result.output,
        "messages": [m._asdict() if hasattr(m, "_asdict") else str(m) for m in result.messages],  # type: ignore
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
