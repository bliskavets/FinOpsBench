import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents (https://github.com/homanp/smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents` before executing this script."  # noqa: E501
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_categories as _list_share_categories,
    get_category_id as _get_category_id,
    fetch_year_end_balance as _fetch_year_end_balance,
    compute_balance_change as _compute_balance_change,
    total_granted_shares_for_year as _total_granted_shares_for_year,
    list_years_available as _list_years_available,
)

###############################################################################
# Wrapper helpers – each decorated with @tool so *smolagents* can discover them
###############################################################################


@_make_tool
def list_share_categories() -> List[str]:
    """Return the names of all share categories tracked in the database."""

    return _list_share_categories()


@_make_tool
def get_category_id(category_name: str) -> int:
    """Translate a category name to its internal identifier.

    Args:
        category_name (str): The exact text of the share category. The match is
            case-insensitive.

    Returns:
        int: Numeric ``category_id`` in the database.
    """

    return _get_category_id(category_name)


@_make_tool
def fetch_year_end_balance(category_id: int, year: int) -> int:
    """Get the December-31 balance (in thousands of shares).

    Args:
        category_id (int): Numeric identifier returned by ``get_category_id``.
        year (int): Calendar year (e.g. 2014).

    Returns:
        int: Balance expressed in *thousands* of shares.
    """

    return _fetch_year_end_balance(category_id, year)


@_make_tool
def compute_balance_change(category_name: str, start_year: int, end_year: int) -> int:
    """Convenience helper – change between two year-end balances.

    Args:
        category_name (str): Human-readable name of the share category.
        start_year (int): First year (balance at 31-Dec of this year is the minuend).
        end_year (int): Second year (balance at 31-Dec of this year is the subtrahend).

    Returns:
        int: Net change (``end_year − start_year``) in thousands of shares.
    """

    return _compute_balance_change(category_name, start_year, end_year)


# The next two tools are **distractors**; they are not needed for the optimal
# solution but are provided to enrich the environment.

@_make_tool
def total_granted_shares_for_year(category_name: str, year: int) -> int:
    """Return the total shares granted during a specific year.

    Args:
        category_name (str): Share category to query.
        year (int): Calendar year (e.g. 2012).

    Returns:
        int: Granted shares (thousands). Data is synthetic and *not* required
            for the main task.
    """

    return _total_granted_shares_for_year(category_name, year)


@_make_tool
def list_years_available() -> List[int]:
    """Return a sorted list of calendar years present in the database."""

    return _list_years_available()


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to the wrappers defined above."""

    tool_objs = [
        list_share_categories,
        get_category_id,
        fetch_year_end_balance,
        compute_balance_change,
        total_granted_shares_for_year,  # distractor
        list_years_available,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility: make the list of ChatMessage objects JSON-serialisable
# ---------------------------------------------------------------------------

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    """Convert ChatMessage / pydantic objects into plain python structures."""

    serialised: List[Any] = []
    for m in msgs:
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())  # type: ignore[arg-type]
        elif hasattr(m, "dict"):
            serialised.append(m.dict())  # type: ignore[arg-type]
        else:
            serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
