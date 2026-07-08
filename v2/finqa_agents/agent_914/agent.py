import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_income_statement_value,
    get_balance_sheet_value,
    list_income_statement_items,
    get_financial_ratio_value,
    compute_percentage,
)

###############################################################################
# Tool wrappers – every docstring MUST describe *all* parameters so that
# `smolagents` can derive a correct JSON schema.
###############################################################################

@make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal database key (primary-key ID) for a fiscal year.

    Args:
        year: The calendar year for which to look up the surrogate key
              (for example, ``2010``).

    Returns:
        The integer primary-key ID that represents *year* inside the
        ``fiscal_year`` table.
    """
    return get_fiscal_year_id(year)


@make_tool
def get_income_statement_value_tool(fiscal_year_id: int, line_item: str) -> float:  # noqa: D401
    """Retrieve a value from the *income_statement* table.

    Args:
        fiscal_year_id: Surrogate key obtained from ``get_fiscal_year_id_tool``.
        line_item: The exact name of the income-statement line item
                   (case-insensitive), e.g. ``"Net Earnings (Loss)"``.

    Returns:
        The amount for *line_item* expressed in **millions** of USD.
    """
    return get_income_statement_value(fiscal_year_id, line_item)


@make_tool
def get_balance_sheet_value_tool(fiscal_year_id: int, line_item: str) -> float:  # noqa: D401
    """Retrieve a value from the *balance_sheet* table.

    Args:
        fiscal_year_id: Surrogate key for the fiscal year.
        line_item: The exact balance-sheet line item name, e.g. ``"Total Assets"``.

    Returns:
        The amount for *line_item* expressed in **millions** of USD.
    """
    return get_balance_sheet_value(fiscal_year_id, line_item)


@make_tool
def list_income_statement_items_tool(year: int) -> List[str]:  # type: ignore[override]
    """List all available income-statement line items for the specified year.

    Args:
        year: Calendar year whose income-statement line items should be listed.

    Returns:
        A list of line-item names present in the *income_statement* table for
        the given *year*.
    """
    return list_income_statement_items(year)


@make_tool
def get_financial_ratio_value_tool(fiscal_year_id: int, ratio_name: str) -> float:  # noqa: D401
    """Return a pre-computed financial ratio (mostly a distraction tool).

    Args:
        fiscal_year_id: Surrogate key for the fiscal year.
        ratio_name: Name of the ratio (e.g. ``"Gross Margin"``).

    Returns:
        The ratio expressed as a percentage.
    """
    return get_financial_ratio_value(fiscal_year_id, ratio_name)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:  # noqa: D401,E501
    """Compute `(numerator / denominator) × 100` and round the result.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction; must be non-zero.
        decimals: Number of decimal places to round to (default: ``1``).

    Returns:
        The computed percentage rounded to *decimals* places.
    """
    return compute_percentage(numerator, denominator, decimals)


###############################################################################
# Factory – build ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent bound to our tools."""

    tool_objs = [
        get_fiscal_year_id_tool,
        get_income_statement_value_tool,
        get_balance_sheet_value_tool,
        list_income_statement_items_tool,
        get_financial_ratio_value_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent with a given system prompt and persist the results."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Prepare a JSON-serialisable representation of the message log
    messages_serialised: List[Dict[str, Any]] = []
    for m in agent_result.messages:
        try:
            messages_serialised.append(m.dict())  # pydantic BaseModel → dict
        except AttributeError:
            messages_serialised.append({"content": str(m)})

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
