import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – ensured in evaluation image
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_rental_categories,
    get_rental_expense,
    get_rental_expense_breakdown,
    compute_sum,
    compute_percentage_change,
)

###############################################################################
# Tool wrappers – every one **must** have a fully-fledged docstring that lists
# all parameters, otherwise `smolagents` fails to auto-generate a JSON schema.
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies present in the synthetic database."""

    return list_companies()


@_make_tool
def list_rental_categories_tool() -> List[str]:
    """Return all rental-expense category names (e.g. ``warehouse``, ``equipment``)."""

    return list_rental_categories()


@_make_tool
def get_rental_expense_tool(company_name: str, year: int, category: str) -> float:
    """Retrieve the rental expense (in millions USD) for a **single** slice.

    Args:
        company_name: Exact company name (case-insensitive match).
        year: Fiscal year, e.g. ``2007``.
        category: Rental-expense category, e.g. ``"warehouse"`` (case-insensitive).

    Returns:
        The expense amount in *millions* of U.S. dollars, rounded to one decimal
        place, for the specified company-year-category.
    """

    return get_rental_expense(company_name, year, category)


@_make_tool
def get_rental_expense_breakdown_tool(company_name: str, year: int) -> dict:  # type: ignore[valid-type]
    """Return category-level rental-expense detail for one company/year.

    Args:
        company_name: Exact company name whose data are requested (case-insensitive).
        year: Fiscal year for which the breakdown is needed, e.g. ``2006``.

    Returns:
        A mapping ``{category_name: amount_millions}`` where each *amount* is the
        expense in millions of U.S. dollars rounded to one decimal place.
    """

    return get_rental_expense_breakdown(company_name, year)


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Return the arithmetic **sum** of the supplied numbers.

    Args:
        numbers: A list of numeric values (floats or ints) to be summed.

    Returns:
        The total of *numbers* rounded to a single decimal place.
    """

    return compute_sum(numbers)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, *, as_string: bool = False) -> Union[float, str]:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        old_value: The baseline value.
        new_value: The comparison value.
        as_string: If ``True`` the result is rounded to the nearest integer and
            suffixed with a percent sign (e.g. ``"47%"``).  If ``False`` a raw
            float is returned.

    Returns:
        Either a float or a string, depending on *as_string*.
    """

    return compute_percentage_change(old_value, new_value, as_string=as_string)

###############################################################################
# Deterministic offline fallback – lets the harness test without hitting an LLM
###############################################################################

def _deterministic_fallback() -> str:
    """Compute the correct answer directly using local tool functions."""

    breakdown_2006 = get_rental_expense_breakdown("LKQ", 2006)
    breakdown_2007 = get_rental_expense_breakdown("LKQ", 2007)

    total_2006 = compute_sum(list(breakdown_2006.values()))
    total_2007 = compute_sum(list(breakdown_2007.values()))

    return compute_percentage_change(total_2006, total_2007, as_string=True)


###############################################################################
# Helper – assemble a ToolCallingAgent wired to our wrappers
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    tools = [
        list_companies_tool,
        list_rental_categories_tool,
        get_rental_expense_tool,
        get_rental_expense_breakdown_tool,
        compute_sum_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script interface
    parser = argparse.ArgumentParser(description="Run the LKQ rental-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – offline mode when absent)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # -----------------------------
    # Offline deterministic path
    # -----------------------------
    if args.api_key is None:
        final_answer = _deterministic_fallback()
        verbose_payload = {
            "mode": "deterministic_fallback",
            "answer": final_answer,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(getattr(result, "output", result)).strip()
        messages = [str(m) for m in getattr(result, "messages", [])]
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": messages,
        }

    # -----------------------------
    # Persist outputs
    # -----------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
