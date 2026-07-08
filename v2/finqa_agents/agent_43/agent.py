import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_year_id,
    get_threshold_id,
    get_total_trading_days_by_ids,
    get_gain_days_above_threshold_by_ids,
    calculate_percentage,
    list_all_companies,
    get_department_names,
    get_daily_price,
)

###############################################################################
# ----------------------  smolagents tool wrappers  --------------------------
###############################################################################
# NOTE: every function decorated with @make_tool **must** declare type hints
# for **all** parameters so that smolagents can derive a JSON schema. We create
# thin wrappers that simply forward to the domain logic while satisfying this
# requirement.
###############################################################################

@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric *company_id* for a given company name.

    Args:
        company_name: Exact official company name.
    Returns:
        Surrogate key (int) that uniquely identifies the company in the DB.
    """
    return get_company_id(company_name)


@make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar year (e.g. 2012) into its internal *year_id*.

    Args:
        year: Four-digit calendar year.
    Returns:
        Surrogate key corresponding to the given year.
    """
    return get_year_id(year)


@make_tool
def get_threshold_id_tool(threshold_millions: int) -> int:
    """Return the internal key for a gain-threshold amount (in millions USD).

    Args:
        threshold_millions: Monetary threshold expressed in millions of USD.
    Returns:
        Surrogate key for the threshold amount.
    """
    return get_threshold_id(threshold_millions)


@make_tool
def get_total_trading_days_by_ids_tool(company_id: int, year_id: int) -> int:
    """Return total trading days for a (*company_id*, *year_id*) pair.

    Args:
        company_id: Company surrogate key.
        year_id: Year surrogate key.
    Returns:
        Number of trading days recorded for that pair.
    """
    return get_total_trading_days_by_ids(company_id, year_id)


@make_tool
def get_gain_days_above_threshold_by_ids_tool(
    company_id: int, year_id: int, threshold_id: int
) -> int:
    """Return how many days gains exceeded the threshold for the given IDs.

    Args:
        company_id: Company surrogate key.
        year_id: Year surrogate key.
        threshold_id: Threshold surrogate key.
    Returns:
        Integer count of days.
    """
    return get_gain_days_above_threshold_by_ids(company_id, year_id, threshold_id)


@make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute part/whole * 100 and format as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator.
        decimals: Number of decimal places in the result (default 1).
    Returns:
        Percentage string (e.g., "3.1%").
    """
    return calculate_percentage(part, whole, decimals)


# ---------------------------  Distraction tools  ----------------------------

@make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of all company names in the DB."""
    return list_all_companies()


@make_tool
def get_department_names_tool() -> List[str]:
    """Return the names of corporate departments stored in the DB."""
    return get_department_names()


@make_tool
def get_daily_price_tool(company_name: str, date: str) -> Optional[float]:
    """Return the *closing* share price for a company on a given ISO date.

    Args:
        company_name: Exact company name.
        date: ISO-8601 date (YYYY-MM-DD).
    Returns:
        Closing price as float, or *None* if data is unavailable.
    """
    return get_daily_price(company_name, date)

###############################################################################
# ---------------------------  Agent factory  --------------------------------
###############################################################################

def build_agent(
    model_name: str, api_key: Optional[str], api_base: Optional[str]
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all declared tools."""

    tools = [
        get_company_id_tool,
        get_year_id_tool,
        get_threshold_id_tool,
        get_total_trading_days_by_ids_tool,
        get_gain_days_above_threshold_by_ids_tool,
        calculate_percentage_tool,
        # Red-herring tools
        list_all_companies_tool,
        get_department_names_tool,
        get_daily_price_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# ------------------------------  Helpers  -----------------------------------
###############################################################################

def _extract_answer(run_result: Any) -> str:
    """Return the final answer string from the agent's run result."""
    if hasattr(run_result, "output"):
        return str(run_result.output).strip()
    return str(run_result).strip()


def _serialise_messages(run_result: Any) -> List[Any]:
    """Convert agent messages to basic Python objects for JSON dumping."""
    msgs = getattr(run_result, "messages", [])
    serialised: List[Any] = []
    for m in msgs:
        if hasattr(m, "dict"):
            serialised.append(m.dict())
        else:
            serialised.append(str(m))
    return serialised

###############################################################################
# --------------------------------  CLI  -------------------------------------
###############################################################################

def main() -> None:  # noqa: D401 – simple entry-point
    parser = argparse.ArgumentParser(
        description="Run the tool-calling agent on the finance question"
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool calls will be stored",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # Extract outputs
    final_answer = _extract_answer(run_result)
    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(run_result),
    }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    # Permit deep recursion in case the model creates nested tool calls
    sys.setrecursionlimit(10_000)
    main()
