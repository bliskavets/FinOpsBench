import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation environment should have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with:\n    pip install smolagents\n"
        + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_fiscal_year_id,
    list_assumptions_in_category,
    get_assumption_id,
    get_assumption_value,
    compute_percentage_change,
    floor_to_two_decimals,
    # --- Distractors -------------------------------------------------------
    get_macro_indicator,
    list_employee_groups,
)

###############################################################################
# Utility – A *single* decorator instance per helper keeps the code concise   #
###############################################################################


@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years stored in the database (sorted).

    Returns:
        List[int]: A list of fiscal years, e.g. ``[2010, 2011, 2012, ...]``.
    """

    return list_fiscal_years()


@_tool
def get_fiscal_year_id_tool(fiscal_year: int) -> int:
    """Translate a public fiscal year into its internal primary-key ID.

    Args:
        fiscal_year (int): The calendar / fiscal year, e.g. ``2012``.

    Returns:
        int: The internal identifier used inside the database for that year.
    """

    return get_fiscal_year_id(fiscal_year)


@_tool
def list_assumptions_in_category_tool(category_name: str) -> List[str]:
    """List all assumption names that belong to a given category.

    Args:
        category_name (str): Category label such as ``"option_pricing"``.

    Returns:
        List[str]: Sorted list of assumption names in that category.
    """

    return list_assumptions_in_category(category_name)


@_tool
def get_assumption_id_tool(assumption_name: str) -> int:
    """Convert an assumption's textual name into its internal ID.

    Args:
        assumption_name (str): For example ``"expected_volatility"``.

    Returns:
        int: The internal ID of the requested assumption.
    """

    return get_assumption_id(assumption_name)


@_tool
def get_assumption_value_tool(year_id: int, assumption_id: int) -> float:
    """Retrieve the numeric value for a given *(year, assumption)* pair.

    Args:
        year_id (int): Internal ID for the fiscal year (see
            :pyfunc:`get_fiscal_year_id_tool`).
        assumption_id (int): Internal ID for the assumption (see
            :pyfunc:`get_assumption_id_tool`).

    Returns:
        float: The numeric value stored in the database.
    """

    return get_assumption_value(year_id, assumption_id)


@_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): New / comparison value.

    Returns:
        float: ``((new_value - old_value) / old_value) * 100``.
    """

    return compute_percentage_change(old_value, new_value)


@_tool
def floor_to_two_decimals_tool(value: float) -> float:
    """Truncate (*floor*) a floating-point number to two decimals.

    Args:
        value (float): Raw numeric value.

    Returns:
        float: The value floored to two decimal places (e.g. ``3.957 → 3.95``).
    """

    return floor_to_two_decimals(value)

# ---------------------------------------------------------------------------
# Distractor / non-essential tools – included to increase branching factor
# ---------------------------------------------------------------------------

@_tool
def get_macro_indicator_tool(year: int, indicator_name: str) -> float:
    """Fetch a macro-economic indicator (mostly irrelevant here).

    Args:
        year (int): Fiscal / calendar year.
        indicator_name (str): Name of the indicator, e.g. ``"GDP_Growth"``.

    Returns:
        float: Numeric value of the requested macro indicator.
    """

    return get_macro_indicator(year, indicator_name)


@_tool
def list_employee_groups_tool() -> List[str]:
    """Return the names of employee groups (distractor).

    Returns:
        List[str]: e.g. ``["Executive", "Management", "Staff"]``.
    """

    return list_employee_groups()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name (str): Name / ID of the chat model (e.g. ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): OpenAI API key (or compatible).
        api_base (Optional[str]): Alternative API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent wired with our toolset.
    """

    tool_objects: List[Tool] = [
        list_fiscal_years_tool,
        get_fiscal_year_id_tool,
        list_assumptions_in_category_tool,
        get_assumption_id_tool,
        get_assumption_value_tool,
        compute_percentage_change_tool,
        floor_to_two_decimals_tool,
        # ---- Distractors --------------------------------------------------
        get_macro_indicator_tool,
        list_employee_groups_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # ample slack – optimal plan needs ~6 steps
        verbosity_level=20,    # include reasoning & tool traces
        return_full_result=True,
    )
    return agent


###############################################################################
# Main – CLI entry-point                                                      #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent on the supplied system prompt and save its output."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI / compatible API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
        "tool_calls": getattr(agent_result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
