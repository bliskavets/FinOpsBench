import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#  3rd-party dependency ------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator that turns a fn into a Tool
except ImportError as exc:  # pragma: no cover – will be present in eval env
    sys.stderr.write(
        "\n❌  The 'smolagents' package is required but not installed.\n"
        "    Install it via `pip install smolagents` and re-run.\n\n"
    )
    raise exc

# ---------------------------------------------------------------------------
#  Domain-specific helpers ---------------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_items,
    search_items_by_keyword,
    list_years_for_item,
    list_segments_for_item_year,
    get_balance_sheet_amount,
    get_consolidated_working_capital,
    get_income_statement_amount,
    get_cash_flow_amount,
    calculate_raw_change,
    format_percentage_change,
)

# ---------------------------------------------------------------------------
#  Tool wrappers with *explicit* Google-style docstrings ---------------------
# ---------------------------------------------------------------------------
# The smolagents JSON-schema generator extracts argument / return metadata
# from the docstrings.  Therefore **every** parameter must be documented.


@tool
def list_all_items_tool() -> List[str]:
    """Return a lexicographically sorted list of every balance-sheet line item.

    Returns:
        List[str]: Alphabetically ordered list of item names present in the
            warehouse (e.g., ``["accounts payable", "working capital", ...]``).
    """

    return list_all_items()


@tool
def search_items_by_keyword_tool(keyword: str) -> List[str]:
    """Perform a *case-insensitive* substring search across item names.

    Args:
        keyword (str): Substring to look for (for example, ``"capital"``).

    Returns:
        List[str]: Every item name that contains ``keyword`` (order preserved
            from the underlying query).
    """

    return search_items_by_keyword(keyword)


@tool
def list_years_for_item_tool(item_name: str, segment: str = "consolidated") -> List[int]:
    """List fiscal years that report a given line-item.

    Args:
        item_name (str): Exact name of the balance-sheet item (e.g.,
            ``"working capital"``).
        segment (str, optional): Corporate segment to target.  Defaults to
            ``"consolidated"``.

    Returns:
        List[int]: Sorted years for which the item has a value in *segment*.
    """

    return list_years_for_item(item_name, segment)


@tool
def list_segments_for_item_year_tool(item_name: str, year: int) -> List[str]:
    """Return every reporting segment that contains *item_name* in *year*.

    Args:
        item_name (str): Line-item of interest.
        year (int): Fiscal year (e.g., ``2012``).

    Returns:
        List[str]: Segments such as ``["consolidated", "north america"]``.
    """

    return list_segments_for_item_year(item_name, year)


@tool
def get_balance_sheet_amount_tool(
    year: int,
    item_name: str,
    segment: str = "consolidated",
) -> Optional[float]:
    """Retrieve the numeric amount (in millions) for a balance-sheet item.

    Args:
        year (int): Fiscal year (for example, ``2011``).
        item_name (str): Exact item label (for example, ``"working capital"``).
        segment (str, optional): Reporting segment.  Defaults to
            ``"consolidated"``.

    Returns:
        Optional[float]: Amount in millions, or ``None`` if unavailable.
    """

    return get_balance_sheet_amount(year, item_name, segment)


@tool
def get_consolidated_working_capital_tool(year: int) -> Optional[float]:
    """Shortcut to fetch *working capital* from the consolidated segment.

    Args:
        year (int): Target fiscal year.

    Returns:
        Optional[float]: Working-capital amount in millions, or ``None`` if the
            data point is missing.
    """

    return get_consolidated_working_capital(year)


@tool
def get_income_statement_amount_tool(year: int, item_name: str) -> Optional[float]:
    """Retrieve an income-statement figure (primarily a distractor).

    Args:
        year (int): Fiscal year.
        item_name (str): Name of the income-statement metric.

    Returns:
        Optional[float]: Amount in millions, or ``None`` if not found.
    """

    return get_income_statement_amount(year, item_name)


@tool
def get_cash_flow_amount_tool(year: int, item_name: str) -> Optional[float]:
    """Retrieve a cash-flow statement figure (mostly noise).

    Args:
        year (int): Fiscal year.
        item_name (str): Cash-flow line item.

    Returns:
        Optional[float]: Amount in millions, or ``None`` if absent.
    """

    return get_cash_flow_amount(year, item_name)


@tool
def calculate_raw_change_tool(new_value: float, old_value: float) -> float:
    """Compute the arithmetic difference ``new_value − old_value``.

    Args:
        new_value (float): More recent figure.
        old_value (float): Baseline figure for comparison.

    Returns:
        float: Raw change (in the same units as the inputs).
    """

    return calculate_raw_change(new_value, old_value)


@tool
def format_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Return the percent change from *old_value* to *new_value*.

    Args:
        new_value (float): More recent value.
        old_value (float): Baseline value.

    Returns:
        str: Percentage change formatted with one decimal place and a percent
            sign (e.g., ``"14.0%"``).
    """

    return format_percentage_change(new_value, old_value)


# Aggregate the Tool objects so the agent knows what it can invoke.
TOOLS = [
    list_all_items_tool,
    search_items_by_keyword_tool,
    list_years_for_item_tool,
    list_segments_for_item_year_tool,
    get_balance_sheet_amount_tool,
    get_consolidated_working_capital_tool,
    get_income_statement_amount_tool,  # noise
    get_cash_flow_amount_tool,         # noise
    calculate_raw_change_tool,
    format_percentage_change_tool,
]

# ---------------------------------------------------------------------------
#  Agent factory ------------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the financial toolbox.

    Args:
        model_name (str, optional): OpenAI chat model ID. Defaults to the
            0613-compat "gpt-3.5-turbo" snapshot.
        api_key (Optional[str], optional): OpenAI API key.  If ``None``, the
            library will fall back to the ``OPENAI_API_KEY`` environment var.
        api_base (Optional[str], optional): Alternate OpenAI base URL.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance capped at 12 tool calls.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#  CLI entry-point ----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative script
    """Execute the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's concise answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File to write agent's reasoning & tool-call trace (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")

    verbose_blob = {
        "answer": answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()