import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – required in the exec env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific utilities imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_risk_measures,
    get_risk_measure_id,
    list_asset_categories,
    get_asset_category_id,
    list_years_with_data,
    get_market_risk_amount_by_ids,
    get_total_risk_for_year_and_measure,
    get_risk_time_series,
    get_random_finance_fact,
)

###############################################################################
#  Wrap each low-level Python function with `@tool` so the LLM can call it.   #
###############################################################################


@_make_tool
def list_risk_measures_tool() -> List[str]:
    """Return every distinct risk-measure name present in the database.

    Returns:
        A list of human-readable risk-measure names sorted alphabetically.
    """
    return list_risk_measures()


@_make_tool
def get_risk_measure_id_tool(measure_name: str) -> Optional[int]:
    """Resolve a risk-measure *name* to its internal numeric identifier.

    Args:
        measure_name: Human-readable risk-measure name (e.g. "10pct_decline").

    Returns:
        The primary-key ID associated with *measure_name*, or ``None`` if the
        name does not exist in the database.
    """
    return get_risk_measure_id(measure_name)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """List all available asset-category names (e.g. Equity, Debt).

    Returns:
        Alphabetically-sorted list of asset-category names.
    """
    return list_asset_categories()


@_make_tool
def get_asset_category_id_tool(category_name: str) -> Optional[int]:
    """Resolve an asset-category *name* to its internal numeric identifier.

    Args:
        category_name: Asset-category name such as "Debt" or "Equity".

    Returns:
        The primary-key ID for *category_name*, or ``None`` if not found.
    """
    return get_asset_category_id(category_name)


@_make_tool
def list_years_with_data_tool() -> List[int]:
    """Return all calendar years for which any market-risk data exist.

    Returns:
        Sorted list of integers representing years (e.g. 2017, 2018 …).
    """
    return list_years_with_data()


@_make_tool
def get_market_risk_amount_by_ids_tool(
    category_id: int,
    year: int,
    risk_measure_id: int,
) -> Optional[float]:
    """Fetch the market-risk *amount* (USD millions) for a DB triple.

    Args:
        category_id: Internal ID for the asset category.
        year: Calendar year (e.g., 2018).
        risk_measure_id: Internal ID for the risk-measure type.

    Returns:
        Amount (in millions) if the row exists; otherwise ``None``.
    """
    return get_market_risk_amount_by_ids(
        category_id=category_id, year=year, risk_measure_id=risk_measure_id
    )


@_make_tool
def get_total_risk_for_year_and_measure_tool(year: int, measure_name: str) -> Optional[float]:
    """Convenience helper returning the *Total* row for a year/measure.

    Args:
        year: Calendar year (e.g., 2018).
        measure_name: Risk-measure name (e.g., "10pct_decline").

    Returns:
        Market-risk amount for category "Total", or ``None`` if absent.
    """
    return get_total_risk_for_year_and_measure(year, measure_name)


@_make_tool
def get_risk_time_series_tool(category_name: str, measure_name: str) -> List[Tuple[int, float]]:
    """Return a list of (year, amount) pairs for a given category/measure.

    Args:
        category_name: Asset-category name (e.g., "Equity").
        measure_name: Risk-measure name (e.g., "10pct_decline").

    Returns:
        Sorted list of tuples ``(year, amount_millions)``.
    """
    return get_risk_time_series(category_name, measure_name)


@_make_tool
def get_random_finance_fact_tool(seed: Optional[int] = None) -> str:
    """Return a random finance trivia fact (purely decorative).

    Args:
        seed: Optional RNG seed to obtain deterministic output.

    Returns:
        A short finance-related factoid string.
    """
    return get_random_finance_fact(seed)


###############################################################################
#  Agent factory                                                             #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to all exposed tools."""

    tool_objects: List[Tool] = [
        list_risk_measures_tool,
        get_risk_measure_id_tool,
        list_asset_categories_tool,
        get_asset_category_id_tool,
        list_years_with_data_tool,
        get_market_risk_amount_by_ids_tool,
        get_total_risk_for_year_and_measure_tool,
        get_risk_time_series_tool,
        get_random_finance_fact_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#  CLI entry-point as required by the evaluation harness                      #
###############################################################################

def main() -> None:
    """Run the tool-calling agent on the given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (if any).")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # Extract the final answer & full conversation
    try:
        final_answer = str(agent_result.output).strip()
        messages = agent_result.messages  # type: ignore[attr-defined]
    except AttributeError:
        final_answer = str(agent_result).strip()
        messages = "[conversation history unavailable]"

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": str(messages)}, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    main()
