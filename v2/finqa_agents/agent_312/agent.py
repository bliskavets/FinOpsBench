import argparse
import json
from pathlib import Path
from typing import Optional, List, Any

# ---------------------------------------------------------------------------
# smolagents imports (LLM + tool wrapper)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment will have smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Business-logic functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_balance,
    list_quarterly_balances,
    year_end_balance,
    calculate_percentage_increase,
    format_percentage,
    total_executive_salary,
    average_quarterly_balance,
)

###############################################################################
# Tool wrappers – each MUST have argument descriptions for smolagents parser
###############################################################################


@_tool
def get_quarter_balance_tool(year: int, quarter: int) -> int:
    """Return the accumulated-depreciation balance for a given fiscal period.

    Args:
        year (int): Fiscal year of interest (e.g. ``2009``).
        quarter (int): Fiscal quarter **1-4** where ``4`` represents year-end.

    Returns:
        int: Balance expressed in *thousands* of US dollars.
    """
    return get_quarter_balance(year, quarter)


@_tool
def list_quarterly_balances_tool(year: int) -> List[int]:
    """Return the four quarterly balances for *year* in chronological order.

    Args:
        year (int): Fiscal year (e.g. ``2010``).

    Returns:
        List[int]: A list of four integers – Q1 through Q4 balances (in $000).
    """
    return list_quarterly_balances(year)


@_tool
def year_end_balance_tool(year: int) -> int:
    """Convenience wrapper that provides the **Q4** balance for *year*.

    Args:
        year (int): Fiscal year to query.

    Returns:
        int: Year-end balance (in thousands of dollars).
    """
    return year_end_balance(year)


@_tool
def calculate_percentage_increase_tool(start_value: float, end_value: float, precision: int = 4) -> float:
    """Compute the percentage increase from *start_value* to *end_value*.

    Args:
        start_value (float): Beginning amount.
        end_value (float): Ending amount.
        precision (int, optional): Decimal places to round to. Defaults to ``4``.

    Returns:
        float: Percentage increase rounded to *precision* decimals.
    """
    return calculate_percentage_increase(start_value, end_value, precision)


@_tool
def format_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value (float): Numeric percentage (e.g. ``10.3456``).
        decimals (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted string such as ``"10.35%"``.
    """
    return format_percentage(value, decimals)


# -----------------------  Distraction / decoy tools  -----------------------
@_tool
def total_executive_salary_tool(year: int) -> int:
    """Return total executive salaries for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Aggregate salary in thousands of dollars. (Not needed for task.)
    """
    return total_executive_salary(year)


@_tool
def average_quarterly_balance_tool(year: int) -> float:
    """Return the average quarterly balance for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Average of the four quarterly balances (in thousands).
    """
    return average_quarterly_balance(year)


###############################################################################
# Helper – build the smolagents ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every available tool.

    Args:
        model_name (str): HuggingFace/OpenAI chat-model identifier.
        api_key (str | None): API key for the backing LLM service.
        api_base (str | None): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """
    tools = [
        get_quarter_balance_tool,
        list_quarterly_balances_tool,
        year_end_balance_tool,
        calculate_percentage_increase_tool,
        format_percentage_tool,
        total_executive_salary_tool,  # decoy
        average_quarterly_balance_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Invoke the financial QA agent with tool-calling abilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the final answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace (messages may not be JSON-serialisable directly)
    verbose_payload: dict[str, Any] = {
        "final_answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
