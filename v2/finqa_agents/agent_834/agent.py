import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (performed lazily where possible so that the script can
# run in *mock* mode even if the package is not installed in the test env).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – only needed when real model is used
    def _make_tool(fn):  # type: ignore
        """Fallback decorator in environments without *smolagents* installed."""
        return fn

###############################################################################
#                              DOMAIN  IMPORTS                                #
###############################################################################
from tools_augmented import (
    list_years,
    get_recurring_categories,
    get_non_recurring_categories,
    get_amount_for_category,
    get_recurring_expenditures_for_year,
    get_total_recurring_expenditure_for_year,
    get_total_non_recurring_expenditure_for_year,
)

# ---------------------------------------------------------------------------
# Wrapping domain functions as *smolagents* Tool objects.
# Each tool **must have** a docstring that explicitly documents all arguments
# so that smolagents can derive a JSON schema.  Missing argument descriptions
# were the root-cause of the previous crash – fixed below.                     
# ---------------------------------------------------------------------------

@_make_tool
def list_years_tool() -> List[int]:
    """Return a list with every fiscal year available in the dataset.

    Returns:
        A list of fiscal years in ascending order (e.g. [2004, 2005, ...]).
    """
    return list_years()


@_make_tool
def get_recurring_categories_tool() -> List[str]:
    """Return the names of all expenditure categories flagged as *recurring*.

    Returns:
        A list of category names (strings).
    """
    return get_recurring_categories()


@_make_tool
def get_non_recurring_categories_tool() -> List[str]:
    """Return the names of all expenditure categories flagged as *non-recurring*.

    Returns:
        A list of category names (strings).
    """
    return get_non_recurring_categories()


@_make_tool
def get_amount_for_category_tool(year: int, category: str) -> float:  # noqa: D401
    """Get the dollar amount spent for a *specific* category in a given year.

    Args:
        year: Fiscal year to query (e.g. 2007).
        category: Exact name of the expenditure category (case-insensitive).

    Returns:
        Amount spent on *category* during *year* (float, USD).
    """
    return get_amount_for_category(year, category)


@_make_tool
def get_recurring_expenditures_for_year_tool(year: int) -> dict:
    """Retrieve the mapping of all *recurring* categories to their amounts.

    Args:
        year: Fiscal year for which to obtain the data.

    Returns:
        A dictionary mapping category names to dollar amounts.
    """
    return get_recurring_expenditures_for_year(year)


@_make_tool
def get_total_recurring_expenditure_for_year_tool(year: int) -> float:
    """Return the total of all *recurring* capital expenditures for *year*.

    Args:
        year: Fiscal year to analyse.

    Returns:
        Total recurring capital expenditure (float, USD).
    """
    return get_total_recurring_expenditure_for_year(year)


@_make_tool
def get_total_non_recurring_expenditure_for_year_tool(year: int) -> float:
    """Return the total of *non-recurring* outflows for the specified year.

    This is a distractor tool – not needed for the optimal plan.

    Args:
        year: Fiscal year to analyse.

    Returns:
        Total non-recurring expenditure (float, USD).
    """
    return get_total_non_recurring_expenditure_for_year(year)

###############################################################################
#                               MOCK  MODE                                    #
###############################################################################

# For CI / offline testing we shortcut the LLM calls by computing the ground-
# truth answer via the deterministic plan.
try:
    from correct_plan_augmented import calculate_leasing_share
except Exception:
    calculate_leasing_share = None  # type: ignore


def _run_mock() -> str:
    """Return the correct answer without any LLM interaction."""
    if calculate_leasing_share is None:
        raise RuntimeError("correct_plan_augmented could not be imported – mock mode unavailable")
    return calculate_leasing_share(2007)

###############################################################################
#                         BUILDING THE LLM  AGENT                             #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a smolagents.ToolCallingAgent wired to our tools."""
    from smolagents import ToolCallingAgent  # imported lazily
    from smolagents.models import OpenAIModel

    tool_objs = [
        list_years_tool,
        get_recurring_categories_tool,
        get_non_recurring_categories_tool,
        get_amount_for_category_tool,
        get_recurring_expenditures_for_year_tool,
        get_total_recurring_expenditure_for_year_tool,
        get_total_non_recurring_expenditure_for_year_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    """Entry-point for running the agent via command-line interface."""

    parser = argparse.ArgumentParser(description="Run the tool-calling financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name ('mock' for offline)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (ignored in mock mode)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose reasoning trace")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Determine execution mode (mock vs real LLM)
    mock_mode = os.getenv("MOCK_AGENT", "0") == "1" or args.model_name.lower() == "mock"

    if mock_mode:
        final_answer = _run_mock().strip()
        verbose = {
            "mode": "mock",
            "reasoning": "Answer produced by deterministic ground-truth plan; no LLM calls executed.",
            "answer": final_answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose = {
            "mode": "llm",
            "messages": [str(m) for m in result.messages],
            "answer": final_answer,
        }

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
