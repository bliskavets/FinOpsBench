import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_income_statement_amount,
    get_eps_value,
    calculate_weighted_avg_shares,
    get_random_financial_fact,
    get_company_metadata,
)

################################################################################
# Tool wrappers
################################################################################

@_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which any income-statement data exists.

    Returns:
        List[int]: Distinct fiscal years present in the synthetic DB.
    """
    return list_available_years()


@_tool
def get_income_statement_amount_tool(
    year: int,
    line_item: str,
    presentation: str = "reported",
) -> float:
    """Fetch an income-statement amount (in millions of USD).

    Args:
        year (int): Fiscal year (e.g., 2005).
        line_item (str): Line item, e.g. "Net Income".
        presentation (str, optional): "reported" (default) or "pro_forma".

    Returns:
        float: Amount in millions of USD.
    """
    return get_income_statement_amount(year, line_item, presentation)


@_tool
def get_eps_value_tool(
    year: int,
    eps_type: str = "basic",
    presentation: str = "reported",
) -> float:
    """Retrieve an EPS figure.

    Args:
        year (int): Fiscal year.
        eps_type (str, optional): "basic" (default) or "diluted".
        presentation (str, optional): "reported" (default) or "pro_forma".

    Returns:
        float: EPS in USD/share.
    """
    return get_eps_value(year, eps_type, presentation)


@_tool
def calculate_weighted_avg_shares_tool(
    net_income_mil: float,
    basic_eps: float,
) -> float:
    """Calculate weighted-average shares outstanding (in millions).

    Args:
        net_income_mil (float): Net income in millions.
        basic_eps (float): Basic EPS.

    Returns:
        float: Shares outstanding rounded to one decimal place.
    """
    return calculate_weighted_avg_shares(net_income_mil, basic_eps)


# ----------------------- Distraction / auxiliary tools ----------------------

@_tool
def get_random_financial_fact_tool(year: int) -> str:
    """Return a random (likely irrelevant) financial fact.

    Args:
        year (int): Fiscal year.

    Returns:
        str: Random fact string.
    """
    return get_random_financial_fact(year)


@_tool
def get_company_metadata_tool(key: str) -> Optional[str]:
    """Fetch miscellaneous company metadata (irrelevant to main task).

    Args:
        key (str): Metadata key (e.g., "industry").

    Returns:
        Optional[str]: Value or None if not present.
    """
    return get_company_metadata(key)


################################################################################
# Agent builder
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the ToolCallingAgent with our toolset."""

    tools = [
        list_available_years_tool,
        get_income_statement_amount_tool,
        get_eps_value_tool,
        calculate_weighted_avg_shares_tool,
        get_random_financial_fact_tool,
        get_company_metadata_tool,
    ]

    chat_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=chat_model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


################################################################################
# Helper for safe JSON serialisation of LLM messages
################################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert ChatMessage / pydantic objects into JSON-serialisable form."""

    serialised = []
    for m in messages:
        # pydantic v2 objects expose `model_dump`; older versions use `dict`.
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump(exclude_none=True))
        elif hasattr(m, "dict"):
            serialised.append(m.dict())  # type: ignore[attr-defined]
        else:
            # Fallback to string representation so that `json.dumps` succeeds.
            serialised.append(str(m))
    return serialised


################################################################################
# CLI entry-point
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the EPS-shares reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to store the agent's answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace (LLM messages & final output)
    trace = {
        "final_output": result.output,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
