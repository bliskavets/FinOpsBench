import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents – minimal agent framework used for tool-calling LLMs
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator that converts a function → Tool object
except ImportError as exc:  # pragma: no cover – evaluation infra will have the lib installed
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_debt_categories,
    list_available_years,
    get_debt_amount,
    get_debt_amounts_for_category,
    get_top_n_categories_by_year,
    get_debt_note,
)

###############################################################################
#  Tool wrappers
###############################################################################

@tool
def list_all_debt_categories_tool() -> List[str]:
    """Return every debt category name available in the database."""
    return list_all_debt_categories()


@tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* debt data exist."""
    return list_available_years()


@tool
def get_debt_amount_tool(category_name: str, year: int) -> int:
    """Return the debt amount (in millions of USD) for a specific category/year.

    Args:
        category_name: Exact debt category label (e.g., "Junior Subordinated Debt").
        year: Calendar year of interest (e.g., ``2007``).

    Returns:
        Amount in **millions of dollars** associated with the (category, year) pair.
    """
    return get_debt_amount(category_name, year)


@tool
def get_debt_amounts_for_category_tool(category_name: str) -> List[Dict[str, int]]:
    """Return a chronological list of debt amounts for a single category.

    Args:
        category_name: Exact debt category label.

    Returns:
        A list of dictionaries—each containing keys ``year`` and ``amount_million``—
        ordered by ascending year.
    """
    return get_debt_amounts_for_category(category_name)


@tool
def get_top_n_categories_by_year_tool(year: int, n: int = 3) -> List[Dict[str, Any]]:
    """Return the *n* largest debt categories for a given year (mostly for context).

    Args:
        year: Calendar year of interest.
        n: Number of top categories to return (default = 3).

    Returns:
        List of dictionaries with keys ``category`` and ``amount_million``.
    """
    return get_top_n_categories_by_year(year, n)


@tool
def get_debt_note_tool(category_name: str) -> str:
    """Return a descriptive note tied to a particular debt category.

    Args:
        category_name: Exact debt category label.

    Returns:
        Plain-text explanatory note (may be empty). Mainly provided as background noise.
    """
    return get_debt_note(category_name)


# Aggregate all Tool objects in a list that can be fed into the agent
TOOLS = [
    list_all_debt_categories_tool,
    list_available_years_tool,
    get_debt_amount_tool,
    get_debt_amounts_for_category_tool,
    get_top_n_categories_by_year_tool,
    get_debt_note_tool,
]

# ---------------------------------------------------------------------------
# Helper to build the agent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our TOOL set."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous step budget
        verbosity_level=20,    # record chain-of-thought + tool calls
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – executes the agent and persists outputs
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401 – simple imperative function
    parser = argparse.ArgumentParser(description="Run the financial QA agent over the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure/OpenAI-compatible endpoints)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and execute
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – final answer and verbose trace
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
