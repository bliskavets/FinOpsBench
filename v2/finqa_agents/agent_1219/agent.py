import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – expected to be available inside the evaluation image
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_types,
    list_financial_categories,
    list_synonyms_for_category,
    resolve_category_synonym,
    get_available_years_for_statement,
    get_amount_for_category_year,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# ʟʟᴍ-exposed wrappers.  We **only** wrap the underlying Python functions and
# provide detailed Google-style docstrings so `smolagents` can derive the JSON
# schema for tool calling.
# ---------------------------------------------------------------------------


@_tool
def list_statement_types_tool() -> List[str]:
    """List every distinct statement type stored in the database."""

    return list_statement_types()


@_tool
def list_financial_categories_tool() -> List[str]:
    """List all canonical financial-category names available in the database."""

    return list_financial_categories()


@_tool
def list_synonyms_for_category_tool(category_name: str) -> List[str]:
    """Get registered synonyms for a canonical category name.

    Args:
        category_name: The canonical financial-category name (case-insensitive).

    Returns:
        A list of synonyms/aliases mapped to *category_name*.
    """

    return list_synonyms_for_category(category_name)


@_tool
def resolve_category_synonym_tool(alias: str) -> str:
    """Resolve an alias to its canonical financial-category name.

    Args:
        alias: A synonym, abbreviation, or the canonical name itself.

    Returns:
        The canonical financial-category name that *alias* maps to.
    """

    return resolve_category_synonym(alias)


@_tool
def get_available_years_for_statement_tool(statement_type: str) -> List[int]:
    """List all fiscal years that have data for a given statement type.

    Args:
        statement_type: Statement type such as ``cashflow`` or ``income``.

    Returns:
        Sorted list of years (integers) available for *statement_type*.
    """

    return get_available_years_for_statement(statement_type)


@_tool
def get_amount_for_category_year_tool(
    category_name: str,
    year: int,
    statement_type: str = "cashflow",
) -> float:
    """Retrieve the numeric amount for *(category, year, statement_type)*.

    Args:
        category_name: Canonical financial-category name.
        year: Fiscal year (e.g., 2007).
        statement_type: Statement type to query; defaults to ``cashflow``.

    Returns:
        The amount as a floating-point number.
    """

    return get_amount_for_category_year(category_name, year, statement_type)


@_tool
def calculate_percentage_change_tool(previous_amount: float, current_amount: float) -> float:
    """Calculate percentage change between two amounts.

    Args:
        previous_amount: The earlier period's numeric value.
        current_amount: The later period's numeric value.

    Returns:
        Percentage change rounded to one decimal (positive implies growth).
    """

    return calculate_percentage_change(previous_amount, current_amount)


# ---------------------------------------------------------------------------
# Helper that constructs the ToolCallingAgent wired with the wrappers above.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Chat-model ID (defaults to OpenAI "gpt-3.5-turbo-0613").
        api_key: Provider API key, if required.
        api_base: Alternative API base URL, if applicable.

    Returns:
        Configured ``ToolCallingAgent`` ready for execution.
    """

    tools = [
        list_statement_types_tool,
        list_financial_categories_tool,
        list_synonyms_for_category_tool,
        resolve_category_synonym_tool,
        get_available_years_for_statement_tool,
        get_amount_for_category_year_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # ample for the task complexity
        verbosity_level=20,  # keep rich trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Entry-point that executes the agent and persists results."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system-prompt text file",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the agent's final answer will be written",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool-call logs",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to serialisable form for debugging
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
