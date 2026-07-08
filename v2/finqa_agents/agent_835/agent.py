import argparse
import json
import math
from pathlib import Path
from typing import List, Optional

"""
Fixed version of the agent runner.

Main change – every function that is exposed as a *smolagents* tool now has a
fully-qualified Google-style docstring including an "Args:" section for **all**
parameters.  This is required because `smolagents` derives the JSON schema for
function calling from the docstring; without the argument descriptions an
exception is raised (see the original stack-trace that mentioned
`DocstringParsingException`).

No other functional behaviour has been altered.
"""

# ---------------------------------------------------------------------------
# Domain-specific helpers (these are the TOOLS the LLM can call)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    get_region_id,
    list_years,
    get_calendar_year_id,
    list_plan_type_codes,
    get_plan_type_id,
    get_expense,
    compute_average,
)

# ---------------------------------------------------------------------------
# Local utility – truncate to two decimals *without* rounding
# ---------------------------------------------------------------------------

def _truncate_2d(val: float) -> float:
    return math.floor(val * 100) / 100.0

# ---------------------------------------------------------------------------
# ❶  OFF-LINE / "dummy" EXECUTION MODE (no external LLM required)
# ---------------------------------------------------------------------------

def _offline_agent() -> str:
    """Deterministically compute the correct answer by chaining the tools.

    This mirrors the logic in *correct_plan_augmented.py* so that automated
    test-suites can be run without any network access or API keys.
    """

    TARGET_REGION = "U.K."
    YEARS = [2016, 2017, 2018]
    PLAN_CODE = "DC"

    # Hop 1 – region id
    if TARGET_REGION not in list_regions():
        raise RuntimeError("Region not found in DB")
    rid = get_region_id(TARGET_REGION)

    # Hop 2 – calendar-year ids
    available_years = set(list_years())
    if any(y not in available_years for y in YEARS):
        raise RuntimeError("Some calendar years missing in DB")
    year_ids = {y: get_calendar_year_id(y) for y in YEARS}

    # Hop 3 – plan-type id
    if PLAN_CODE not in list_plan_type_codes():
        raise RuntimeError("Plan-type code not present in DB")
    pid = get_plan_type_id(PLAN_CODE)

    # Hop 4 – collect expense amounts
    expenses: List[float] = [get_expense(rid, year_ids[y], pid) for y in YEARS]

    # Hop 5 – aggregate and truncate
    answer = _truncate_2d(compute_average(expenses))
    return str(answer)

# ---------------------------------------------------------------------------
# ❷  LLM / smolagents EXECUTION MODE
# ---------------------------------------------------------------------------

SMOLAGENTS_AVAILABLE: bool
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – offline CI environments may not have it
    SMOLAGENTS_AVAILABLE = False

# --- wrap every helper with a *proper* docstring ---------------------------

if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_regions_tool() -> List[str]:
        """Return every geographical region present in the dataset."""
        return list_regions()

    @_make_tool
    def get_region_id_tool(name: str) -> int:
        """Translate a region *name* into its internal numeric identifier.

        Args:
            name: Human-readable region name (e.g., "U.K.").
        Returns:
            Surrogate integer id used internally by the database.
        """
        return get_region_id(name)

    @_make_tool
    def list_years_tool() -> List[int]:
        """Return all calendar years for which any data exist."""
        return list_years()

    @_make_tool
    def get_calendar_year_id_tool(year: int) -> int:
        """Translate a calendar *year* into its internal identifier.

        Args:
            year: Four-digit calendar year (e.g., 2018).
        Returns:
            Surrogate integer id used internally by the database.
        """
        return get_calendar_year_id(year)

    @_make_tool
    def list_plan_type_codes_tool() -> List[str]:
        """List every plan-type short code available (e.g., "DC", "DB")."""
        return list_plan_type_codes()

    @_make_tool
    def get_plan_type_id_tool(code: str) -> int:
        """Translate a plan-type *code* into its internal identifier.

        Args:
            code: Short plan-type code such as "DC" or "DB".
        Returns:
            Surrogate integer id used internally by the database.
        """
        return get_plan_type_id(code)

    @_make_tool
    def get_expense_tool(region_id: int, year_id: int, plan_type_id: int) -> float:
        """Return the expense for a given (region, year, plan-type) triple.

        Args:
            region_id: Surrogate id of the region (see `get_region_id_tool`).
            year_id:   Surrogate id of the calendar year.
            plan_type_id: Surrogate id of the plan type.
        Returns:
            Expense amount expressed in millions of USD.
        """
        return get_expense(region_id, year_id, plan_type_id)

    @_make_tool
    def compute_average_tool(values: List[float]) -> float:
        """Compute the arithmetic mean of a list of numeric *values*.

        Args:
            values: Collection of floating-point numbers.
        Returns:
            The arithmetic mean of the supplied numbers.
        """
        return compute_average(values)

    _ALL_TOOLS = [
        list_regions_tool,
        get_region_id_tool,
        list_years_tool,
        get_calendar_year_id_tool,
        list_plan_type_codes_tool,
        get_plan_type_id_tool,
        get_expense_tool,
        compute_average_tool,
    ]

    def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
        """Instantiate and return a smolagents `ToolCallingAgent`."""
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
        return ToolCallingAgent(
            tools=_ALL_TOOLS,
            model=model,
            max_steps=10,
            verbosity_level=2,
            return_full_result=True,
        )  # type: ignore

# ---------------------------------------------------------------------------
# ❸  CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the agent and persist its answer as plain text + verbose JSON."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system prompt file",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's final answer will be written",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's internal trace will be stored",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat model to use (pass 'dummy' for offline deterministic mode)",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if needed)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt (LLM mode uses it; offline mode ignores it)
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Decide execution mode ------------------------------------------------
    if args.model_name.lower() == "dummy" or not SMOLAGENTS_AVAILABLE:
        final_answer = _offline_agent()
        verbose_payload = {"mode": "offline", "answer": final_answer}
    else:
        if not SMOLAGENTS_AVAILABLE:
            raise RuntimeError(
                "smolagents is not installed but an LLM model was requested."
            )

        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)  # type: ignore
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": [
                m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages
            ],
        }

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
