import argparse
import json
from pathlib import Path
from typing import List, Optional

# -----------------------------------------------------------------------------
# Third-party dependency: smolagents
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n        `pip install smolagents`.\n    "
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    get_category_description,
    get_category_id,
    list_available_fiscal_years,
    get_fiscal_year_id,
    get_earnings_amount,
    compute_ratio,
    format_percentage,
)

###############################################################################
# 1. Wrap each domain function with the `@tool` decorator so that the LLM can
#    invoke them autonomously.  **Each docstring MUST document all parameters**
#    because `smolagents` auto-generates JSON schemas from them.
###############################################################################

@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return all earnings category names stored in the finance database.

    Returns:
        A list of machine-readable category names, e.g.::
            ['interest_income', 'royalty_income', ...]
    """
    return list_available_categories()


@_make_tool
def get_category_description_tool(category_name: str) -> str:
    """Return the plain-English description for a given earnings category.

    Args:
        category_name: The **machine-readable** category name, for example
            ``'interest_income'`` or ``'total'``.

    Returns:
        A human-readable description of the category (sentence-case text).
    """
    return get_category_description(category_name)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a category *name* to its internal numeric ID.

    Args:
        category_name: The machine-readable category identifier such as
            ``'interest_income'``.

    Returns:
        An integer primary-key ID used within the database.
    """
    return get_category_id(category_name)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """List all fiscal years contained in the finance database.

    Returns:
        A list of integers, e.g. ``[2008, 2009, 2010, 2011]``.
    """
    return list_available_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Translate a calendar year into the database's internal year ID.

    Args:
        year: The calendar year of interest, for example ``2010``.

    Returns:
        An integer primary-key ID used within the database.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_earnings_amount_tool(category_id: int, fiscal_year_id: int) -> float:
    """Return the monetary amount (in millions USD) for a category/year combo.

    Args:
        category_id: The numeric primary-key ID of the category (see
            ``get_category_id_tool``).
        fiscal_year_id: The numeric primary-key ID of the fiscal year (see
            ``get_fiscal_year_id_tool``).

    Returns:
        The amount expressed in **millions of U.S. dollars**.
    """
    return get_earnings_amount(category_id, fiscal_year_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``(numerator / denominator) × 100`` without rounding.

    Args:
        numerator: The part value (e.g., interest income).
        denominator: The whole value (e.g., total other income).

    Returns:
        The raw percentage value *before rounding*, as a ``float``.
    """
    return compute_ratio(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage with the requested precision.

    Args:
        value: The raw percentage value (e.g., ``15.8878``).
        decimals: Number of digits to display after the decimal point.

    Returns:
        A string like ``'15.9%'``.
    """
    return format_percentage(value, decimals)


###############################################################################
# 2. Helper to build the agent object
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all finance-domain tools.

    Args:
        model_name: The chat model to use (e.g., ``'gpt-3.5-turbo-0613'``).
        api_key: API key for the inference provider. May be ``None`` if the
            environment variable is already set.
        api_base: Optional custom base URL for self-hosted endpoints.

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        list_available_categories_tool,
        get_category_description_tool,
        get_category_id_tool,
        list_available_fiscal_years_tool,
        get_fiscal_year_id_tool,
        get_earnings_amount_tool,
        compute_ratio_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,            # prevents infinite loops
        verbosity_level=0,       # keep console noise down
        return_full_result=True, # capture reasoning trace for debugging
    )
    return agent


###############################################################################
# 3. CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be saved")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # `smolagents` returns an object whose `.output` holds the final answer and
    # `.messages` contains the full conversational trace.  We guard for the case
    # where a plain string is returned to stay future-proof.
    if hasattr(result, "output"):
        final_answer = str(result.output).strip()
        verbose_payload = {
            "output": result.output,
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
        }
    else:  # fallback – treat entire return value as the answer
        final_answer = str(result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    # ------------------------------------------------------------------
    # 3️⃣  Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
