import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents (light-weight tool-calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liquidity_account_types,
    get_liquidity_amount,
    list_income_statement_subcategories,
    get_income_statement_amount,
    get_interest_rate_sensitivity,
    compute_percentage,
)

###############################################################################
# Tool wrappers – every function is exposed to the LLM via smolagents.       #
# Each docstring MUST contain a description for *all* parameters so that     #
# smolagents can generate a correct JSON schema.                             #
###############################################################################

@make_tool
def list_liquidity_account_types_tool(year: int) -> List[str]:
    """Return the liquidity account types that exist for a fiscal year.

    Args:
        year: Fiscal year (e.g., 2016).

    Returns:
        A list of distinct liquidity account-type strings such as
        ["cash", "cash_equiv", "marketable_sec"].
    """
    return list_liquidity_account_types(year)


@make_tool
def get_liquidity_amount_tool(year: int, acct_type: str) -> float:
    """Get the monetary amount for one liquidity account type.

    Args:
        year: Fiscal year of interest (e.g., 2016).
        acct_type: The liquidity account type, for example ``"cash"`` or
            ``"marketable_sec"``.

    Returns:
        The amount in millions of USD held in the specified account type for
        the given year.
    """
    return get_liquidity_amount(year, acct_type)


@make_tool
def list_income_statement_subcategories_tool(year: int, category: str) -> List[str]:
    """List sub-categories within an income-statement category for a year.

    Args:
        year: Fiscal year (e.g., 2015).
        category: High-level income-statement category such as
            ``"other_income"`` or ``"expense"``.

    Returns:
        A list of sub-category names recorded for the specified category and
        year.
    """
    return list_income_statement_subcategories(year, category)


@make_tool
def get_income_statement_amount_tool(year: int, category: str, subcategory: str) -> float:
    """Fetch the amount for a specific income-statement line item.

    Args:
        year: Fiscal year (e.g., 2015).
        category: High-level category (e.g., ``"other_income"``).
        subcategory: The sub-category within *category* (e.g.,
            ``"interest_income"``).

    Returns:
        The amount, in millions of USD, recorded for the given
        (year, category, subcategory) tuple.
    """
    return get_income_statement_amount(year, category, subcategory)


@make_tool
def get_interest_rate_sensitivity_tool(year: int, scenario: str) -> float:
    """Return the delta in interest expense for a rate scenario (decoy tool).

    Args:
        year: Fiscal year (e.g., 2016).
        scenario: Scenario descriptor such as ``"plus_100bp"`` or
            ``"minus_100bp"``.

    Returns:
        The change in interest expense (millions of USD) under the specified
        scenario.
    """
    return get_interest_rate_sensitivity(year, scenario)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute *numerator* as a percentage of *denominator*.

    Args:
        numerator: The value that will become the *part* of the percentage.
        denominator: The *whole* against which the percentage is calculated.
        decimals: Number of decimal places to round the resulting percentage
            to. Defaults to ``1``.

    Returns:
        The percentage value, rounded to *decimals* decimal places.
    """
    return compute_percentage(numerator, denominator, decimals=decimals)

###############################################################################
# Helper – build the ToolCallingAgent                                         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the smolagents ToolCallingAgent wired to our domain tools.

    Args:
        model_name: The model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key: API key for the LLM provider (may be ``None`` if handled via
            environment variables).
        api_base: Optional alternative base URL for the LLM API.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run.
    """

    tool_objects = [
        list_liquidity_account_types_tool,
        get_liquidity_amount_tool,
        list_income_statement_subcategories_tool,
        get_income_statement_amount_tool,
        get_interest_rate_sensitivity_tool,  # distractor but available
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:
    """Run the financial-analysis agent and save both answer and trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt text
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Instantiate & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)  # RunResult with `.output` attribute
    final_answer = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert messages (may be complex objs) to serialisable form
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
