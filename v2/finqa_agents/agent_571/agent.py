import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – required in evaluation env
    raise ImportError(
        "The `smolagents` Python package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_by_keyword,
    get_exit_cost_payment_ids,
    get_payment_year,
    get_payment_amount,
    get_asset_impairment_for_year,  # distractor – not necessary for the task
)

###############################################################################
# Wrap each function with smolagents' @tool decorator so the LLM can call it  #
###############################################################################


@_make_tool
def list_companies_tool() -> list:  # noqa: D401
    """Return the alphabetically-sorted list of company names.

    Returns:
        list[str]: Sorted list of all company names present in the database.
    """
    return list_companies()


@_make_tool
def find_company_by_keyword_tool(keyword: str) -> list:  # noqa: D401
    """Find companies whose name contains the *keyword*.

    Args:
        keyword (str): Sub-string to search for inside company names (case-insensitive).

    Returns:
        list[tuple[int, str]]: A list with (company_id, company_name) tuples matching the query.
    """
    return find_company_by_keyword(keyword)


@_make_tool
def get_exit_cost_payment_ids_tool(company_id: int, start_year: int, end_year: int) -> list:  # noqa: D401
    """Return IDs of exit-cost cash-payment rows for *company_id*.

    Args:
        company_id (int): Internal identifier of the company.
        start_year (int): First fiscal year in the inclusive range.
        end_year (int): Last fiscal year in the inclusive range.

    Returns:
        list[int]: List of payment-record IDs ordered by year.
    """
    return get_exit_cost_payment_ids(company_id, start_year, end_year)


@_make_tool
def get_payment_year_tool(payment_id: int) -> int:  # noqa: D401
    """Return the calendar year associated with *payment_id*.

    Args:
        payment_id (int): Primary-key identifier of the payment record.

    Returns:
        int: Calendar year corresponding to that payment record.
    """
    return get_payment_year(payment_id)


@_make_tool
def get_payment_amount_tool(payment_id: int) -> int:  # noqa: D401
    """Return the cash-payment amount (in millions) for *payment_id*.

    Args:
        payment_id (int): Primary-key identifier of the payment record.

    Returns:
        int: Cash-payment amount expressed in millions of USD.
    """
    return get_payment_amount(payment_id)


# Distractor tool – not required for the optimal reasoning path
@_make_tool
def get_asset_impairment_for_year_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Return the asset-impairment charge (in millions) for *company_id*/*year*.

    Args:
        company_id (int): Internal identifier of the company.
        year (int): Fiscal year.

    Returns:
        int: Asset-impairment amount (millions of USD). **Irrelevant to the main question.**
    """
    return get_asset_impairment_for_year(company_id, year)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our toolset."""

    tools = [
        list_companies_tool,
        find_company_by_keyword_tool,
        get_exit_cost_payment_ids_tool,
        get_payment_year_tool,
        get_payment_amount_tool,
        get_asset_impairment_for_year_tool,  # present but unnecessary
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the PMI exit-cost QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where ONLY the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # For the verbose file we store the assistant output plus the structured message history
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
