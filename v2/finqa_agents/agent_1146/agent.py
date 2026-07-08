import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapped as tools below)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    find_category_name_by_keyword,
    get_total_for_category,
    list_all_totals_for_type,
    calculate_percentage,
    fetch_share_repurchase_cost,  # distractor
    list_acquisitions,            # distractor
)

# ---------------------------------------------------------------------------
# Tool wrappers – **each docstring explicitly documents *every* parameter**
# ---------------------------------------------------------------------------

@tool
def list_obligation_categories_tool(obligation_type: str = "contractual") -> List[str]:
    """Return a list of obligation-category names.

    Args:
        obligation_type: Which obligation type to filter by (e.g. "contractual").

    Returns:
        A list of category names that belong to the specified obligation type.
    """
    return list_obligation_categories(obligation_type)


@tool
def find_category_name_by_keyword_tool(keyword: str, obligation_type: str = "contractual") -> str:
    """Locate the first category containing *keyword*.

    Args:
        keyword: Sub-string to search for (case-insensitive).
        obligation_type: Obligation type to search within (default "contractual").

    Returns:
        The exact category name that matches the search criteria.
    """
    return find_category_name_by_keyword(keyword, obligation_type)


@tool
def get_total_for_category_tool(category_name: str) -> float:
    """Fetch the total dollar amount (in millions) for *category_name*.

    Args:
        category_name: Exact obligation category name.

    Returns:
        The total amount (millions of USD) recorded for that category.
    """
    return get_total_for_category(category_name)


@tool
def list_all_totals_for_type_tool(obligation_type: str = "contractual") -> List[float]:
    """Return every *total* amount for the supplied obligation type.

    Args:
        obligation_type: Obligation type filter, e.g. "contractual".

    Returns:
        A list of totals (floats, millions of USD) for each category.
    """
    return list_all_totals_for_type(obligation_type)


@tool
def calculate_percentage_tool(part: float, whole: float, round_to: int = 0) -> str:
    """Compute (part ÷ whole × 100) formatted as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        round_to: Number of decimal places to round to (0 ⇒ nearest integer).

    Returns:
        A human-readable percentage string, e.g. "11%" or "11.3%".
    """
    return calculate_percentage(part, whole, round_to)

# ---- Distractor tools -----------------------------------------------------

@tool
def fetch_share_repurchase_cost_tool(year: int) -> float:
    """Return the share-repurchase cost for *year* (distractor).

    Args:
        year: Fiscal year of interest (e.g. 2016).

    Returns:
        Total cost of share repurchases in millions of USD.
    """
    return fetch_share_repurchase_cost(year)


@tool
def list_acquisitions_tool() -> List[tuple]:
    """List company acquisitions (distractor).

    Returns:
        A list of tuples (year, target_name, price_in_millions).
    """
    return list_acquisitions()


# ---------------------------------------------------------------------------
# Helper to assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to all available tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_obligation_categories_tool,
        find_category_name_by_keyword_tool,
        get_total_for_category_tool,
        list_all_totals_for_type_tool,
        calculate_percentage_tool,
        # distractors
        fetch_share_repurchase_cost_tool,
        list_acquisitions_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,  # safeguard to avoid infinite loops
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File in which to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose reasoning log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": run_result.messages,  # detailed dialogue incl. tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()