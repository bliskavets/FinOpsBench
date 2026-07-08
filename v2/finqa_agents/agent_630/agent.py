import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool  # decorator to wrap functions
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – test harness installs smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-layer functions coming from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_adjustment_types,
    search_adjustment_types,
    get_adjustment_amount,
    compute_percent_change,
    get_subsidiary_capital_surplus,
    compute_difference,
)

###############################################################################
# Thin wrappers around domain functions.  Each wrapper is decorated with
# @tool so that smolagents can build a JSON schema from the docstring.  Every
# parameter appearing in the signature **must** be documented in the Args: 
# section, otherwise schema generation fails (the root-cause of the traceback
# we are fixing now).
###############################################################################

@_tool
def list_all_adjustment_types_tool() -> List[str]:
    """Return the full list of *adjustment-type* names in the database.

    This helper offers a quick overview of what kinds of statutory or
    accounting adjustments are stored.  It takes **no arguments**.

    Returns:
        A list of adjustment-type names (strings) ordered alphabetically.
    """
    return list_all_adjustment_types()


@_tool
def search_adjustment_types_tool(keyword: str) -> List[str]:
    """Find adjustment-type names that contain a given keyword.

    Args:
        keyword: Sub-string (case-insensitive) to match within adjustment-type
                  names.  Example: "a&e".

    Returns:
        A list of matching adjustment-type names (could be empty).
    """
    return search_adjustment_types(keyword)


@_tool
def get_adjustment_amount_tool(year: int, adjustment_type_name: str) -> float:
    """Fetch the *amount* (in millions of USD) recorded for an adjustment.

    Args:
        year: Calendar year for which the amount is requested (e.g., 2009).
        adjustment_type_name: Exact adjustment-type name as stored in the DB
                              (e.g., "A&E liabilities discount").

    Returns:
        The numeric amount (float, millions of USD) associated with the
        provided (year, adjustment-type) pair.
    """
    return get_adjustment_amount(year, adjustment_type_name)


@_tool
def compute_percent_change_tool(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value (denominator in the percent-change formula).
        new_value: Comparative value (numerator component).
        precision: Number of decimal places to include in the formatted output
                   string.  Defaults to **1**.

    Returns:
        A human-readable percentage string, e.g. "1.9%".
    """
    return compute_percent_change(old_value, new_value, precision)


@_tool
def get_subsidiary_capital_surplus_tool(region_name: str, year: int) -> float:
    """Return statutory capital & surplus for a subsidiary *region* and *year*.

    Args:
        region_name: Name of the subsidiary region (e.g., "Bermuda").
        year: Calendar year (e.g., 2008).

    Returns:
        Capital and surplus amount expressed in millions of USD.
    """
    return get_subsidiary_capital_surplus(region_name, year)


@_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Simple arithmetic helper returning *value_b – value_a*.

    Args:
        value_a: The first numeric value.
        value_b: The second numeric value.

    Returns:
        The difference (value_b minus value_a) as a float.
    """
    return compute_difference(value_a, value_b)

###############################################################################
# Factory helper to build the ToolCallingAgent wired to all wrappers above
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Identifier of the chat-model (OpenAI compatible).
        api_key:    API key for the model provider.  If *None*, smolagents will
                     rely on the usual environment variable (e.g., OPENAI_API_KEY).
        api_base:   Optional alternate base URL for the API.

    Returns:
        A fully configured ToolCallingAgent ready to run.
    """

    tool_objects = [
        list_all_adjustment_types_tool,
        search_adjustment_types_tool,
        get_adjustment_amount_tool,
        compute_percent_change_tool,
        get_subsidiary_capital_surplus_tool,
        compute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point – compatible with the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 (imperative style is intentional)
    parser = argparse.ArgumentParser(
        description="Run the financial-analysis agent with tool access."
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file."
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written."
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's full reasoning / tool-call log will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
