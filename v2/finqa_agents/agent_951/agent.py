import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

from smolagents.models import OpenAIModel  # type: ignore
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    )

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_snapshot_id,
    list_liability_categories,
    get_liability_amount,
    sum_liabilities,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# smolagents requires that every argument mentioned in the function signature
# appears in the docstring under an "Args:" section.  The lack of such
# descriptions caused the previous run to fail with a DocstringParsingException.
# The wrappers below therefore provide full Google-style docstrings.
# ---------------------------------------------------------------------------


@_make_tool
def get_snapshot_id_tool(org_name: str, year: int, date_label: str) -> int:
    """Return an internal *snapshot_id* for a given organisation / year / date.

    Args:
        org_name: Organisation name (case-insensitive, e.g. "PNC Financial Services Group").
        year: Four-digit calendar year (e.g. ``2011``).
        date_label: Reporting date label such as ``"december 31"`` (case-insensitive).

    Returns:
        Integer snapshot identifier corresponding to the provided triple.
    """
    return get_snapshot_id(org_name, year, date_label)


@_make_tool
def list_liability_categories_tool(snapshot_id: int) -> List[str]:
    """List all liability **category names** available inside a snapshot.

    Args:
        snapshot_id: Identifier obtained from :pyfunc:`get_snapshot_id_tool`.

    Returns:
        A list of lower-cased category names, e.g. ``["residential mortgages", "home equity"]``.
    """
    return list_liability_categories(snapshot_id)


@_make_tool
def get_liability_amount_tool(snapshot_id: int, category_name: str) -> float:
    """Fetch the amount (in **millions USD**) for a single liability category.

    Args:
        snapshot_id: Identifier of the accounting snapshot (see :pyfunc:`get_snapshot_id_tool`).
        category_name: Liability category to look up (case-insensitive).

    Returns:
        Numeric amount expressed in millions of dollars.
    """
    return get_liability_amount(snapshot_id, category_name)


@_make_tool
def sum_liabilities_tool(snapshot_id: int) -> float:
    """Aggregate **all** liability amounts for the specified snapshot.

    Args:
        snapshot_id: Identifier of the accounting snapshot whose liabilities should be summed.

    Returns:
        Total liabilities for the snapshot (millions USD).
    """
    return sum_liabilities(snapshot_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Convert a ratio into a percentage string (e.g. ``"64%"``).

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.  Must be non-zero.
        round_to_int: Whether to round the resulting percentage to the nearest integer.

    Returns:
        Percentage formatted as a string with a trailing percent sign.
    """
    return calculate_percentage(numerator, denominator, round_to_int)


# ---------------------------------------------------------------------------
# Helper that assembles the ToolCallingAgent instance wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to finance-domain tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (or compatible provider key).
        api_base: Base URL for the API endpoint (useful when hitting a proxy).

    Returns:
        Configured :class:`smolagents.ToolCallingAgent`.
    """
    tools = [
        get_snapshot_id_tool,
        list_liability_categories_tool,
        get_liability_amount_tool,
        sum_liabilities_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,            # ample for this task
        verbosity_level=20,      # capture reasoning chain
        return_full_result=True, # we want both answer & messages
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – runs the agent and saves both short & verbose outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial liabilities task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning & history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using a compatible proxy)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result: Any = agent.run(system_prompt)

    # smolagents returns an object with `.output` & `.messages`.  Fallback if structure differs.
    try:
        final_answer = str(result.output).strip()
        messages = result.messages  # type: ignore[attr-defined]
    except AttributeError:
        final_answer = str(result).strip()
        messages = None

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"output": final_answer, "messages": messages}, default=str))


if __name__ == "__main__":
    main()
