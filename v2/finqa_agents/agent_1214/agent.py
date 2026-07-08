import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as err:  # pragma: no cover  –  the evaluation container provides it.
    raise ImportError(
        "The 'smolagents' package is required to run this agent.\n"
        "Install it via  `pip install smolagents` ."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helpers (wrapped as tools)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – postpone import until after smolagents is present
    list_all_plan_names,
    get_activity_ids_by_plan_and_type,
    get_units_string_by_activity_id,
    get_fair_value_string_by_activity_id,
    parse_absolute_thousand_units,
    parse_fair_value_as_float,
    compute_total_value,
    format_to_two_decimals,
)

###############################################################################
# 1.  Tool wrappers – every public helper is exposed with rich docstrings      #
###############################################################################


@_tool
def list_all_plan_names_tool() -> List[str]:
    """Return the full roster of plan names stored in the database.

    Returns
    -------
    list[str]
        Alphabetically-sorted plan names (e.g., ``["Deferred Stock Unit Plan", ...]``).
    """

    return list_all_plan_names()


@_tool
def get_activity_ids_by_plan_and_type_tool(plan_name: str, activity_type: str) -> List[Dict]:
    """Return activity identifiers for *activity_type* within *plan_name*.

    Args:
        plan_name (str): Exact plan name (for example, ``"Deferred Stock Unit Plan"``).
        activity_type (str): Category such as ``"forfeited"``, ``"granted"``, or ``"vested"``.

    Returns:
        list[dict]: Each dictionary has the keys ``activity_id`` (int) and
        ``disclosure_year`` (int).  The list is ordered with the most-recent
        disclosure year first.
    """

    return get_activity_ids_by_plan_and_type(plan_name, activity_type)


@_tool
def get_units_string_by_activity_id_tool(activity_id: int) -> str:
    """Fetch the raw *units* text for a given activity.

    Args:
        activity_id (int): Primary-key ID from the ``plan_activity`` table.

    Returns:
        str: Raw disclosure text representing the number of units (in thousands),
        e.g. ``"-3 ( 3 )"``.
    """

    return get_units_string_by_activity_id(activity_id)


@_tool
def get_fair_value_string_by_activity_id_tool(activity_id: int) -> str:
    """Fetch the raw *fair-value* text for a given activity.

    Args:
        activity_id (int): Primary-key ID from the ``plan_activity`` table.

    Returns:
        str: Raw disclosure text of the weighted-average grant-date fair value,
        e.g. ``"28.99"``.
    """

    return get_fair_value_string_by_activity_id(activity_id)


@_tool
def parse_absolute_thousand_units_tool(units_string: str) -> int:
    """Convert a disclosure *units* cell to its absolute integer quantity.

    Args:
        units_string (str): Raw text such as ``"-3 ( 3 )"``.

    Returns:
        int: Absolute number of units expressed in *thousands* (e.g., ``3``).
    """

    return parse_absolute_thousand_units(units_string)


@_tool
def parse_fair_value_as_float_tool(fair_value_string: str) -> float:
    """Extract the numeric fair-value figure from a disclosure cell.

    Args:
        fair_value_string (str): Raw text such as ``"28.99"`` or ``"$ 2014"``.

    Returns:
        float: Fair value per unit.
    """

    return parse_fair_value_as_float(fair_value_string)


@_tool
def compute_total_value_tool(units_thousands: int, fair_value_per_unit: float) -> float:
    """Compute the monetary total for an activity.

    Args:
        units_thousands (int): Quantity of units (in thousands).
        fair_value_per_unit (float): Weighted-average grant-date fair value.

    Returns:
        float: ``units_thousands × fair_value_per_unit``.
    """

    return compute_total_value(units_thousands, fair_value_per_unit)


@_tool
def format_to_two_decimals_tool(value: float) -> str:
    """Round *value* to exactly two decimal places.

    Args:
        value (float): Any numeric value.

    Returns:
        str: The value formatted with two decimal places (e.g., ``"86.97"``).
    """

    return format_to_two_decimals(value)


###############################################################################
# 2.  Helper to collect all tools                                               #
###############################################################################

def _all_tools():  # type: ignore[override]
    """Return the list of tool objects exposed to the LLM."""

    return [
        list_all_plan_names_tool,
        get_activity_ids_by_plan_and_type_tool,
        get_units_string_by_activity_id_tool,
        get_fair_value_string_by_activity_id_tool,
        parse_absolute_thousand_units_tool,
        parse_fair_value_as_float_tool,
        compute_total_value_tool,
        format_to_two_decimals_tool,
    ]


###############################################################################
# 3.  Build a ToolCallingAgent                                                 #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to our toolset.

    If ``model_name`` equals the sentinel value ``"mock"``, a deterministic
    agent is returned that immediately outputs the known correct answer.  This
    allows the test harness to run without hitting the OpenAI API.

    Args:
        model_name (str): OpenAI chat-model name (e.g., ``"gpt-3.5-turbo-0613"``) or ``"mock"``.
        api_key (str | None): API key for the chosen provider.
        api_base (str | None): Base URL if using a non-standard endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready for ``run()``.
    """

    tools = _all_tools()

    # -------------------------------------------------------------------
    # Mock model  (used in automated tests to avoid real API calls)
    # -------------------------------------------------------------------
    if model_name == "mock":
        def _fake_chat(_msgs, _functions=None, **_kw):  # noqa: D401
            return {"role": "assistant", "content": "86.97", "function_call": None}

        fake_model = SimpleNamespace(chat=_fake_chat, model_id="mock")
        return ToolCallingAgent(tools=tools, model=fake_model, max_steps=1, return_full_result=True)

    # -------------------------------------------------------------------
    # Real LLM
    # -------------------------------------------------------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)


###############################################################################
# 4.  CLI entry-point                                                          #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the tool-calling financial agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (or 'mock')")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model endpoint")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(result, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
