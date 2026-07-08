import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent   # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id_by_name,
    get_cash_flow_statement_id,
    get_cash_flow_item_amount_millions,
    calculate_percentage_change,
    format_percentage_rounded,
    get_total_net_change_in_cash,
    get_random_company_operating_cash_flow,
)

# ---------------------------------------------------------------------------
# smolagents.Tool wrappers – every argument MUST be documented in the docstring
# ---------------------------------------------------------------------------

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return all company names stored in the finance database.

    Returns:
        List[str]: Alphabetically sorted list of company names.
    """
    return list_company_names()


@_make_tool
def get_company_id_by_name_tool(name: str) -> int:
    """Translate a company name to its internal numeric identifier.

    Args:
        name (str): The exact company name, case-sensitive (e.g., "Intel").

    Returns:
        int: Internal primary-key id for the company.
    """
    return get_company_id_by_name(name)


@_make_tool
def get_cash_flow_statement_id_tool(company_id: int, year: int) -> int:
    """Return the cash-flow statement id for a given company and fiscal year.

    Args:
        company_id (int): Internal numeric identifier of the company.
        year (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int: Primary-key id of the cash-flow statement row.
    """
    return get_cash_flow_statement_id(company_id, year)


@_make_tool
def get_cash_flow_item_amount_millions_tool(statement_id: int, category: str) -> int:
    """Return the amount for a specific cash-flow category within a statement.

    Args:
        statement_id (int): Cash-flow statement id obtained from
            ``get_cash_flow_statement_id_tool``.
        category (str): Line-item category (e.g., "operating_activities").

    Returns:
        int: Amount expressed in millions of USD.
    """
    return get_cash_flow_item_amount_millions(statement_id, category)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value (float): The more recent figure.
        old_value (float): The prior-period figure (must be non-zero).

    Returns:
        float: Percentage change (positive ⇒ increase, negative ⇒ decrease).
    """
    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_rounded_tool(value: float) -> str:
    """Round a numeric percentage to the nearest integer and append "%".

    Args:
        value (float): Raw percentage value (e.g., 9.6).

    Returns:
        str: Rounded percentage string (e.g., "10%").
    """
    return format_percentage_rounded(value)

# ---- Distractor / supplementary tools ------------------------------------

@_make_tool
def get_total_net_change_in_cash_tool(company_name: str, year: int) -> int:
    """Return the *net change in cash* figure for a company/year (mostly noise).

    Args:
        company_name (str): Human-readable company name.
        year (int): Fiscal year.

    Returns:
        int: Net change in cash (millions of USD).
    """
    return get_total_net_change_in_cash(company_name, year)


@_make_tool
def get_random_company_operating_cash_flow_tool(year: int) -> int:
    """Return operating cash flow for a random company (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        int: Operating-activities cash flow in millions.
    """
    return get_random_company_operating_cash_flow(year)

# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all exposed tools.

    Args:
        model_name (str): Chat-model identifier (e.g., ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): OpenAI (or compatible) API key.
        api_base (Optional[str]): Alternative base URL for API endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """
    tools = [
        list_company_names_tool,
        get_company_id_by_name_tool,
        get_cash_flow_statement_id_tool,
        get_cash_flow_item_amount_millions_tool,
        calculate_percentage_change_tool,
        format_percentage_rounded_tool,
        # Distractors
        get_total_net_change_in_cash_tool,
        get_random_company_operating_cash_flow_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent, capture its answer, and persist results."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional base URL for OpenAI-compatible APIs")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            msg.as_dict() if hasattr(msg, "as_dict") else str(msg)
            for msg in getattr(agent_result, "messages", [])
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
