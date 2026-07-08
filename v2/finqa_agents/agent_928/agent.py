import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation environment must provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_categories,
    get_category_id_by_name,
    get_yearly_balance,
    list_years_for_category,
    get_category_metadata,
    calculate_percentage_change,
    compute_absolute_change,
    format_percentage,
)

###############################################################################
# Tool wrappers – expose python callables to the LLM through the @tool decorator
###############################################################################


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """Return the names of **all** asset categories recorded in the database."""

    return list_asset_categories()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a human-readable category name to its internal identifier.

    Args:
        category_name: Asset-category label (case-insensitive, e.g. "Level 3").

    Returns:
        The integer primary-key ID associated with *category_name* in the DB.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_yearly_balance_tool(category_id: int, year: int) -> float:
    """Return the year-end balance for a given asset category.

    Args:
        category_id: Numeric ID obtained from ``get_category_id_by_name``.
        year: Calendar year whose closing balance is requested (e.g. 2009).

    Returns:
        Balance in millions of USD for *category_id* at the end of *year*.
    """

    return get_yearly_balance(category_id, year)


@_make_tool
def list_years_for_category_tool(category_id: int) -> List[int]:
    """List every year for which a balance entry exists for *category_id*.

    Args:
        category_id: Numeric ID of the asset category.

    Returns:
        A sorted list of year integers available for the category.
    """

    return list_years_for_category(category_id)


@_make_tool
def get_category_metadata_tool(category_id: int) -> dict:
    """Return miscellaneous metadata for an asset category.

    Args:
        category_id: Numeric ID of the asset category.

    Returns:
        Dictionary containing keys ``inception_year``, ``is_active`` and ``notes``.
    """

    return get_category_metadata(category_id)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 1) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        start_value: Beginning amount (denominator).
        end_value:   Ending amount (numerator).
        precision:   Number of decimal places to round to (default = 1).

    Returns:
        The percent change from *start_value* → *end_value*, rounded to *precision*.
    """

    return calculate_percentage_change(start_value, end_value, precision)


@_make_tool
def compute_absolute_change_tool(start_value: float, end_value: float) -> float:
    """Return the raw difference between *end_value* and *start_value*.

    Args:
        start_value: Beginning value.
        end_value:   Ending value.

    Returns:
        ``end_value - start_value`` (same units as inputs).
    """

    return compute_absolute_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value: Numeric percentage (e.g. 13.7).

    Returns:
        String with a trailing percent sign (e.g. "13.7%").
    """

    return format_percentage(value)


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent ready for inference."""

    tool_list = [
        list_asset_categories_tool,
        get_category_id_by_name_tool,
        get_yearly_balance_tool,
        list_years_for_category_tool,
        get_category_metadata_tool,
        calculate_percentage_change_tool,
        compute_absolute_change_tool,
        format_percentage_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=llm,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the assistant's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / self-hosted endpoints)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Invoke the agent
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
