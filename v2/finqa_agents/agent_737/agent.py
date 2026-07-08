import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_line_item_id,
    get_financial_amount,
    calculate_percentage_change,
    list_company_names,
    list_line_items,
)

###############################################################################
# 1️⃣  Wrap each callable with the @tool decorator so the LLM can invoke them
###############################################################################


@_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier of a company.

    Args:
        company_name: The official company name (case-insensitive match).

    Returns:
        Database identifier (integer) uniquely representing the company.
    """
    return get_company_id(company_name)


@_tool
def get_line_item_id_tool(line_item_name: str) -> int:
    """Return the identifier for a financial statement line item.

    Args:
        line_item_name: The exact name of the line item (case-insensitive).

    Returns:
        Integer identifier of the requested line item.
    """
    return get_line_item_id(line_item_name)


@_tool
def get_financial_amount_tool(company_id: int, line_item_id: int, year: int) -> float:
    """Fetch the numeric amount (in millions USD) booked for a given trio.

    Args:
        company_id: Internal company identifier returned by get_company_id_tool.
        line_item_id: Internal line-item identifier returned by get_line_item_id_tool.
        year: Fiscal/calendar year of interest (e.g., 2011).

    Returns:
        Amount in **millions** of USD.
    """
    return get_financial_amount(company_id, line_item_id, year)


@_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: The base amount.
        new_value: The amount to compare against the base.

    Returns:
        Percentage change expressed as a float (e.g., 3.2 means +3.2%).
    """
    return calculate_percentage_change(old_value, new_value)


# The following two tools are optional / distractors but available to the agent
@_tool
def list_company_names_tool() -> List[str]:
    """Return a sorted list of all company names present in the database.

    Returns:
        Alphabetically-sorted list of company names.
    """
    return list_company_names()


@_tool
def list_line_items_tool() -> List[str]:
    """Return a list of all financial line-item names in the database.

    Returns:
        List of line-item names.
    """
    return list_line_items()


###############################################################################
# 2️⃣  Helper to build a smolagents ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tool wrappers.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key: OpenAI API key (or compatible provider key).
        api_base: Optional custom API base URL.

    Returns:
        Configured ToolCallingAgent ready for execution.
    """

    tool_objects = [
        get_company_id_tool,
        get_line_item_id_tool,
        get_financial_amount_tool,
        calculate_percentage_change_tool,
        # optional / distractors
        list_company_names_tool,
        list_line_items_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=8,          # Optimal path is four steps; eight gives breathing room
        return_full_result=True,
        verbosity_level=20,   # Capture reasoning steps for debugging
    )
    return agent


###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM-powered agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose debug info
    verbose_payload = {
        "final_output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
