import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (import from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_transaction_types,
    get_transaction_type_id,
    get_year_id,
    get_transaction_units_by_id,
    calculate_percentage,
    get_total_compensation_expense,
    get_fair_value_of_grants,
)

###############################################################################
# Wrap each low-level helper in a @tool so the agent can call it               #
###############################################################################


@_make_tool
def list_available_transaction_types_tool() -> List[str]:
    """Return all recognised transaction-type names (e.g. ``'granted'``).

    Returns:
        A list of human-readable transaction-type names sorted alphabetically.
    """
    return list_available_transaction_types()


@_make_tool
def get_transaction_type_id_tool(name: str) -> int:
    """Translate a transaction-type *name* into its internal identifier.

    Args:
        name: Human-readable transaction-type (e.g. ``'cancelled'``).

    Returns:
        Primary-key integer for the given transaction-type.
    """
    return get_transaction_type_id(name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal identifier for a given calendar *year*.

    Args:
        year: Four-digit calendar year (e.g. ``2013``).

    Returns:
        Primary-key integer from the ``years`` table corresponding to *year*.
    """
    return get_year_id(year)


@_make_tool
def get_transaction_units_by_id_tool(year: int, transaction_type_id: int) -> int:
    """Fetch the *units* figure for a particular (year, transaction-type).

    Args:
        year: Calendar year of interest (e.g. ``2013``).
        transaction_type_id: Primary-key of a record in ``transaction_types``.

    Returns:
        Number of units associated with the supplied parameters.
    """
    return get_transaction_units_by_id(year, transaction_type_id)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, precision: int = 2) -> str:
    """Compute ``part / whole`` expressed as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        precision: Decimal places for formatting (default ``2``).

    Returns:
        Percentage formatted with *precision* decimal places followed by '%'.
    """
    return calculate_percentage(part, whole, precision)


# --------------------------- Distractor helpers -----------------------------


@_make_tool
def get_total_compensation_expense_tool(year: int) -> int:
    """Return the total compensation expense figure (noise).

    Args:
        year: Fiscal year for which to retrieve the expense.

    Returns:
        Total compensation expense (synthetic, integer units).
    """
    return get_total_compensation_expense(year)


@_make_tool
def get_fair_value_of_grants_tool(year: int) -> int:
    """Return the aggregate fair value of grants for *year* (noise).

    Args:
        year: Fiscal year of interest.

    Returns:
        Synthetic fair-value figure (integer units).
    """
    return get_fair_value_of_grants(year)

###############################################################################
# Helper to instantiate the ToolCallingAgent                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired up with all declared tools.

    Args:
        model_name: Chat-model identifier understood by `OpenAIModel`.
        api_key: Optional OpenAI API key (falls back to env var if ``None``).
        api_base: Optional non-default API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance ready for `.run()`.
    """

    tools = [
        list_available_transaction_types_tool,
        get_transaction_type_id_tool,
        get_year_id_tool,
        get_transaction_units_by_id_tool,
        calculate_percentage_tool,
        # distractors
        get_total_compensation_expense_tool,
        get_fair_value_of_grants_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the restricted-stock question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run (reasoning + tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (passed through to OpenAI API)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – will also read OPENAI_API_KEY env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    prompt_text = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(prompt_text)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
