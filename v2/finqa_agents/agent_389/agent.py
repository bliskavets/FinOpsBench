import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependencies: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env must have it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    get_category_id,
    get_expense_amount,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Tool wrappers – expose our Python helpers so the LLM can call them.          
# Each wrapper HAS a complete docstring that enumerates *every* parameter,    
# because `smolagents` validates the docs to build a strict JSON-schema.       
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:  # type: ignore[valid-type]
    """Return the names of every expense category in the database.

    Args:
        None

    Returns:
        List[str]: A list of category names, e.g. ["General and Administrative", "Marketing", ...].
    """
    return list_all_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # type: ignore[valid-type]
    """Translate an expense category *name* into its numeric ``category_id``.

    Args:
        category_name (str): The exact name of the category as returned by
            ``list_all_categories_tool``—for example, "General and Administrative".

    Returns:
        int: The internal ``category_id`` that uniquely identifies the category.
    """
    return get_category_id(category_name)


@_make_tool
def get_expense_amount_tool(category_id: int, year: int) -> float:  # type: ignore[valid-type]
    """Return the expense amount (in millions USD) for the given category/year.

    Args:
        category_id (int): Numeric identifier of the expense category.
        year (int): Fiscal year for which the expense is requested (e.g., 2012).

    Returns:
        float: Expense amount expressed in millions of U.S. dollars.
    """
    return get_expense_amount(category_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # type: ignore[valid-type]
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Args:
        old_value (float): Baseline amount (denominator of the calculation).
        new_value (float): New amount (numerator of the calculation).

    Returns:
        float: Percentage change rounded to one decimal place; positive if
        ``new_value`` is larger, negative otherwise.
    """
    return calculate_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent wired up with our wrapped tools.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ``ToolCallingAgent`` instance."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_categories_tool,
        get_category_id_tool,
        get_expense_amount_tool,
        calculate_percentage_change_tool,
    ]

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,  # generous – task solvable in ~4 calls
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full agent traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run the agent ------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # `result` is a smolagents RunResult; `.output` is the model's final answer.
    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # Write outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Verbose JSON with reasoning steps / messages.
    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # pydantic v2 vs generic objects
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
