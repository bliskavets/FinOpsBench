import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_expense_for_unit,
    get_expenses_by_category_year,
    aggregate_amounts,
    compute_percent_change,
    # Distractors
    get_currency_rate,
    convert_to_usd,
)

###############################################################################
# Wrap each function as a smolagents Tool with *complete* docstrings.
###############################################################################


@_make_tool
def list_business_units_tool(company: str = "Zimmer Holdings Inc.") -> List[str]:
    """Return all business-unit names that belong to *company*.

    Args:
        company: The legal name of the company whose business units you want to
            retrieve.  Defaults to "Zimmer Holdings Inc.".

    Returns:
        A list of business-unit names (strings) ordered by their internal id
        value.
    """

    return list_business_units(company)


@_make_tool
def get_expense_for_unit_tool(unit_name: str, category_name: str, year: int) -> float:
    """Retrieve the expense amount (in millions) for the given parameters.

    Args:
        unit_name: Name of the business unit, e.g. "Corporate".
        category_name: Expense category, e.g. "information technology integration".
        year: Fiscal year as a four-digit integer, e.g. 2007.

    Returns:
        The expense amount expressed in **millions** of U.S. dollars.
    """

    return float(get_expense_for_unit(unit_name, category_name, year))


@_make_tool
def get_expenses_by_category_year_tool(category_name: str, year: int) -> List[Tuple[str, float]]:
    """Return all business-unit expenses for *category_name* in *year*.

    Args:
        category_name: Expense category of interest.
        year: Fiscal year.

    Returns:
        A list of tuples where each tuple is ``(business_unit_name, amount)``.
        The *amount* is in millions of U.S. dollars.
    """

    return get_expenses_by_category_year(category_name, year)


@_make_tool
def aggregate_amounts_tool(numbers: List[float]) -> float:
    """Sum a list of numeric values.

    Args:
        numbers: A list of floating-point numbers.

    Returns:
        The arithmetic sum of the values in *numbers*.
    """

    cleaned = [float(x) for x in numbers]
    return aggregate_amounts(cleaned)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change between *old_value* and *new_value*.

    The formula used is ``((old_value − new_value) / new_value) * 100``.

    Args:
        old_value: The earlier period amount.
        new_value: The later period amount (denominator).

    Returns:
        The percent change expressed as a floating-point number.  A positive
        value indicates a decrease from *new_value* to *old_value*.
    """

    return compute_percent_change(old_value, new_value)

# ---------------------------------------------------------------------------
# Distractor tools – correctly documented but not needed for the solution.
# ---------------------------------------------------------------------------


@_make_tool
def get_currency_rate_tool(currency: str, year: int) -> float:
    """Return the stored FX rate against USD for *currency* in *year*.

    Args:
        currency: ISO currency code (e.g., "EUR").
        year: Fiscal year.

    Returns:
        Units of *currency* per one U.S. dollar.
    """

    return get_currency_rate(currency, year)


@_make_tool
def convert_to_usd_tool(amount_local: float, currency: str, year: int) -> float:
    """Convert *amount_local* into USD using the stored FX rate.

    Args:
        amount_local: Monetary amount in the *currency*'s units.
        currency: ISO currency code.
        year: Fiscal year of the FX rate to apply.

    Returns:
        The equivalent amount in U.S. dollars.
    """

    return convert_to_usd(amount_local, currency, year)

###############################################################################
# Factory to construct an LLM-powered ToolCallingAgent wired with all tools.
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent instance with our finance-related toolset.

    Args:
        model_name: The HuggingFace / OpenAI chat model id.
        api_key: API key for the model provider (if required).
        api_base: Optional base URL for self-hosted endpoints.

    Returns:
        A configured ``ToolCallingAgent`` ready for interaction.
    """

    tool_objects = [
        list_business_units_tool,
        get_expense_for_unit_tool,
        get_expenses_by_category_year_tool,
        aggregate_amounts_tool,
        compute_percent_change_tool,
        # Distractors
        get_currency_rate_tool,
        convert_to_usd_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,  # capture reasoning & tool calls
    )

###############################################################################
# CLI entry-point – mirrors the interface required by the evaluation harness.
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both the final answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write ONLY the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Override base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
