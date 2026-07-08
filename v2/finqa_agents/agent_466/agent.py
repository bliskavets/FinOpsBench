import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies (LLM + tooling)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – supplied in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it with\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_ticker_from_name,
    list_available_line_items,
    get_financial_item_amount,
    calculate_percentage_change,
    get_operating_expenses,  # intentionally not needed for the optimal path
)

###############################################################################
# Wrap toolkit functions into *smolagents* Tool objects                       #
###############################################################################

@_make_tool
def get_company_ticker_from_name_tool(company_name: str) -> str:  # noqa: D401
    """Translate a company’s full legal name into its stock-ticker symbol.

    Args:
        company_name: The company’s full legal name (case-insensitive),
            for example "The Goldman Sachs Group, Inc.".

    Returns:
        The stock-ticker symbol associated with *company_name* (e.g. "GS").
    """
    return get_company_ticker_from_name(company_name)


@_make_tool
def list_available_line_items_tool(ticker: str) -> List[str]:  # noqa: D401
    """List all income-statement line-item labels stored for a company.

    Args:
        ticker: Stock-ticker symbol such as "GS".

    Returns:
        A list of distinct line-item names available for *ticker* across all
        fiscal years (e.g. ["total net revenues", "interest income", ...]).
    """
    return list_available_line_items(ticker)


@_make_tool
def get_financial_item_amount_tool(ticker: str, fiscal_year: int, item_name: str) -> float:  # noqa: D401,E501
    """Retrieve the reported amount (USD millions) for a specific line-item.

    Args:
        ticker: Stock-ticker symbol, e.g. "GS".
        fiscal_year: Four-digit fiscal year, e.g. 2017.
        item_name: Exact line-item label (case-insensitive), e.g. "total net revenues".

    Returns:
        The numeric amount in millions of USD for the requested item/year.
    """
    return get_financial_item_amount(ticker, fiscal_year, item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: Subsequent numeric value to compare against *old_value*.

    Returns:
        Percentage change rounded to one decimal place. For example, 6.3 means
        the new value is 6.3 % higher than the old value.
    """
    return calculate_percentage_change(old_value, new_value)


# A deliberately irrelevant / distraction tool -------------------------------
@_make_tool
def get_operating_expenses_tool(ticker: str, fiscal_year: int) -> float:  # noqa: D401,E501
    """Return operating expenses for the specified company and fiscal year.

    This tool exists primarily as a decoy. It is *not* required for the optimal
    solution path to the target question, but the agent is free to call it.

    Args:
        ticker: Stock-ticker symbol.
        fiscal_year: Fiscal year (e.g. 2017).

    Returns:
        Operating-expenses amount in millions of USD for *ticker*/*fiscal_year*.
    """
    return get_operating_expenses(ticker, fiscal_year)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Instantiate and return the ToolCallingAgent wired to our toolset.

    Args:
        model_name: Hugging Face or OpenAI chat-model ID.
        api_key: API key for the selected LLM provider (if required).
        api_base: Optional custom API base URL.
        max_steps: Maximum number of reasoning/tool-calling steps allowed.

    Returns:
        A configured *ToolCallingAgent* instance ready for inference.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        get_company_ticker_from_name_tool,
        list_available_line_items_tool,
        get_financial_item_amount_tool,
        calculate_percentage_change_tool,
        get_operating_expenses_tool,  # intentionally noisy
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # keep verbose so we can inspect reasoning
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent & run ---------------------------------------------------
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)  # StructuredResult
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
