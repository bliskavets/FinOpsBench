import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _smol_tool  # type: ignore
except ImportError:  # pragma: no cover – the evaluation harness may run static analysis only
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _smol_tool = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_share_classes,
    list_dividend_declarations_for_share_class,
    get_dividend_details,
    get_registered_holder_snapshot,
    list_insider_transactions,
    get_average_dividend_in_year,
)

# ---------------------------------------------------------------------------
# Wrap toolbox functions so that *smolagents* can invoke them
# ---------------------------------------------------------------------------
TOOLS: List[Tool] = []

if _smol_tool is not None:

    @_smol_tool
    def search_companies_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401,E501
        """Find companies whose legal name contains a given *keyword* (case-insensitive).

        Args:
            keyword: Arbitrary substring to look for inside a company’s legal name.

        Returns:
            A list of dictionaries (id, ticker, legal_name, sector, country) matching the query.
        """
        return search_companies(keyword)

    @_smol_tool
    def list_share_classes_tool(company_id: int) -> List[Dict[str, Any]]:  # noqa: D401,E501
        """List all share classes issued by the specified company.

        Args:
            company_id: Primary-key identifier of the company whose share classes are requested.

        Returns:
            A list of dictionaries (id, class_symbol, description, total_outstanding).
        """
        return list_share_classes(company_id)

    @_smol_tool
    def list_dividend_declarations_for_share_class_tool(  # noqa: D401,E501
        share_class_id: int, year: int
    ) -> List[Dict[str, Any]]:
        """Return dividend declarations for *share_class_id* that occurred in *year*.

        Args:
            share_class_id: Identifier of the share class (e.g., common stock).
            year: Four-digit calendar year (e.g., 2019).

        Returns:
            List of dictionaries with keys ``id`` and ``declaration_date``.
        """
        return list_dividend_declarations_for_share_class(share_class_id, year)

    @_smol_tool
    def get_dividend_details_tool(dividend_id: int) -> Dict[str, Any]:  # noqa: D401,E501
        """Retrieve granular information about a particular dividend record.

        Args:
            dividend_id: Primary-key identifier of the dividend record.

        Returns:
            Dictionary with keys ``share_class_id, declaration_date, payable_date,``
            ``dividend_per_share, currency``.  Empty dict if the record does not exist.
        """
        details = get_dividend_details(dividend_id)
        return {} if details is None else details

    @_smol_tool
    def get_registered_holder_snapshot_tool(  # noqa: D401,E501
        share_class_id: int, reference_date: str
    ) -> int:
        """Get the number of registered holders on or immediately before *reference_date*.

        Args:
            share_class_id: Identifier of the share class.
            reference_date: ISO date string (YYYY-MM-DD) acting as the cutoff.

        Returns:
            Integer holder count, or ``-1`` if no snapshot is available.
        """
        holders = get_registered_holder_snapshot(share_class_id, reference_date)
        return -1 if holders is None else holders

    # ---------------------- Optional / distractor tools ------------------ #

    @_smol_tool
    def list_insider_transactions_tool(  # noqa: D401,E501
        company_id: int, start_date: str, end_date: str
    ) -> List[Dict[str, Any]]:
        """Return insider trades for *company_id* between *start_date* and *end_date*.

        Args:
            company_id: Company identifier.
            start_date: ISO start date (inclusive).
            end_date: ISO end date (inclusive).

        Returns:
            A chronologically-sorted list of insider transactions.
        """
        return list_insider_transactions(company_id, start_date, end_date)

    @_smol_tool
    def get_average_dividend_in_year_tool(company_id: int, year: int) -> float:  # noqa: D401,E501
        """Compute the company’s average dividend per share in a given calendar year.

        Args:
            company_id: Identifier of the company.
            year: Four-digit year.

        Returns:
            Floating-point average dividend per share. ``NaN`` when no data is available.
        """
        avg = get_average_dividend_in_year(company_id, year)
        return float("nan") if avg is None else avg

    TOOLS = [
        search_companies_tool,
        list_share_classes_tool,
        list_dividend_declarations_for_share_class_tool,
        get_dividend_details_tool,
        get_registered_holder_snapshot_tool,
        list_insider_transactions_tool,
        get_average_dividend_in_year_tool,
    ]

# ---------------------------------------------------------------------------
# Deterministic (agent-less) solver – used for offline *noop* mode
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_potential_cash_payment, format_answer as _fmt

def _run_noop_mode() -> str:
    """Return the correct answer without invoking an LLM (pure Python logic)."""
    return _fmt(compute_potential_cash_payment())

# ---------------------------------------------------------------------------
# Helper to build LLM-backed ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError("smolagents is not installed; cannot build an agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=10, verbosity_level=1, return_full_result=True)

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the dividend-question agent and persist its answer & reasoning."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier; use 'noop' for offline mode")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if using OpenAI-compatible model)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ----------------------------- NOOP path ----------------------------- #
    if args.model_name.lower() == "noop":
        answer = _run_noop_mode()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "noop", "answer": answer}))
        return

    # ------------------------ LLM-driven path --------------------------- #
    system_prompt = Path(args.system_prompt_file).read_text()

    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    try:
        result = agent.run(system_prompt)  # ToolAgentResult from smolagents
        final_answer: str = str(result.output).strip()
        verbose_payload = {
            "answer": final_answer,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
        }
    except Exception as exc:  # noqa: BLE001
        final_answer = "ERROR"
        verbose_payload = {"error": str(exc)}

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
