import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – needs smolagents first
    list_all_categories,
    search_categories_by_keyword,
    get_available_years_for_category,
    list_metric_types,
    get_metric_value,
    sum_metric_values,
    get_category_metadata,
)

################################################################################
#                              TOOL WRAPPERS                                   #
################################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return all investment category names stored in the database."""

    return list_all_categories()


@_make_tool
def search_categories_by_keyword_tool(keyword: str) -> List[str]:
    """Search for category names that contain a *keyword* (case-insensitive).

    Args:
        keyword: Sub-string that must appear in the category name.

    Returns:
        A list of category names that contain *keyword* (may be empty).
    """

    return search_categories_by_keyword(keyword)


@_make_tool
def get_available_years_for_category_tool(category: str) -> List[int]:
    """Retrieve fiscal years for which *any* metrics exist for *category*.

    Args:
        category: Exact category name (as returned by list_all_categories).

    Returns:
        Sorted list of calendar years available for that category.
    """

    return get_available_years_for_category(category)


@_make_tool
def list_metric_types_tool(category: str, year: int) -> List[str]:
    """List all metric types recorded for the (*category*, *year*) pair.

    Args:
        category: Exact category name.
        year: Four-digit calendar year.

    Returns:
        Alphabetically sorted list of metric-type strings.
    """

    return list_metric_types(category, year)


@_make_tool
def get_metric_value_tool(category: str, year: int, metric_type: str) -> int:
    """Fetch a specific metric value for (*category*, *year*, *metric_type*).

    Args:
        category: Investment category name.
        year: Calendar year (e.g., 2015).
        metric_type: One of the metric types available for that category/year
            (e.g., ``market_change`` or ``fx_impact``).

    Returns:
        Metric value expressed in *millions* of U.S. dollars (may be negative).
    """

    return get_metric_value(category, year, metric_type)


@_make_tool
def sum_metric_values_tool(category: str, year: int, metric_types: List[str]) -> int:
    """Return the arithmetic **sum** of multiple metric values.

    Args:
        category: Category name.
        year: Calendar year.
        metric_types: List of metric-type strings to be summed.

    Returns:
        Sum of metric values (millions of USD; can be negative).
    """

    return sum_metric_values(category, year, metric_types)


@_make_tool
def get_category_metadata_tool(category: str) -> Dict[str, str]:
    """Return descriptive metadata (noise information) for *category*.

    Args:
        category: Category name.

    Returns:
        Dictionary with keys ``product_group``, ``risk_profile``, and ``region``.
    """

    return get_category_metadata(category)

################################################################################
#                           AGENT CONSTRUCTION                                 #
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a ToolCallingAgent bound to our toolset."""

    toolkit = [
        list_all_categories_tool,
        search_categories_by_keyword_tool,
        get_available_years_for_category_tool,
        list_metric_types_tool,
        get_metric_value_tool,
        sum_metric_values_tool,
        get_category_metadata_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolkit,
        model=model,
        max_steps=15,
        verbosity_level=1,  # minimal console noise; full trace captured separately
        return_full_result=True,
    )

################################################################################
#                                 UTILITIES                                    #
################################################################################

def _serialise_messages(messages: Any) -> Any:
    """Convert ChatMessage objects (or similar) to JSON-serialisable data."""

    if not isinstance(messages, list):
        return str(messages)

    serialised: List[Dict[str, str]] = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is None or content is None:
            serialised.append(str(m))
        else:
            serialised.append({"role": role, "content": content})
    return serialised

################################################################################
#                                   CLI MAIN                                   #
################################################################################

def main() -> None:
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to write the full agent trace (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # "result" may be a plain string or a smolagents AgentResult object.
    if isinstance(result, str):
        final_answer = result.strip()
        messages = []
    else:
        final_answer = str(getattr(result, "output", "")).strip()
        messages = getattr(result, "messages", [])

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
