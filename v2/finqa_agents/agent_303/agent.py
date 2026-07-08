import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation environment provides smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_collateral_categories,
    get_primary_collateral_category,
    fetch_collateral_record,
    convert_to_billions,
    calculate_percent_change,
    get_random_financial_fact,
)

###############################################################################
# smolagents requires each exposed function ("tool") to have a docstring that
# **explicitly documents every argument**.  We therefore use Google-style
# docstrings with full *Args* / *Returns* sections.
###############################################################################


@_tool
def list_all_collateral_categories_tool() -> List[str]:
    """Return every collateral category stored in the database.

    Returns:
        List[str]: A list containing the textual names of all collateral
        categories (order undefined).
    """

    return list_all_collateral_categories()


@_tool
def get_primary_collateral_category_tool() -> str:
    """Return the category that is flagged as the task’s primary target.

    Returns:
        str: Name of the collateral category where *is_primary_target = 1*.
    """

    return get_primary_collateral_category()


@_tool
def fetch_collateral_record_tool(category_name: str, year: int) -> Tuple[float, str]:
    """Fetch the collateral amount and its unit for a category / year pair.

    Args:
        category_name: Exact text name of the collateral category (case-sensitive).
        year: Calendar year to query (e.g., 2008).

    Returns:
        Tuple[float, str]: A two-element tuple ``(amount, unit)`` where ``unit``
        is either ``"billion"`` or ``"million"``.
    """

    return fetch_collateral_record(category_name, year)


@_tool
def convert_to_billions_tool(amount: float, unit: str) -> float:
    """Convert an amount expressed in ``unit`` to billions of USD.

    Args:
        amount: Numeric amount to convert.
        unit: Unit in which *amount* is currently expressed – accepts
            ``"million"`` or ``"billion"`` (case-insensitive).

    Returns:
        float: Equivalent value expressed in **billions** of USD.
    """

    return convert_to_billions(amount, unit)


@_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute percent change from *old_value* to *new_value* (1-dec. place).

    Args:
        new_value: The later or reference value.
        old_value: The earlier or base value.

    Returns:
        float: Percentage change rounded to one decimal place.
    """

    return calculate_percent_change(new_value, old_value)


@_tool
def get_random_financial_fact_tool() -> str:
    """Return a random (probably irrelevant) financial fun fact.

    Returns:
        str: A fun fact related to finance or financial history.
    """

    return get_random_financial_fact()


# List of tools that the agent can call -------------------------------------------------
_TOOL_SET = [
    list_all_collateral_categories_tool,
    get_primary_collateral_category_tool,
    fetch_collateral_record_tool,
    convert_to_billions_tool,
    calculate_percent_change_tool,
    get_random_financial_fact_tool,
]


# ----------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ----------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our tool set.

    Args:
        model_name: Chat-model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key: Secret key for the model provider (if required).
        api_base: Optional custom base URL for the model API.

    Returns:
        ToolCallingAgent: Configured agent instance ready to run.
    """

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_SET,
        model=llm,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ----------------------------------------------------------------------------
# Main CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional override for the model API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()