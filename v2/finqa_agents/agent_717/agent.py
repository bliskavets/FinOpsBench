import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Domain-specific logic lives in *tools_augmented.py* – we just wrap the
# functions here so that *smolagents* can build JSON-schemas from their
# doc-strings.  The previous crash happened because the doc-strings missed
# per-parameter descriptions.  We therefore use the exact **Google-style**
# layout ("Args:") that *smolagents* expects.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_change_sources_by_event,
    get_latest_projected_impact_range,
    get_tax_benefit_balance,
    total_hardware_purchases,  # decoy
    get_vendor_contact,        # decoy
)

# Guarded import – evaluation environment provides *smolagents*.
try:
    from smolagents.tools import tool as _make_tool               # type: ignore
    from smolagents import ToolCallingAgent                       # type: ignore
    from smolagents.models import OpenAIModel                     # type: ignore
except ImportError:  # pragma: no cover – unit-tests may not install smolagents
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

###############################################################################
# 1. Deterministic fall-back (used when --model_name mock)
###############################################################################

def _deterministic_answer() -> str:
    """Return the correct numeric answer *without* an LLM (for CI tests)."""
    balance = get_tax_benefit_balance("2011-06-30")

    irs_sources = list_change_sources_by_event("IRS")
    chosen_id = next(
        (src["id"] for src in irs_sources if "2011-06-30" in src["description"]),
        irs_sources[0]["id"],
    )
    low, high = get_latest_projected_impact_range(chosen_id)
    return str(balance - max(low, high))

###############################################################################
# 2. Tool wrappers with fully-specified doc-strings
###############################################################################

if _make_tool is not None:

    @_make_tool
    def list_change_sources_by_event_tool(event_type: str) -> List[Dict[str, Any]]:
        """List all change-sources of a given event type.

        Args:
            event_type: Category to filter on (e.g. "IRS", "Audit").

        Returns:
            A list of dictionaries.  Each dictionary contains:
                • ``id`` – primary-key integer.
                • ``description`` – textual description.
        """
        return list_change_sources_by_event(event_type)

    @_make_tool
    def get_latest_projected_impact_range_tool(source_id: int) -> Tuple[int, int]:
        """Return the latest projected (low, high) reduction for a source.

        Args:
            source_id: Primary key obtained from ``change_sources.id``.

        Returns:
            Tuple ``(low, high)`` – projected reductions in whole USD.
        """
        return get_latest_projected_impact_range(source_id)

    @_make_tool
    def get_tax_benefit_balance_tool(as_of_date: str) -> int:
        """Fetch the unrecognised tax-benefit balance for a specific date.

        Args:
            as_of_date: ISO date string (``YYYY-MM-DD``, e.g. "2011-06-30").

        Returns:
            Balance in whole USD.
        """
        return get_tax_benefit_balance(as_of_date)

    # ----------------------------  Decoys  ---------------------------- #

    @_make_tool
    def total_hardware_purchases_tool(year: int) -> float:
        """Return total hardware-purchase spend for a calendar year (decoy).

        Args:
            year: Four-digit calendar year.

        Returns:
            Spend in USD (float).
        """
        return total_hardware_purchases(year)

    @_make_tool
    def get_vendor_contact_tool(name_substring: str) -> List[Dict[str, Any]]:
        """Look up vendor contacts containing a substring (decoy).

        Args:
            name_substring: Case-insensitive substring to match.

        Returns:
            List of dictionaries with keys ``name, email, phone, is_preferred``.
        """
        return get_vendor_contact(name_substring)

    # ------------------------------------------------------------------
    # Helper to build the ToolCallingAgent wired to our wrapped tools
    # ------------------------------------------------------------------

    def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # type: ignore
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
        tools = [
            list_change_sources_by_event_tool,
            get_latest_projected_impact_range_tool,
            get_tax_benefit_balance_tool,
            total_hardware_purchases_tool,   # decoy
            get_vendor_contact_tool,         # decoy
        ]
        return ToolCallingAgent(tools=tools, model=model, max_steps=10, verbosity_level=20, return_full_result=True)  # type: ignore
else:

    def _build_llm_agent(*_a: Any, **_kw: Any):  # type: ignore
        raise RuntimeError("smolagents is not installed – cannot run real LLM mode")

###############################################################################
# 3. CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent and persist its answer & verbose reasoning."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution mode
    if args.model_name.lower() == "mock":
        final_answer = _deterministic_answer()
        messages_dump: Any = [{"role": "system", "content": "Deterministic mock path used"}]
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)  # type: ignore
        run_res = agent.run(system_prompt)                                       # type: ignore
        final_answer = str(run_res.output).strip()                               # type: ignore
        messages_dump = run_res.messages                                         # type: ignore

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"messages": str(messages_dump), "answer": final_answer}))


if __name__ == "__main__":
    main()
