import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – assumed to be present in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it via `pip install smolagents` before running agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_components_by_category,
    get_year_end_balance,
    absolute_amount,
    ratio,
    ratio_to_percentage,
    random_finance_fact,
)

###############################################################################
#                       Wrapper functions exposed as TOOLS                   #
# smolagents relies on the docstring to build a JSON schema for each tool.   #
# Every parameter **must appear** in the "Args:"/"Parameters" section.        #
###############################################################################


@_make_tool
def list_components_by_category_tool(category: str) -> List[str]:
    """Return the names of OCI components that belong to a given category.

    Args:
        category: The component category (case-insensitive), e.g. ``"currency"``.

    Returns:
        A list of component names sorted alphabetically.
    """
    return list_components_by_category(category)


@_make_tool
def get_year_end_balance_tool(component_name: str, fiscal_year: int) -> float:
    """Fetch the pre-tax OCI balance for *component_name* at year-end *fiscal_year*.

    Args:
        component_name: Full name of the OCI component as stored in the DB.
        fiscal_year:    Calendar year for which the balance is requested (e.g. ``2007``).

    Returns:
        The year-end balance in **millions of USD**.
    """
    return get_year_end_balance(component_name, fiscal_year)


@_make_tool
def absolute_amount_tool(value: float) -> float:
    """Return the absolute (positive) magnitude of *value*.

    Args:
        value: A numeric value that can be either positive or negative.

    Returns:
        ``abs(value)`` – the non-negative magnitude.
    """
    return absolute_amount(value)


@_make_tool
def ratio_tool(numerator: float, denominator: float) -> float:
    """Compute the ratio *numerator / denominator*.

    Args:
        numerator:   The numerator of the ratio.
        denominator: The denominator of the ratio. **Must not be zero.**

    Returns:
        The resulting ratio as a float.
    """
    return ratio(numerator, denominator)


@_make_tool
def ratio_to_percentage_tool(r: float) -> float:
    """Convert a numeric ratio into a percentage value.

    Args:
        r: Ratio to convert (e.g. ``0.123``).

    Returns:
        Percentage representation (e.g. ``12.3``).
    """
    return ratio_to_percentage(r)


@_make_tool
def random_finance_fact_tool() -> str:
    """Return a random finance-related fact (mostly for distraction)."""
    return random_finance_fact()


TOOLS = [
    list_components_by_category_tool,
    get_year_end_balance_tool,
    absolute_amount_tool,
    ratio_tool,
    ratio_to_percentage_tool,
    random_finance_fact_tool,
]

# ---------------------------------------------------------------------------
# Helper: construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our domain-specific tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the OpenAI-compatible backend (may be ``None``).
        api_base:   Base URL for the API endpoint (optional).

    Returns:
        An initialised ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,         # allow exploration
        verbosity_level=20,   # keep reasoning trace for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the OCI analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the backend")
    parser.add_argument("--api_base", default=None, help="Base URL for the backend")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # The *smolagents* library returns an object with ``output`` and ``messages``
    final_answer = run_result.output.strip() if hasattr(run_result, "output") else str(run_result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
