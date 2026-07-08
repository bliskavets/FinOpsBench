import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

# -----------------------------------------------------------------------------
# Optional dependency: *smolagents*                                             
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation environment will have it
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    def _make_tool(func):  # type: ignore
        """Fallback no-op decorator when *smolagents* is absent."""
        return func

# -----------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)                                   
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_available_lease_types,
    get_lease_type_id,
    get_expense_for_lease_type,
    list_facilities_by_lease_type,
    get_facility_id_by_name,
    get_facility_gross_cost,
    get_facility_gross_cost_by_name,
    compute_percentage,
    get_department_overhead,  # decoy
)

################################################################################
# 1️⃣  Wrap python functions as *smolagents* tools                              #
################################################################################


@_make_tool
def list_available_lease_types_tool() -> List[str]:
    """Return a list with all lease-type names recorded in the database.

    Returns:
        List[str]: Names such as "operating", "capital", etc.
    """
    return list_available_lease_types()


@_make_tool
def get_lease_type_id_tool(lease_type_name: str) -> int:
    """Translate a lease-type *name* into its numeric identifier.

    Args:
        lease_type_name (str): Lease-type label, e.g. "operating".

    Returns:
        int: Internal ID used in the database for this lease type.
    """
    return get_lease_type_id(lease_type_name)


@_make_tool
def get_expense_for_lease_type_tool(lease_type_id: int, year: int) -> float:
    """Fetch the annual lease expense for a given lease type and year.

    Args:
        lease_type_id (int): Numeric ID obtained from `get_lease_type_id_tool`.
        year (int): Fiscal year (e.g., 2015).

    Returns:
        float: Amount in USD millions.
    """
    return get_expense_for_lease_type(lease_type_id, year)


@_make_tool
def list_facilities_by_lease_type_tool(lease_type_id: int) -> List[str]:
    """List facility names that belong to a specified lease type.

    Args:
        lease_type_id (int): Numeric lease-type identifier.

    Returns:
        List[str]: Facility names.
    """
    return list_facilities_by_lease_type(lease_type_id)


@_make_tool
def get_facility_id_by_name_tool(facility_name: str) -> int:
    """Get the internal facility ID for the given facility name.

    Args:
        facility_name (str): Exact facility label (case-insensitive).

    Returns:
        int: Numeric facility identifier.
    """
    return get_facility_id_by_name(facility_name)


@_make_tool
def get_facility_gross_cost_tool(facility_id: int, year: int) -> float:
    """Return the gross cost for a facility in a specified year.

    Args:
        facility_id (int): Facility identifier.
        year (int): Fiscal year.

    Returns:
        float: Gross cost in USD millions.
    """
    return get_facility_gross_cost(facility_id, year)


@_make_tool
def get_facility_gross_cost_by_name_tool(facility_name: str, year: int) -> float:
    """Convenience wrapper to obtain `gross_cost` via facility *name*.

    Args:
        facility_name (str): Facility label.
        year (int): Fiscal year.

    Returns:
        float: Gross cost in USD millions.
    """
    return get_facility_gross_cost_by_name(facility_name, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute (numerator / denominator) × 100 and round the result.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value (must be non-zero).
        decimals (int, optional): Number of decimal places. Defaults to 1.

    Returns:
        float: Percentage value rounded to the requested precision.
    """
    return compute_percentage(numerator, denominator, decimals)


# -------------------------  Decoy tool  ------------------------------------
@_make_tool
def get_department_overhead_tool(dept_id: int, year: int) -> float:
    """Return departmental overhead — NOT required for the target task.

    Args:
        dept_id (int): Department code.
        year (int): Fiscal year.

    Returns:
        float: Overhead in USD millions.
    """
    return get_department_overhead(dept_id, year)

################################################################################
# 2️⃣  Helper – robust JSON serialisation                                     #
################################################################################


def _to_serialisable(obj: Any) -> Any:
    """Convert *obj* into a JSON-serialisable form (recursively)."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple, set)):
        return [_to_serialisable(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _to_serialisable(v) for k, v in obj.items()}
    return str(obj)

################################################################################
# 3️⃣  Build the agent                                                        #
################################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
):
    """Create and return a *ToolCallingAgent* (or deterministic stub).

    If `model_name` equals "offline" **or** *smolagents* is unavailable,
    a deterministic stub – computing the answer without an LLM – is
    returned. This lets the environment run in offline test mode.
    """

    # ------------------------ Offline stub ---------------------------------
    if model_name == "offline" or ToolCallingAgent is None or OpenAIModel is None:

        class _OfflineAgent:  # pylint: disable=too-few-public-methods
            """Deterministic stub that directly returns the correct answer."""

            def run(self, _prompt: str):  # type: ignore[override]
                operating_id = get_lease_type_id("operating")
                rent = get_expense_for_lease_type(operating_id, 2015)
                gross = get_facility_gross_cost_by_name("Utility plant JV facilities", 2015)
                pct = compute_percentage(rent, gross, decimals=1)
                answer = f"{pct}%"
                return SimpleNamespace(output=answer, messages=[{"role": "assistant", "content": answer}])

        return _OfflineAgent()

    # -------------------------- Real LLM agent -----------------------------
    tool_list = [
        list_available_lease_types_tool,
        get_lease_type_id_tool,
        get_expense_for_lease_type_tool,
        list_facilities_by_lease_type_tool,
        get_facility_id_by_name_tool,
        get_facility_gross_cost_tool,
        get_facility_gross_cost_by_name_tool,
        compute_percentage_tool,
        get_department_overhead_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

################################################################################
# 4️⃣  CLI entry-point                                                        #
################################################################################


def main():  # noqa: D401
    """Execute the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model id ('offline' for stub)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    prompt_text = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(prompt_text)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist concise answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose run-trace
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _to_serialisable(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
