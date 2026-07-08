import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval harness ships smolagents
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_contractual_obligation_categories,
    list_relevant_contractual_obligation_categories,
    is_category_relevant,
    list_payment_periods,
    get_period_code_by_description,
    get_payment_amount_for_category_and_period,
    sum_payments_across_categories,
)

###############################################################################
# Wrap *each* function with the @tool decorator so the LLM can invoke them
###############################################################################


@_make_tool
def list_all_contractual_obligation_categories_tool() -> List[str]:
    """Return every contractual-obligation category recorded in the database.

    Noise categories (not part of the official disclosure) are included so the
    caller must subsequently filter them out if needed.

    Returns:
        A list of category names (strings).
    """
    return list_all_contractual_obligation_categories()


@_make_tool
def list_relevant_contractual_obligation_categories_tool() -> List[str]:
    """Return only the categories that are marked as *relevant* in the DB.

    These categories correspond to the rows that appear in the company’s
    official disclosure table.

    Returns:
        A list of category names (strings) that are relevant.
    """
    return list_relevant_contractual_obligation_categories()


@_make_tool
def is_category_relevant_tool(category_name: str) -> bool:
    """Tell whether a specific category belongs to the official disclosure.

    Args:
        category_name: The exact name of the contractual-obligation category.

    Returns:
        True if the category is relevant (part of the disclosure table),
        False otherwise.
    """
    return is_category_relevant(category_name)


@_make_tool
def list_payment_periods_tool():
    """List all payment-period codes together with their descriptions.

    Returns:
        A list of tuples ``(code, description)`` ordered by the canonical
        sort order (e.g., ``("LT1Y", "Payments due in less than 1 year")``).
    """
    return list_payment_periods()


@_make_tool
def get_period_code_by_description_tool(description: str) -> Optional[str]:
    """Translate a human-readable period *description* into its compact code.

    Args:
        description: The exact description as stored in the DB, e.g.,
            "Payments due in less than 1 year".

    Returns:
        The associated period code (e.g., "LT1Y") or ``None`` if not found.
    """
    return get_period_code_by_description(description)


@_make_tool
def get_payment_amount_for_category_and_period_tool(
    category_name: str, period_description: str
) -> Optional[int]:
    """Return the monetary amount for a specific (category, period) pair.

    Args:
        category_name: Exact contractual-obligation category name.
        period_description: Human-readable description of the payment period
            (e.g., "Payments due in less than 1 year").

    Returns:
        Amount in millions of USD, or ``None`` if the pair is not present.
    """
    return get_payment_amount_for_category_and_period(category_name, period_description)


@_make_tool
def sum_payments_across_categories_tool(
    category_names: List[str], period_description: str
) -> Optional[int]:
    """Sum payment amounts for multiple categories over a given period.

    Args:
        category_names: List of contractual-obligation category names.
        period_description: Human-readable description of the payment period.

    Returns:
        The total amount (in millions of USD) for the requested period across
        all provided categories, or ``None`` if the period description is
        invalid.
    """
    return sum_payments_across_categories(category_names, period_description)


###############################################################################
# Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        list_all_contractual_obligation_categories_tool,
        list_relevant_contractual_obligation_categories_tool,
        is_category_relevant_tool,
        list_payment_periods_tool,
        get_period_code_by_description_tool,
        get_payment_amount_for_category_and_period_tool,
        sum_payments_across_categories_tool,
    ]

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # ample budget
        verbosity_level=20,  # capture reasoning trace
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative interface
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
