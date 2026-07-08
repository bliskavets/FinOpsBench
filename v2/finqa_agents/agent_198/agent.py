import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party framework (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env must provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    get_metrics_by_category,
    search_metrics,
    list_available_years,
    get_metric_amount,
    get_year_note,
    get_quarterly_breakdown,
    list_all_metrics,
)

###############################################################################
# Wrapper functions converted into smolagents Tool objects.
# IMPORTANT: Their docstrings **must** describe every argument for JSON schema
# generation.  We therefore employ Google-style docstrings with Args/Returns.
###############################################################################


@_tool
def list_categories_tool() -> List[str]:
    """Return the list of all high-level metric *categories* in the database.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_categories()


@_tool
def get_metrics_by_category_tool(category_name: str) -> List[str]:
    """Return every metric that belongs to *category_name*.

    Args:
        category_name: The exact name of the category as stored in the DB.

    Returns:
        An alphabetically sorted list with the metric names found inside the
        supplied category.  If the category does not exist, an empty list is
        returned.
    """

    return get_metrics_by_category(category_name)


@_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Fuzzy search metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: A substring to search for inside metric names.

    Returns:
        A list with every matching metric name.  The search is performed in a
        case-insensitive manner and the result list is sorted alphabetically.
    """

    return search_metrics(keyword)


@_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years for which any data exists in the database.

    Returns:
        A sorted list of four-digit years (e.g., ``[2016, 2017, 2018, ...]``).
    """

    return list_available_years()


@_tool
def get_metric_amount_tool(metric_name: str, year: int) -> Optional[int]:
    """Retrieve the amount (USD *millions*) for *metric_name* in *year*.

    Args:
        metric_name: The exact metric name as stored in the DB.
        year:        Four-digit fiscal year (e.g., 2018).

    Returns:
        The amount expressed in millions of USD as an ``int`` if found;
        otherwise ``None``.
    """

    return get_metric_amount(metric_name, year)


@_tool
def get_year_note_tool(year: int) -> Optional[str]:
    """Return the qualitative *note* attached to *year* if any.

    Args:
        year: Four-digit fiscal year (e.g., 2020).

    Returns:
        A free-text note string or ``None`` when no note is stored.
    """

    return get_year_note(year)


@_tool
def get_quarterly_breakdown_tool(metric_name: str, fiscal_year: int) -> List[Dict[str, Any]]:
    """Return Q1–Q4 amounts for *metric_name* in *fiscal_year*.

    Args:
        metric_name: Metric whose quarterly split is requested.
        fiscal_year: Fiscal year (four-digit) of interest.

    Returns:
        A list with four dictionaries (one per quarter) of the form
        ``{"quarter": <int>, "amount_mn": <int>}``.  If no data exists an
        empty list is returned.
    """

    return get_quarterly_breakdown(metric_name, fiscal_year)


@_tool
def list_all_metrics_tool() -> List[str]:
    """Return the names of **every** metric present in the database.

    Returns:
        A list with all metric names sorted alphabetically.  While useful for
        exploratory purposes, note that the list may be long.
    """

    return list_all_metrics()


# Consolidate tool objects for convenience
TOOLS: List[Tool] = [
    list_categories_tool,
    get_metrics_by_category_tool,
    search_metrics_tool,
    list_available_years_tool,
    get_metric_amount_tool,
    get_year_note_tool,
    get_quarterly_breakdown_tool,
    list_all_metrics_tool,
]

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent wired to our toolset
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* ready for use.

    Args:
        model_name: Name/ID of the chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    API key for the model provider (may be ``None`` if the
                     provider is configured via environment variables).
        api_base:   Optional alternative base URL for API requests.

    Returns:
        A configured ``ToolCallingAgent`` that can execute the tools defined
        above.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # enough room for exploration
        verbosity_level=0,     # set >0 for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip() if hasattr(agent_result, "output") else str(agent_result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Attempt to serialise detailed trace (fallback to string repr)
    try:
        verbose_json = json.dumps(agent_result.to_dict(), default=str)
    except Exception:
        verbose_json = json.dumps({"result": repr(agent_result)})

    Path(args.output_verbose).write_text(verbose_json)


if __name__ == "__main__":
    main()