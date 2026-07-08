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
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – the evaluation environment provides smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific business logic imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_financial_statement_id,
    list_line_items,
    map_to_canonical_line_item,
    get_line_item_amount,
    list_available_years,
    compute_percentage_change,
    get_free_cash_flow,
)

# ---------------------------------------------------------------------------
# smolagents requires that EVERY argument appearing in the function signature
# is documented in the docstring under an "Args:" section.  Otherwise the JSON
# schema auto-generation will fail (see the earlier stack-trace).  We therefore
# provide explicit, fully-specified docstrings for each wrapper below.
# ---------------------------------------------------------------------------


@_make_tool
def get_financial_statement_id_tool(year: int, statement_type: str = "Cash-Flow Statement") -> int:
    """Return the internal identifier for a given year's financial statement.

    Args:
        year: The fiscal year whose statement ID is requested (e.g., 2007).
        statement_type: The category of statement to search for. Defaults to
            "Cash-Flow Statement".

    Returns:
        The integer *id* of the matching statement inside the database.
    """
    return get_financial_statement_id(year, statement_type)


@_make_tool
def list_line_items_tool(statement_id: int) -> List[str]:
    """List all line-item names recorded for a specific statement.

    Args:
        statement_id: The unique database identifier of the statement.

    Returns:
        A list of line-item names (strings) sorted alphabetically.
    """
    return list_line_items(statement_id)


@_make_tool
def map_to_canonical_line_item_tool(alias: str) -> str:
    """Translate a line-item *alias* to its canonical database name.

    Args:
        alias: The potential synonym (case-insensitive) for a line-item.

    Returns:
        The canonical line-item name if a mapping exists, otherwise the
        original input string.
    """
    return map_to_canonical_line_item(alias)


@_make_tool
def get_line_item_amount_tool(statement_id: int, line_item_name: str) -> float:
    """Retrieve the monetary amount (USD, millions) for a line-item.

    Args:
        statement_id: The statement ID in which to search for the item.
        line_item_name: The (canonical or alias) name of the line-item.

    Returns:
        The numeric amount expressed in millions of USD.
    """
    return get_line_item_amount(statement_id, line_item_name)


@_make_tool
def list_available_years_tool(statement_type: str = "Cash-Flow Statement") -> List[int]:
    """Return all fiscal years that have the requested statement type.

    Args:
        statement_type: The kind of financial statement of interest.
            Defaults to "Cash-Flow Statement".

    Returns:
        A sorted list of four-digit years available in the database.
    """
    return list_available_years(statement_type)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, decimal_places: int = 1) -> str:
    """Compute a formatted percentage change between two numeric values.

    Args:
        new_value: The more recent value (numerator).
        old_value: The baseline value (denominator).
        decimal_places: Desired precision after the decimal point. Defaults
            to 1.

    Returns:
        A string such as "67.7%" representing the percentage change rounded
        to the requested precision.
    """
    return compute_percentage_change(new_value, old_value, decimal_places)


@_make_tool
def get_free_cash_flow_tool(year: int) -> float:
    """Return the *free cash flow* amount for the specified fiscal year.

    Args:
        year: The fiscal year whose free-cash-flow is requested (e.g., 2006).

    Returns:
        Free cash flow in millions of USD.
    """
    return get_free_cash_flow(year)


# ---------------------------------------------------------------------------
# Helper that constructs a ToolCallingAgent wired with all domain tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent pre-loaded with our tools.

    Args:
        model_name: Identifier of the chat model to use (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the provider (OpenAI compatible).
        api_base: Optional override for the base URL of the API endpoint.

    Returns:
        A configured ToolCallingAgent ready to answer the prompt.
    """

    tool_objects = [
        get_financial_statement_id_tool,
        list_line_items_tool,
        map_to_canonical_line_item_tool,
        get_line_item_amount_tool,
        list_available_years_tool,
        compute_percentage_change_tool,
        get_free_cash_flow_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # makes the reasoning trace verbose for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial analysis agent on a given system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier to use.")
    parser.add_argument("--api_key", default=None, help="API key for the selected model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls.")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent
    agent: ToolCallingAgent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()