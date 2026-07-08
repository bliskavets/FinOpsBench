import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# -----------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_categories_by_classification,
    get_yearly_balance,
    compute_percentage_change,
    get_business_segments_for_category,
    get_years_with_balances,
    get_all_yearly_balances,
)

# -----------------------------------------------------------------------------
# Tool wrappers – every function must have a fully-specified docstring so that
# smolagents can derive the JSON schema for the function automatically.
# -----------------------------------------------------------------------------


@_make_tool
def list_categories_by_classification_tool(classification: str) -> List[str]:
    """Return category names that fall under a given *classification*.

    Args:
        classification (str): The umbrella label to filter on (e.g. "lending commitments").

    Returns:
        List[str]: An alphabetically-sorted list of category names that belong to
        *classification*.
    """
    return list_categories_by_classification(classification)


@_make_tool
def get_yearly_balance_tool(category_name: str, fiscal_year: int) -> int:
    """Return the balance (in USD millions) for *category_name* in *fiscal_year*.

    Args:
        category_name (str): Exact category name (case-insensitive).
        fiscal_year (int): Four-digit fiscal year (e.g. 2018).

    Returns:
        int: Balance expressed in millions of USD.
    """
    return get_yearly_balance(category_name, fiscal_year)


@_make_tool
def compute_percentage_change_tool(current_amount: int, previous_amount: int, decimals: int = 1) -> str:
    """Compute the percentage change from *previous_amount* ➞ *current_amount*.

    Args:
        current_amount (int): The newer period's value.
        previous_amount (int): The older period's value.
        decimals (int, optional): Number of decimal places to round to. Defaults to ``1``.

    Returns:
        str: Percentage change formatted with the requested precision and a trailing ``%`` sign.
    """
    return compute_percentage_change(current_amount, previous_amount, decimals)


@_make_tool
def get_business_segments_for_category_tool(category_name: str) -> List[str]:
    """Return all business segments associated with *category_name*.

    Args:
        category_name (str): Exact category name.

    Returns:
        List[str]: Business-segment names that map to *category_name*.
    """
    return get_business_segments_for_category(category_name)


@_make_tool
def get_years_with_balances_tool(category_name: str) -> List[int]:
    """List the fiscal years for which we have balances for *category_name*.

    Args:
        category_name (str): Exact category name.

    Returns:
        List[int]: Sorted list of available fiscal years (e.g. ``[2016, 2017, 2018]``).
    """
    return get_years_with_balances(category_name)


@_make_tool
def get_all_yearly_balances_tool(category_name: str) -> Dict[int, int]:
    """Return a mapping year → balance for *category_name*.

    Args:
        category_name (str): Exact category name.

    Returns:
        Dict[int, int]: Keys are fiscal years; values are balances in millions of USD.
    """
    return get_all_yearly_balances(category_name)


# -----------------------------------------------------------------------------
# Agent factory
# -----------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str, optional): Chat model name. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key. If ``None`` the default env var is used.
        api_base (str, optional): Alternative base URL for self-hosted endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_categories_by_classification_tool,
        get_yearly_balance_tool,
        compute_percentage_change_tool,
        get_business_segments_for_category_tool,
        get_years_with_balances_tool,
        get_all_yearly_balances_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include tool-call trace – invaluable for debugging
        return_full_result=True,
    )


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
