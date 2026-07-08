import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party deps
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env provides it
    raise ImportError(
        "The `smolagents` Python package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_recurring_category_names,
    list_nonrecurring_category_names,
    get_category_expenditure,
    sum_amounts,
    calculate_percentage_change,
    random_nonrecurring_category,
)

###############################################################################
# Wrap raw functions with the `@tool` decorator so the agent can call them
###############################################################################


@_make_tool
def list_recurring_category_names_tool() -> List[str]:
    """Return the names of all *recurring* capital-expenditure categories."""

    return list_recurring_category_names()


@_make_tool
def list_nonrecurring_category_names_tool() -> List[str]:
    """Return the names of all *non-recurring* capital-expenditure categories.
    Mostly a distraction for the current task.
    """

    return list_nonrecurring_category_names()


@_make_tool
def get_category_expenditure_tool(category_name: str, year: int) -> int:
    """Return the amount (in thousands of USD) spent for *category_name* in *year*.

    Args:
        category_name: Exact name of the expenditure category as returned by
            ``list_recurring_category_names_tool`` or
            ``list_nonrecurring_category_names_tool``.
        year: Four-digit calendar year (e.g. ``2007``).
    """

    return get_category_expenditure(category_name, year)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: A list of integers, each representing an amount in thousands
            of dollars.
    """

    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_change_tool(old_value: int, new_value: int) -> str:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value (denominator).
        new_value: New numeric value (numerator).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def random_nonrecurring_category_tool() -> str:
    """Return the name of a random non-recurring expenditure category (decoy)."""

    return random_nonrecurring_category()


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a `ToolCallingAgent` wired to our financial tools."""

    tools = [
        list_recurring_category_names_tool,
        list_nonrecurring_category_names_tool,
        get_category_expenditure_tool,
        sum_amounts_tool,
        calculate_percentage_change_tool,
        random_nonrecurring_category_tool,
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

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Execute the agent on the given prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write the agent's reasoning (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()