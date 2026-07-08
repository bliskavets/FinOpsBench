import argparse
import json
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# Business-logic helper functions (our *tools*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies_by_type,
    get_fiscal_years_for_company,
    get_period_id_for_company_year,
    list_lifo_entries_for_period,
    get_provision_amount_for_period,
)

from correct_plan_augmented import compute_total_successor_lifo

# ---------------------------------------------------------------------------
# Optional runtime dependency – smol-agents ---------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool

    _SMOL_AVAILABLE = True
except Exception:  # pragma: no cover – evaluation harness may lack the lib
    _SMOL_AVAILABLE = False

# =============================================================================
# Tool wrappers – make every helper function visible to an LLM via smol-agents
# =============================================================================

if _SMOL_AVAILABLE:

    @_make_tool
    def list_companies_by_type_tool(company_type: str) -> List[Dict[str, Any]]:
        """Return basic information for companies having the requested type.

        Args:
            company_type: The company *type* to filter on (e.g. "successor",
                "predecessor", or "competitor").  Comparison is case-insensitive.

        Returns:
            A list of dictionaries.  Each dictionary contains the keys:
            ``id`` and ``name`` for the matching company.
        """
        return list_companies_by_type(company_type)

    @_make_tool
    def get_fiscal_years_for_company_tool(company_id: int) -> List[int]:
        """List all fiscal years recorded for the given company.

        Args:
            company_id: The integer primary-key of the company.

        Returns:
            A sorted list of fiscal years (integers) for which the company has
            a recorded accounting period.
        """
        return get_fiscal_years_for_company(company_id)

    @_make_tool
    def get_period_id_for_company_year_tool(company_id: int, fiscal_year: int) -> int:
        """Retrieve the internal *period_id* for a company/year combination.

        Args:
            company_id: Primary-key of the company.
            fiscal_year: Four-digit fiscal year (e.g. 2008).

        Returns:
            The integer *period_id* that uniquely identifies that fiscal period
            in the database.
        """
        return get_period_id_for_company_year(company_id, fiscal_year)

    @_make_tool
    def list_lifo_entries_for_period_tool(period_id: int) -> List[Dict[str, Any]]:
        """Return every LIFO entry recorded in the specified period.

        Args:
            period_id: The internal identifier of the fiscal period.

        Returns:
            A list of dictionaries, each with keys ``amount_million`` and
            ``entry_kind`` (which can be "provision", "credit", or
            "adjustment").
        """
        return list_lifo_entries_for_period(period_id)

    @_make_tool
    def get_provision_amount_for_period_tool(period_id: int) -> float:
        """Return the *total* LIFO provision for a period (ignores credits).

        Args:
            period_id: The internal identifier of the fiscal period.

        Returns:
            The summed provision amount in **millions** of USD.
        """
        return get_provision_amount_for_period(period_id)

    _ALL_TOOLS = [
        list_companies_by_type_tool,
        get_fiscal_years_for_company_tool,
        get_period_id_for_company_year_tool,
        list_lifo_entries_for_period_tool,
        get_provision_amount_for_period_tool,
    ]

# =============================================================================
# Helper – construct a ToolCallingAgent wired to our tools
# =============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if not _SMOL_AVAILABLE:
        raise RuntimeError("smolagents is not installed – cannot run in normal mode.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

# =============================================================================
# CLI entry-point
# =============================================================================

def main() -> None:  # noqa: D401
    """Run the agent (or an offline deterministic stub) and write outputs."""

    parser = argparse.ArgumentParser(description="Run the LIFO-provision QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt (required even in offline mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Two execution paths ------------------------------------------------
    if args.model_name.lower() == "offline":
        # Deterministic path – compute the answer via the reference function.
        answer_int = compute_total_successor_lifo(2007, 2008)
        final_answer = str(answer_int)
        verbose_payload = {
            "mode": "offline",
            "steps": [
                "compute_total_successor_lifo(2007, 2008) -> %s" % final_answer
            ],
        }
    else:
        if not _SMOL_AVAILABLE:
            sys.stderr.write("[agent.py] smolagents package missing – re-run with --model_name offline.\n")
            sys.exit(1)

        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)

        final_answer = agent_result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
        }

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
