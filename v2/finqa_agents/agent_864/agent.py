import argparse
import json
from pathlib import Path
from typing import List, Tuple, Union, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import *our* augmented toolset ---------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_line_item_id,
    fetch_amount,
    list_available_years,
    calculate_difference,
    calculate_percentage_change,
    get_top_n_line_items,
)

###############################################################################
# Wrap each function with the smolagents @tool decorator so the LLM can call
# them.  IMPORTANT: smolagents parses a Google-style "Args:" / "Returns:" block
# to build the JSON schema.  We therefore include explicit parameter docs for
# every wrapper.
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier for *company_name*.

    Args:
        company_name: Exact company name as stored in the database
          (e.g. "Adobe Systems Incorporated").

    Returns:
        The integer primary-key representing the company inside the synthetic
        database.
    """
    return get_company_id(company_name)


@_make_tool
def get_line_item_id_tool(line_item_name: str) -> int:
    """Return the internal identifier for *line_item_name*.

    Args:
        line_item_name: Exact label of the financial-statement line item
          (e.g. "Other Assets").

    Returns:
        The integer primary-key of the requested line item.
    """
    return get_line_item_id(line_item_name)


@_make_tool
def fetch_amount_tool(company_id: int, line_item_id: int, fiscal_year: int) -> float:
    """Return the stored amount (in thousands of USD).

    Args:
        company_id: Numeric identifier of the company (see *get_company_id_tool*).
        line_item_id: Numeric identifier of the line item (see *get_line_item_id_tool*).
        fiscal_year: Four-digit fiscal year (e.g. 2009).

    Returns:
        The amount (thousands of USD) recorded for the given keys.
    """
    return fetch_amount(company_id, line_item_id, fiscal_year)


@_make_tool
def list_available_years_tool(company_name: str, line_item_name: str) -> List[int]:
    """List every fiscal year available for *company_name* / *line_item_name*.

    Args:
        company_name: Company label (full string).
        line_item_name: Line-item label (full string).

    Returns:
        A list of fiscal-year integers sorted in ascending order.
    """
    return list_available_years(company_name, line_item_name)


@_make_tool
def calculate_difference_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return *new_value − old_value*.

    Args:
        new_value: The more recent numerical value.
        old_value: The earlier numerical value.

    Returns:
        Absolute change between the two numbers.
    """
    return calculate_difference(new_value, old_value)


@_make_tool
def calculate_percentage_change_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent numerical value.
        old_value: The earlier numerical value.

    Returns:
        Percentage change expressed as a floating-point number (e.g. -11.7).
    """
    return calculate_percentage_change(new_value, old_value)


# Distractor tool ------------------------------------------------------------
@_make_tool
def get_top_n_line_items_tool(company_name: str, fiscal_year: int, n: int = 3) -> List[Tuple[str, float]]:
    """Return the *n* largest line-items for the given company/year.

    Args:
        company_name: Full company name.
        fiscal_year: Four-digit fiscal year.
        n: Number of top line items to return; default is 3.

    Returns:
        A list of *(line_item_name, amount_thousands)* tuples sorted by amount
        in descending order.
    """
    return get_top_n_line_items(company_name, fiscal_year, n)


# ---------------------------------------------------------------------------
# Helper to construct the agent ---------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name: Chat-model identifier understood by *OpenAIModel*.
        api_key: OpenAI API key.
        api_base: Optional override for the OpenAI base URL.

    Returns:
        Configured *ToolCallingAgent* instance.
    """

    tools: List[Tool] = [
        get_company_id_tool,
        get_line_item_id_tool,
        fetch_amount_tool,
        list_available_years_tool,
        calculate_difference_tool,
        calculate_percentage_change_tool,
        get_top_n_line_items_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # `result` is a smolagents.AgentResult; `.output` holds the assistant's reply
    answer_str: str = result.output.strip()

    # 3️⃣  Persist both the short and verbose outputs ---------------------------
    Path(args.output).write_text(answer_str)

    verbose_payload = {
        "output": result.output,
        "messages": [msg.dict() if hasattr(msg, "dict") else str(msg) for msg in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
