import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – available in evaluation image
    raise ImportError(
        "The `smolagents` package is required to run the agent.\n"
        "Install it with `pip install smolagents`.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_financial_item_amount,
    convert_million_to_billion,
    list_turnover_assumptions,
    get_turnover_by_description,
    compute_quarterly_cash_flow,
    get_total_segment_receivables,
)

###############################################################################
#                       Wrap helpers so the agent can call them               #
###############################################################################

@make_tool
def get_financial_item_amount_tool(year: int, item: str, units: str = "billion") -> float:
    """Return the numeric value of a financial *item* for a given *year*.

    Args:
        year: Fiscal year (e.g., 2011).
        item: Line-item name such as "receivables_collected".
        units: Output units – either "million" or "billion".  Defaults to
            billions.

    Returns:
        The requested amount in the specified units.
    """
    return get_financial_item_amount(year, item, units=units)


@make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert an amount from *millions* of USD to *billions* of USD.

    Args:
        amount_million: Value expressed in millions of dollars.

    Returns:
        The same value expressed in billions of dollars and rounded to one
        decimal place.
    """
    return convert_million_to_billion(amount_million)


@make_tool
def list_turnover_assumptions_tool() -> List[Dict]:
    """List all predefined turnover assumptions.

    Returns:
        A list of dictionaries, each containing ``id``, ``description`` and
        ``turns_per_year`` keys.
    """
    return list_turnover_assumptions()


@make_tool
def get_turnover_by_description_tool(keyword: str) -> float:
    """Fetch a turnover value whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for within the turnover
            description (e.g., "railroad receivable").

    Returns:
        The turnover rate (turns per year) corresponding to the first matching
        record.
    """
    return get_turnover_by_description(keyword)


@make_tool
def compute_quarterly_cash_flow_tool(annual_receivables_billion: float, turnover: float) -> float:
    """Compute expected cash inflow during a single quarter.

    Args:
        annual_receivables_billion: Annual receivables amount in billions USD.
        turnover: Number of receivable turns per year.

    Returns:
        Cash inflow for one quarter in billions USD (rounded to one decimal).
    """
    return compute_quarterly_cash_flow(annual_receivables_billion, turnover)


@make_tool
def get_total_segment_receivables_tool(year: int, units: str = "million") -> float:
    """Return the sum of segment-level receivables for a given year.

    Args:
        year: Fiscal year (e.g., 2011).
        units: "million" or "billion" – desired output units (default
            "million").

    Returns:
        The consolidated segment receivables amount in the requested units.
    """
    return get_total_segment_receivables(year, units=units)

###############################################################################
#                           Build the Tool-calling agent                      #
###############################################################################

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our financial tools."""

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        get_financial_item_amount_tool,
        convert_million_to_billion_tool,
        list_turnover_assumptions_tool,
        get_turnover_by_description_tool,
        compute_quarterly_cash_flow_tool,
        get_total_segment_receivables_tool,  # included as a potential distractor
    ]

    return ToolCallingAgent(
        model=llm,
        tools=tools,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,  # capture detailed reasoning for debugging
    )

###############################################################################
#                              CLI entry-point                                #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Execute the agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()