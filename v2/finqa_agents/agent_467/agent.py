import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents (light-weight agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_asset_class_id,
    get_plan_type_id,
    get_plan_year_id,
    get_permitted_range,
    calculate_percentage_difference,
    list_available_asset_classes,
    get_average_min_percent_for_category,
)

# ===========================================================================
#  Tool wrappers (decorated with smolagents.tools.tool)
#  Each docstring MUST contain an explicit description of *all* arguments so
#  that smolagents can derive an OpenAI-compatible JSON schema.
# ===========================================================================

@_make_tool
def get_asset_class_id_tool(asset_class_name: str) -> int:
    """Return the internal identifier for an asset-class name.

    Args:
        asset_class_name: Human-readable name of the asset class (e.g. "U.S. Equities").
    Returns:
        Integer primary-key ID of the asset class.
    """
    return get_asset_class_id(asset_class_name)


@_make_tool
def get_plan_type_id_tool(plan_type_name: str) -> int:
    """Return the internal identifier for a pension plan type.

    Args:
        plan_type_name: Name of the plan type, for example "Master Trust".
    Returns:
        Integer primary-key ID of the plan type.
    """
    return get_plan_type_id(plan_type_name)


@_make_tool
def get_plan_year_id_tool(plan_type_id: int, fiscal_year: int) -> int:
    """Return the identifier for a fiscal year within a given plan type.

    Args:
        plan_type_id: ID obtained from ``get_plan_type_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2018).
    Returns:
        Integer primary-key ID representing that (plan_type, year) tuple.
    """
    return get_plan_year_id(plan_type_id, fiscal_year)


@_make_tool
def get_permitted_range_tool(asset_class_id: int, plan_year_id: int) -> Tuple[int, int]:
    """Return the permitted (minimum %, maximum %) range for an asset class.

    Args:
        asset_class_id: ID of the asset class (from ``get_asset_class_id_tool``).
        plan_year_id:   ID of the plan year (from ``get_plan_year_id_tool``).
    Returns:
        Tuple ``(min_percent, max_percent)`` expressed as integers.
    """
    return get_permitted_range(asset_class_id, plan_year_id)


@_make_tool
def calculate_percentage_difference_tool(min_percent: int, max_percent: int) -> int:
    """Return ``max_percent – min_percent`` (percentage-point spread).

    Args:
        min_percent: Lower bound of the permitted range.
        max_percent: Upper bound of the permitted range.
    Returns:
        Difference between ``max_percent`` and ``min_percent`` in percentage points.
    """
    return calculate_percentage_difference(min_percent, max_percent)

# ---------------------------------------------------------------------------
#  Supplementary / distractor tools (NOT required for the optimal solution)
# ---------------------------------------------------------------------------

@_make_tool
def list_available_asset_classes_tool() -> List[str]:
    """Return a list of all asset-class names currently stored in the database.

    Returns:
        List of asset-class names sorted alphabetically.
    """
    return list_available_asset_classes()


@_make_tool
def get_average_min_percent_for_category_tool(category: str, fiscal_year: int) -> float:
    """Return the average *minimum* percentage for an asset class *category* and year.

    Args:
        category: Asset-class category such as "Debt" or "Alternatives" (case-insensitive).
        fiscal_year: Four-digit fiscal year (e.g. 2018).
    Returns:
        Average of ``min_percent`` values (as a float) for the requested category and year.
    """
    return get_average_min_percent_for_category(category, fiscal_year)

# ---------------------------------------------------------------------------
#  Helper : build the ToolCallingAgent wired to the tools above
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name:  Name / ID of the OpenAI-compatible chat model to use.
        api_key:     API key for authenticating with the model provider.
        api_base:    Optional custom API base URL.
    Returns:
        Configured ``ToolCallingAgent`` instance ready for ``run``.
    """
    tools: List[Tool] = [
        get_asset_class_id_tool,
        get_plan_type_id_tool,
        get_plan_year_id_tool,
        get_permitted_range_tool,
        calculate_percentage_difference_tool,
        list_available_asset_classes_tool,
        get_average_min_percent_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,
    )

# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the pension-plan QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible endpoint.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the concise answer (strip to ensure no trailing newlines)
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist a verbose JSON trace (serialisable representation)
    verbose_payload = {
        "output": result.output,
        "messages": [str(msg) for msg in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
