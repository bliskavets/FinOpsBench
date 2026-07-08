import argparse
import json
import sys
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents (tool-calling LLM wrapper)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _mk_tool
except ImportError as exc:  # pragma: no cover – expected in eval container
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic  –  import tool functions implemented in step-6
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    is_rental_category,
    get_expense_amount,
    get_total_rental_expense,
    rental_expense_change,
    percentage_change,
    get_revenue,
    get_capex,
)

###############################################################################
# Tool wrappers – we decorate each function with @tool so smolagents can turn
# them into OpenAI function-calling specs.  **Important:** the docstring for
# *every* exposed argument must contain a description, otherwise smolagents
# raises a DocstringParsingException.  That is what broke the previous build.
###############################################################################


@_mk_tool
def list_expense_categories_tool(rental_only: Optional[bool] = None) -> List[str]:
    """Return the names of expense categories.

    Args:
        rental_only: Controls which categories are returned.
            • True   – only categories flagged as rental-related.
            • False  – only non-rental categories.
            • None   – all categories (default).

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_expense_categories(rental_only)


@_mk_tool
def is_rental_category_tool(category_name: str) -> Optional[bool]:
    """Check whether *category_name* is rental-related.

    Args:
        category_name: The name of the expense category to inspect.

    Returns:
        • True  – category exists and is rental-related.
        • False – category exists and is *not* rental-related.
        • None  – the supplied category name does not exist in the DB.
    """
    return is_rental_category(category_name)


@_mk_tool
def get_expense_amount_tool(year: int, category_name: str) -> Optional[float]:
    """Look up the amount booked for *category_name* in *year*.

    Args:
        year:  Fiscal year (e.g., 2017).
        category_name: Exact category name as stored in the database.

    Returns:
        Amount in millions of USD, or ``None`` if no record is found.
    """
    return get_expense_amount(year, category_name)


@_mk_tool
def get_total_rental_expense_tool(year: int) -> Optional[float]:
    """Retrieve the total rental expense for *year*.

    Args:
        year: Fiscal year of interest (e.g., 2016).

    Returns:
        Total rental expense for the given year (millions USD) or ``None`` if
        the year is not present in the database.
    """
    return get_total_rental_expense(year)


@_mk_tool
def rental_expense_change_tool(year_start: int, year_end: int) -> Optional[float]:
    """Compute the percentage change in rental expenses between two years.

    Args:
        year_start: Base year (denominator in %-change formula).
        year_end:   Comparison year (numerator in %-change formula).

    Returns:
        Percentage change from *year_start* to *year_end*, or ``None`` if data
        for either year is unavailable.
    """
    return rental_expense_change(year_start, year_end)


@_mk_tool
def percentage_change_tool(from_value: float, to_value: float) -> float:
    """Generic percentage-change helper.

    Args:
        from_value: Starting value (denominator).
        to_value:   Ending value (numerator).

    Returns:
        Percentage change computed as ``(to_value − from_value) / from_value × 100``.
    """
    return percentage_change(from_value, to_value)


# ---------------------  distraction / decoy tools  ---------------------------

@_mk_tool
def get_revenue_tool(year: int) -> Optional[float]:
    """Return the company revenue (billions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Revenue in billions of USD, or ``None`` if year not found.
    """
    return get_revenue(year)


@_mk_tool
def get_capex_tool(year: int) -> Optional[float]:
    """Return capital expenditures (millions USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Cap-ex in millions of USD, or ``None`` if year not found.
    """
    return get_capex(year)

###############################################################################
# Helper – build the ToolCallingAgent wired to our wrapped tools
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str],
                api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name:  Chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key:     API key for the model provider.
        api_base:    Optional custom base URL (Azure, etc.).

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_expense_categories_tool,
        is_rental_category_tool,
        get_expense_amount_tool,
        get_total_rental_expense_tool,
        rental_expense_change_tool,
        percentage_change_tool,
        get_revenue_tool,          # decoy
        get_capex_tool,            # decoy
    ]

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple imperative entry-point
    """Execute the LLM agent and save its answer & trace to disk."""

    parser = argparse.ArgumentParser(description="Run the rental-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing detailed agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI or Azure)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (e.g., Azure endpoint)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Build the agent and run it
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs (answer + verbose trace)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 1:  # invoked without args – show help instead of crashing
        print("Usage: python agent.py --system_prompt_file PROMPT.txt --output ANSWER.txt --output_verbose TRACE.json")
        sys.exit(1)

    main()