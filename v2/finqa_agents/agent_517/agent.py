import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation infra should supply it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py (database abstraction)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_statement_date,
    list_payment_categories,
    list_years_for_payments,
    get_payment_amount,
    sum_numbers,
    #  distractor helpers --------------------------------------------------
    random_payment,
    list_years_for_category_across_companies,
)

###############################################################################
# 1️⃣  Wrap the underlying Python callables so the LLM can invoke them        #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return a list of all company names present in the finance database."""

    return list_companies()


@_make_tool
def get_statement_date_tool(company_name: str) -> str:  # noqa: D401 – imperative style ok
    """Return the most recent statement date for the given company.

    Args:
        company_name: Exact name of the company whose statement date is needed.

    Returns:
        The latest statement date in ISO-8601 format (YYYY-MM-DD). If the
        company has no statement records, an empty string is returned.
    """

    return get_statement_date(company_name)


@_make_tool
def list_payment_categories_tool() -> List[str]:
    """Return every distinct payment category stored in the database."""

    return list_payment_categories()


@_make_tool
def list_years_for_payments_tool(company_name: str, category_name: str) -> List[int]:
    """Return the years for which *company_name* has payments within *category_name*.

    Args:
        company_name: Company whose payment years we want.
        category_name: Payment category (e.g., "long_term_debt").

    Returns:
        A sorted list of calendar years (integers).
    """

    return list_years_for_payments(company_name, category_name)


@_make_tool
def get_payment_amount_tool(company_name: str, category_name: str, year: int) -> int:
    """Return the payment amount (in thousands) for a given triple.

    Args:
        company_name: Name of the company.
        category_name: Payment category (e.g., "long_term_debt").
        year: Calendar year of interest.

    Returns:
        The amount already expressed in **thousands** of US dollars. 0 if the
        record does not exist.
    """

    return get_payment_amount(company_name, category_name, year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: List of integers.

    Returns:
        Sum of the input values.
    """

    return sum_numbers(numbers)

# ---------------------------------------------------------------------------
# Distraction / noise tools – not required for the optimal solution path
# ---------------------------------------------------------------------------


@_make_tool
def random_payment_tool(company_name: str) -> Tuple[int, int]:
    """Return a random (year, amount) pair from *any* payment category.

    Args:
        company_name: Company from which to pick a random payment.

    Returns:
        Tuple of (year, amount_in_thousands). Mainly a decoy tool.
    """

    return random_payment(company_name)


@_make_tool
def list_years_for_category_across_companies_tool(category_name: str) -> List[int]:
    """Return all distinct years in which *any* company recorded the category.

    Args:
        category_name: Payment category.

    Returns:
        Sorted list of years (integers).
    """

    return list_years_for_category_across_companies(category_name)

###############################################################################
# 2️⃣  Helper to build a ToolCallingAgent instance                            #
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smolagents.ToolCallingAgent wired to our finance tools."""

    toolset: List[Tool] = [
        list_companies_tool,
        get_statement_date_tool,
        list_payment_categories_tool,
        list_years_for_payments_tool,
        get_payment_amount_tool,
        sum_numbers_tool,
        #  distractors
        random_payment_tool,
        list_years_for_category_across_companies_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################


def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt txt file")
    parser.add_argument("--output", required=True, help="File to write ONLY the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI compatible API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt from disk
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build the agent and execute
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
