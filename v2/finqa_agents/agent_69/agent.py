import argparse
import json
from pathlib import Path
from typing import List, Optional

# ===========================================================================
#  External dependency – smolagents
# ===========================================================================
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment should ship it
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n"
        "   pip install smolagents\n"
        "before execution."
    ) from exc

# ===========================================================================
#  Domain-specific python functions coming from our augmented toolset
# ===========================================================================
from tools_augmented import (
    list_intangible_asset_categories,
    get_amortisable_intangible_categories,
    is_category_amortisable,
    get_accumulated_amortisation_thousand,
    get_annual_amortisation_expense,
    convert_thousand_to_million,
    sum_numbers,
    goodwill_impairment_status,
    get_non_amortisable_categories,
)

###############################################################################
#                         smolagents TOOL WRAPPERS                           #
###############################################################################
# Every wrapped function *must* have a docstring that documents its arguments –
# the smolagents decorator relies on it to build a JSON schema.               #
###############################################################################


@make_tool
def list_intangible_asset_categories_tool() -> List[str]:
    """Return every recorded intangible-asset category name in the database."""

    return list_intangible_asset_categories()


@make_tool
def get_amortisable_intangible_categories_tool() -> List[str]:
    """Return the subset of intangible-asset categories that are amortisable."""

    return get_amortisable_intangible_categories()


@make_tool
def is_category_amortisable_tool(category: str) -> bool:
    """Determine whether a single category is amortisable.

    Args:
        category: The exact category name returned by
            `list_intangible_asset_categories_tool()`.

    Returns:
        True if the category is amortisable, otherwise False.
    """

    return is_category_amortisable(category)


@make_tool
def get_accumulated_amortisation_thousand_tool(category: str, year: int) -> float:
    """Fetch accumulated amortisation for *one* category and year (thousands USD).

    Args:
        category: Intangible-asset category name.
        year: Fiscal year-end (e.g., 2005).

    Returns:
        Accumulated amortisation expressed in *thousands* of USD.
    """

    return get_accumulated_amortisation_thousand(category, year)


@make_tool
def get_annual_amortisation_expense_tool(category: str, year: int) -> float:
    """Return the amortisation expense for a category and year (millions USD).

    Args:
        category: Intangible-asset category name.
        year: Fiscal year (e.g., 2006).

    Returns:
        Amortisation expense in *millions* of USD.
    """

    return get_annual_amortisation_expense(category, year)


@make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert an amount expressed in thousands of dollars to millions.

    Args:
        amount_thousand: Monetary value in thousands of USD.

    Returns:
        Equivalent value in millions of USD.
    """

    return convert_thousand_to_million(amount_thousand)


@make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        numbers: A list of numeric values.

    Returns:
        The sum of the supplied numbers.
    """

    return sum_numbers(numbers)


# --------------------------- Distractor tools ----------------------------- #


@make_tool
def goodwill_impairment_status_tool() -> str:
    """Return the company’s goodwill-impairment disclosure (irrelevant to task)."""

    return goodwill_impairment_status()


@make_tool
def get_non_amortisable_categories_tool() -> List[str]:
    """Return intangible-asset categories that are *not* amortisable."""

    return get_non_amortisable_categories()


###############################################################################
#                           AGENT CONSTRUCTION                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all finance-analysis tools.

    Args:
        model_name: Name / ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the provider (if required by the runtime).
        api_base:   Optional custom base URL for the API.

    Returns:
        An initialised `ToolCallingAgent` instance.
    """

    tool_objects: List[Tool] = [
        list_intangible_asset_categories_tool,
        get_amortisable_intangible_categories_tool,
        is_category_amortisable_tool,
        get_accumulated_amortisation_thousand_tool,
        get_annual_amortisation_expense_tool,
        convert_thousand_to_million_tool,
        sum_numbers_tool,
        goodwill_impairment_status_tool,
        get_non_amortisable_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,  # makes `output_verbose` useful for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
#                                 CLI ENTRY                                  #
###############################################################################

def main() -> None:  # noqa: D401 – execution entry-point
    parser = argparse.ArgumentParser(
        description="Run the tool-calling financial-analysis agent on the given system prompt."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Where the agent’s final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning and tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run the agent
    agent_result = agent.run(system_prompt)

    # 4️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "final_output": agent_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()