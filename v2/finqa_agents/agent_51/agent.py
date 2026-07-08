import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Optional runtime dependency – if *smolagents* is not installed we still
# want this script to import successfully so that unit-tests / CI jobs that
# run in “offline” mode can execute the deterministic path without errors.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tools  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – CI/offline mode
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    class _DummyTools:  # type: ignore
        """Fallback namespace that mimics *smolagents.tools* so that the
        @tools.tool decorator becomes a no-op when the package is absent."""

        @staticmethod
        def tool(fn):  # noqa: D401 – simple passthrough
            return fn

    tools = _DummyTools()  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_available_years_for_category,
    get_yearly_expense,
    compute_percentage_change,
    format_as_percentage,
    get_quarterly_expense,
    get_total_lease_payment,
)

# Wrapper to convert a plain python function into a smolagents.Tool object.
_make_tool = tools.tool  # type: ignore  – resolved to real decorator or no-op

# ---------------------------------------------------------------------------
# smolagents-compatible TOOL WRAPPERS
# ---------------------------------------------------------------------------


@_make_tool
def list_expense_categories_tool(only_operating: bool = False) -> List[str]:
    """Return the list of expense categories available in the database.

    Args:
        only_operating: When *True*, only categories flagged as operating
            expenses are returned.  When *False* (default) all categories are
            included.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_expense_categories(only_operating=only_operating)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate *category_name* into its internal numeric identifier.

    Args:
        category_name: Human-readable name of the expense category
            (case-insensitive), e.g. "rent".

    Returns:
        An integer ID that can be used with other tools such as
        ``get_yearly_expense``.
    """

    return get_category_id(category_name)


@_make_tool
def get_available_years_for_category_tool(category_id: int) -> List[int]:
    """List fiscal years for which yearly data exists for *category_id*.

    Args:
        category_id: Primary-key value obtained from ``get_category_id``.

    Returns:
        A list of four-digit fiscal years sorted in ascending order.
    """

    return get_available_years_for_category(category_id)


@_make_tool
def get_yearly_expense_tool(category_id: int, year: int) -> float:
    """Return the yearly expense for (*category_id*, *year*).

    Args:
        category_id: Numeric identifier of the expense category.
        year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Expense amount expressed in **millions** of USD.
    """

    return get_yearly_expense(category_id, year)


@_make_tool
def compute_percentage_change_tool(old_amount: float, new_amount: float) -> float:
    """Compute the percentage change from *old_amount* to *new_amount*.

    Args:
        old_amount: The baseline amount.
        new_amount: The amount after change.

    Returns:
        The percentage change calculated as ``(new − old)/old × 100``.
    """

    return compute_percentage_change(old_amount, new_amount)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value: Raw float representing a percentage (e.g. 25.3521).
        decimals: Number of decimal places to include (default 1).

    Returns:
        A string such as "25.4%".
    """

    return format_as_percentage(value, decimals=decimals)


# -----------------------  Supplemental / decoy tools  -----------------------


@_make_tool
def get_quarterly_expense_tool(category_name: str, year: int, quarter: int) -> float:
    """Return the quarterly expense for the specified parameters.

    This tool is *not* required for the optimal plan but adds noise to the
    environment.

    Args:
        category_name: Human-readable category name (e.g. "rent").
        year: Four-digit fiscal year.
        quarter: Quarter number (1-4).

    Returns:
        Expense expressed in millions of USD for the given quarter.
    """

    return get_quarterly_expense(category_name, year, quarter)


@_make_tool
def get_total_lease_payment_tool(year: int) -> int:
    """Return the scheduled lease payment (in thousands USD) for *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Integer amount in thousands of USD.
    """

    return get_total_lease_payment(year)


# ---------------------------------------------------------------------------
# OFFLINE deterministic fallback – mirrors *correct_plan_augmented.py*
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    """Compute the correct answer without using an LLM (offline fallback)."""

    rent_name = next(c for c in list_expense_categories(True) if c.lower() == "rent")
    rent_id = get_category_id(rent_name)

    expense_2010 = get_yearly_expense(rent_id, 2010)
    expense_2011 = get_yearly_expense(rent_id, 2011)

    pct = compute_percentage_change(expense_2010, expense_2011)
    return format_as_percentage(pct, decimals=1)


# ---------------------------------------------------------------------------
# Helper to build a *smolagents* ToolCallingAgent (online mode)
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None or OpenAIModel is None:  # pragma: no cover
        raise RuntimeError(
            "smolagents package is unavailable – cannot run in online mode."
        )

    tool_objects = [
        list_expense_categories_tool,
        get_category_id_tool,
        get_available_years_for_category_tool,
        get_yearly_expense_tool,
        compute_percentage_change_tool,
        format_as_percentage_tool,
        # decoys
        get_quarterly_expense_tool,
        get_total_lease_payment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the tool-calling financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full interaction history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # --------------------------  OFFLINE MODE  --------------------------
    if args.model_name.lower() == "offline":
        answer = _deterministic_answer()
        verbose_payload = {"mode": "offline", "answer": answer}

    # --------------------------  ONLINE MODE  ---------------------------
    else:
        if ToolCallingAgent is None:  # pragma: no cover
            raise RuntimeError(
                "smolagents is required for online mode but not installed. "
                "Install it or run with --model_name offline."
            )

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)

        agent_result = agent.run(system_prompt)
        answer = agent_result.output.strip()
        verbose_payload = {
            "mode": "online",
            "answer": answer,
            "messages": [
                msg.to_dict() if hasattr(msg, "to_dict") else str(msg) for msg in agent_result.messages
            ],
        }

    # -------------------------------------------------------------------
    # Persist outputs
    # -------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    # Allows execution via `python agent.py ...` or `python -m agent ...`
    if sys.argv[0].endswith("agent.py") or sys.argv[0].endswith("agent/__main__.py"):
        main()