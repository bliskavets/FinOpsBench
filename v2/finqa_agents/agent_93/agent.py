import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` to run the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    search_segments_by_name,
    list_metrics_for_segment,
    get_metric_value,
    list_available_top_n_values,
    get_top_customers_share_percent,
    compute_sales_amount,
    get_customer_group_sales,  # distraction
)

# We lazily (re)build the DB if missing so the tools work even in a fresh env.
try:
    from synthetic_db_generator_augmented import build_augmented_database  # type: ignore
except ImportError:  # pragma: no cover – should always be present
    build_augmented_database = None  # type: ignore

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – ensure the SQLite DB is present & populated
# ---------------------------------------------------------------------------

def _ensure_database_ready() -> None:
    """Create the augmented database if it does not yet exist."""
    if Path(DB_PATH).exists():
        return
    if build_augmented_database is None:
        raise RuntimeError("Database missing and generator unavailable.")
    build_augmented_database(DB_PATH)


###############################################################################
# Wrapper functions exposed as tools for the LLM – docstrings MUST list args
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the technical IDs of all business segments stored in the database.

    Returns:
        List[str]: Every segment_id sorted alphabetically.
    """
    return list_business_segments()


@_make_tool
def search_segments_by_name_tool(keyword: str) -> List[Tuple[str, str]]:
    """Find segments whose human-readable display name contains a keyword.

    Args:
        keyword (str): Sub-string to look for (case-insensitive).

    Returns:
        list[tuple[str, str]]: Tuples of (segment_id, display_name) that match.
    """
    return search_segments_by_name(keyword)


@_make_tool
def list_metrics_for_segment_tool(segment_id: str, year: int) -> List[str]:
    """List every financial metric available for *segment_id* in *year*.

    Args:
        segment_id (str): Canonical technical identifier of the segment.
        year (int): Fiscal year of interest (e.g., 2008).

    Returns:
        list[str]: Metric codes such as "NET_SALES", "CAPEX", etc.
    """
    return list_metrics_for_segment(segment_id, year)


@_make_tool
def get_metric_value_tool(segment_id: str, year: int, metric_code: str) -> float:
    """Retrieve the *value* (in millions of USD) for a metric.

    Args:
        segment_id (str): Technical identifier for the business segment.
        year (int): Fiscal year (e.g., 2008).
        metric_code (str): Code of the metric (e.g., "NET_SALES").

    Returns:
        float: Metric value in millions of dollars.
    """
    return get_metric_value(segment_id, year, metric_code)


@_make_tool
def list_available_top_n_values_tool(segment_id: str, year: int) -> List[int]:
    """Show which *top-N* customer share percentages are stored.

    Args:
        segment_id (str): Business segment identifier.
        year (int): Fiscal year being examined.

    Returns:
        list[int]: Values of *N* such as 3, 5, 10.
    """
    return list_available_top_n_values(segment_id, year)


@_make_tool
def get_top_customers_share_percent_tool(segment_id: str, year: int, top_n: int) -> float:
    """Percentage of net sales attributable to the segment’s top-*N* customers.

    Args:
        segment_id (str): Segment identifier.
        year (int): Fiscal year.
        top_n (int): Number of top customers (e.g., 5).

    Returns:
        float: Share percentage (0-100).
    """
    return get_top_customers_share_percent(segment_id, year, top_n)


@_make_tool
def compute_sales_amount_tool(net_sales_millions: float, share_percent: float) -> int:
    """Convenience: multiply *net_sales_millions* by *share_percent*.

    Args:
        net_sales_millions (float): Net sales in millions of dollars.
        share_percent (float): Percentage share (0-100).

    Returns:
        int: Rounded dollar amount (millions).
    """
    return compute_sales_amount(net_sales_millions, share_percent)


###############################################################################
# Distraction / supplementary tool (not needed for the optimal path)
###############################################################################


@_make_tool
def get_customer_group_sales_tool(segment_id: str, year: int, group_id: str) -> float:
    """Absolute sales for a customer group – decoy tool.

    Args:
        segment_id (str): Business segment.
        year (int): Fiscal year.
        group_id (str): Group identifier such as "DISTRIBUTORS".

    Returns:
        float: Sales in millions of USD.
    """
    return get_customer_group_sales(segment_id, year, group_id)


# ---------------------------------------------------------------------------
# Agent builder
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the tools declared above.

    Args:
        model_name (str): Chat-model name compatible with OpenAI API.
        api_key (str | None): API key.
        api_base (str | None): Base URL for the API (optional).

    Returns:
        ToolCallingAgent: Configured agent instance.
    """
    tool_objs = [
        list_business_segments_tool,
        search_segments_by_name_tool,
        list_metrics_for_segment_tool,
        get_metric_value_tool,
        list_available_top_n_values_tool,
        get_top_customers_share_percent_tool,
        compute_sales_amount_tool,
        get_customer_group_sales_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent using the provided system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL")

    args = parser.parse_args()

    # Ensure the database is ready before any tool gets called
    _ensure_database_ready()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()