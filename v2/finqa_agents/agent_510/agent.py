import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import domain-specific library helpers (augmented tool-set built on DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    get_cash_flow_component_millions,
    compute_free_cash_flow_millions,
    convert_millions_to_billions,
    get_planned_capital_investment_billions,
    calculate_percentage,
    get_average_operating_cash_flow,  # ← intentionally a distractor
)

###############################################################################
#  Wrap each low-level Python function with @tool so the LLM can call it.    #
#  All docstrings MUST include an Args/Returns section – this is mandatory   #
#  for smolagents so it can derive a JSON schema for the tool.              #
###############################################################################

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of every company in the synthetic finance database.

    Args:
        None
    Returns:
        List[str]: A list with company names sorted alphabetically.
    """
    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company *name* into its internal numeric identifier.

    Args:
        company_name (str): The exact company name to look-up.
    Returns:
        Optional[int]: The internal company id, or ``None`` if not found.
    """
    return get_company_id(company_name)


@_make_tool
def get_cash_flow_component_millions_tool(company_id: int, year: int, component: str) -> Optional[float]:
    """Fetch the magnitude (USD millions) of a cash-flow *component*.

    Args:
        company_id (int): Internal id of the company.
        year (int): Fiscal year (e.g., 2012).
        component (str): One of ``"operating_activities"``,
            ``"investing_activities"`` or ``"dividends_paid"``.
    Returns:
        Optional[float]: Component value in millions, or ``None`` if absent.
    """
    return get_cash_flow_component_millions(company_id, year, component)


@_make_tool
def compute_free_cash_flow_millions_tool(operating_mil: float, investing_mil: float, dividends_mil: float) -> float:
    """Calculate *free cash flow* (millions) from its three components.

    Args:
        operating_mil (float): Cash provided by operating activities (millions).
        investing_mil (float): Cash *used* in investing activities (millions).
        dividends_mil (float): Dividends paid (millions).
    Returns:
        float: Free cash flow expressed in millions of USD.
    """
    return compute_free_cash_flow_millions(operating_mil, investing_mil, dividends_mil)


@_make_tool
def convert_millions_to_billions_tool(amount_millions: float) -> float:
    """Convert a dollar amount from millions to billions.

    Args:
        amount_millions (float): Dollar amount in millions.
    Returns:
        float: Equivalent amount in billions.
    """
    return convert_millions_to_billions(amount_millions)


@_make_tool
def get_planned_capital_investment_billions_tool(company_id: int, year: int) -> Optional[float]:
    """Retrieve *planned* capital investment (billions) for a given year.

    Args:
        company_id (int): Internal id of the company.
        year (int): Fiscal year (e.g., 2013).
    Returns:
        Optional[float]: Planned investment in billions, or ``None`` if absent.
    """
    return get_planned_capital_investment_billions(company_id, year)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute what percentage the *numerator* represents of the *denominator*.

    Args:
        numerator (float): The value that will be compared.
        denominator (float): The reference value (must be non-zero).
    Returns:
        float: (numerator / denominator) × 100.
    """
    return calculate_percentage(numerator, denominator)


# – Distractor –
@_make_tool
def get_average_operating_cash_flow_tool(company_id: int, start_year: int, end_year: int) -> Optional[float]:
    """Return average operating cash flow over a range (millions USD).

    Args:
        company_id (int): Internal id of the company.
        start_year (int): First year in the interval.
        end_year (int): Last year in the interval.
    Returns:
        Optional[float]: Average operating cash-flow in millions, or ``None``.
    """
    return get_average_operating_cash_flow(company_id, start_year, end_year)

# Registry of all exposed tool objects
ALL_TOOL_OBJECTS = [
    list_company_names_tool,
    get_company_id_tool,
    get_cash_flow_component_millions_tool,
    compute_free_cash_flow_millions_tool,
    convert_millions_to_billions_tool,
    get_planned_capital_investment_billions_tool,
    calculate_percentage_tool,
    # distractor
    get_average_operating_cash_flow_tool,
]

# ---------------------------------------------------------------------------
# Helper – build a smolagents ToolCallingAgent wired to our tool list.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent.

    Args:
        model_name (str): The chat-completion model (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Provider base URL (if different from default).
    Returns:
        ToolCallingAgent: Configured agent instance ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOL_OBJECTS,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – executes the end-to-end pipeline.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Model provider base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
