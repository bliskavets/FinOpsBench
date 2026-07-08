import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents import – we gracefully degrade if the lib is unavailable.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _smol_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – smolagents might not be present
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from our augmented toolkit.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_report_types,
    list_years,
    get_annual_report_id,
    get_balance_sheet_amount,
    calculate_percentage_change,
    # decoys
    list_quarterly_report_ids,
    get_income_statement_amount,
)

# ---------------------------------------------------------------------------
# smolagents Tool wrappers – each with a fully-specified docstring so that
# smolagents can derive the JSON schema.  ⚠️  DO NOT REMOVE PARAM SECTIONS!
# ---------------------------------------------------------------------------
_TOOL_OBJS = []
if _SMOLAGENTS_AVAILABLE:

    @_smol_tool
    def list_report_types_tool() -> list:
        """Return the distinct report types available in the database.

        Returns:
            A list of strings such as ``["annual", "quarter_Q4", ...]``.
        """
        return list_report_types()

    @_smol_tool
    def list_years_tool(report_type: str = "annual") -> list:
        """List the years for which *report_type* filings exist.

        Args:
            report_type: The kind of report (e.g. ``"annual"``).

        Returns:
            A sorted list of integer years, such as ``[2008, 2009, 2010]``.
        """
        return list_years(report_type)

    @_smol_tool
    def get_annual_report_id_tool(year: int) -> int:
        """Fetch the internal ``report_id`` for the *annual* report of *year*.

        Args:
            year: Four-digit fiscal year (e.g. ``2009``).

        Returns:
            The integer ``report_id`` identifying the annual report.
        """
        return get_annual_report_id(year)

    @_smol_tool
    def get_balance_sheet_amount_tool(report_id: int, item_name: str) -> int:
        """Retrieve the dollar amount for a balance-sheet line item.

        Args:
            report_id: The ID of the report containing the balance sheet.
            item_name: The line-item name (e.g. ``"redeemable_noncontrolling_interests"``).

        Returns:
            The amount in whole U.S. dollars.
        """
        return get_balance_sheet_amount(report_id, item_name)

    @_smol_tool
    def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
        """Compute the percentage change from *old_value* to *new_value*.

        Args:
            old_value: The starting numeric value.
            new_value: The ending numeric value.

        Returns:
            The percentage difference as a float; e.g. ``6.3`` for 6.3 %.
        """
        return calculate_percentage_change(old_value, new_value)

    # ------------------------------ Decoy tools ---------------------------
    @_smol_tool
    def list_quarterly_report_ids_tool(year: int) -> list:
        """Return the ``report_id`` values for all quarterly reports of *year*.

        Args:
            year: Four-digit fiscal year.

        Returns:
            A list of integer ``report_id`` values.  This tool is **not** needed to
            solve the target task; it exists purely as a distraction.
        """
        return list_quarterly_report_ids(year)

    @_smol_tool
    def get_income_statement_amount_tool(report_id: int, item_name: str) -> int:
        """Fetch an income-statement figure (decoy helper).

        Args:
            report_id: Report identifier.
            item_name: Income-statement line item (e.g. ``"revenue"``).

        Returns:
            The requested amount in U.S. dollars.
        """
        return get_income_statement_amount(report_id, item_name)

    _TOOL_OBJS = [
        list_report_types_tool,
        list_years_tool,
        get_annual_report_id_tool,
        get_balance_sheet_amount_tool,
        calculate_percentage_change_tool,
        # decoys
        list_quarterly_report_ids_tool,
        get_income_statement_amount_tool,
    ]

# ---------------------------------------------------------------------------
# Offline deterministic path – mirrors correct_plan_augmented.py so that the
# script can run without an API key or without smolagents installed.
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    if "annual" not in list_report_types():
        raise RuntimeError("annual reports missing in DB – corrupted test setup")

    for yr in (2008, 2009):
        if yr not in list_years("annual"):
            raise RuntimeError(f"annual report for {yr} missing – corrupted test setup")

    rid_2008 = get_annual_report_id(2008)
    rid_2009 = get_annual_report_id(2009)

    bal_2008 = get_balance_sheet_amount(rid_2008, "redeemable_noncontrolling_interests")
    bal_2009 = get_balance_sheet_amount(rid_2009, "redeemable_noncontrolling_interests")

    pct = calculate_percentage_change(bal_2008, bal_2009)
    return f"{pct:.1f}%"

# ---------------------------------------------------------------------------
# Helper for constructing a ToolCallingAgent when online mode is desired.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents library not available in this environment")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_TOOL_OBJS,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RNCI percentage-change agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to capture the agent's detailed result / reasoning",
    )
    args = parser.parse_args()

    system_prompt: str = Path(args.system_prompt_file).read_text()

    # Decide between deterministic path and LLM + tools.
    USE_OFFLINE = (not _SMOLAGENTS_AVAILABLE) or (args.api_key in (None, ""))

    if USE_OFFLINE:
        answer = _deterministic_answer()
        verbose_payload: Dict[str, Any] = {"mode": "offline_deterministic", "answer": answer}
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer = str(agent_result.output).strip()
        # Convert agent_result into a JSON-serialisable structure
        verbose_payload = {
            "mode": "llm",
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
            "final_output": answer,
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
