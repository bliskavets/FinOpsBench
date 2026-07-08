import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# FALL-BACK deterministic path that relies purely on the *tools* – handy for
# unit-tests or when running with --model_name dummy.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_benefit_ids_for_year,
    fetch_benefit_amount,
    would_impact_effective_rate,
    get_audit_status,  # noise tool – useful only for the LLM mode
    total_benefit_amount_for_year,
    total_impacting_amount_for_year,
)


def _compute_answer_via_tools(year: int = 2010) -> str:
    """Return the percentage (e.g. "85%") of unrecognised tax benefits that
    would impact the effective tax rate for *year*.

    This implementation performs the full calculation step-by-step using the
    low-level tools.  It is used when the script is invoked with the special
    model_name "dummy" (no LLM calls) **and** by the test harness.
    """

    ids = list_benefit_ids_for_year(year)
    if not ids:
        raise RuntimeError(f"No benefit items for year {year}")

    total_amt = 0.0
    impacting_amt = 0.0
    for bid in ids:
        amt = fetch_benefit_amount(bid)
        total_amt += amt
        if would_impact_effective_rate(bid):
            impacting_amt += amt

    if total_amt == 0:
        raise ZeroDivisionError("Total amount is zero – cannot compute percentage")

    pct = (impacting_amt / total_amt) * 100.0
    return f"{int(pct)}%" if pct.is_integer() else f"{pct:.2f}%"


# ---------------------------------------------------------------------------
# Optional OpenAI/smol-agents path (only initialised when *really* requested)
# ---------------------------------------------------------------------------

def _make_tool(tool_decorator):
    """Deferred decorator factory so that we can wrap functions **after** the
    smolagents `tool` decorator becomes available at runtime."""

    def _wrapper(fn):  # noqa: D401 – simple wrapper
        return tool_decorator(fn)

    return _wrapper


def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a *smolagents* `ToolCallingAgent` wired to our
    augmented tool-set.  We import `smolagents` lazily so that the script can
    still work in environments where the package is absent (dummy mode).
    """

    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents.tools import tool  # type: ignore
    except ImportError as exc:  # pragma: no cover – handled by caller
        raise ImportError(
            "smolagents library is required for non-dummy runs. Install it via 'pip install smolagents'."
        ) from exc

    # ---------------------------------------------------------------------
    # Wrap each domain-specific callable with the @tool decorator.  The
    # docstrings MUST contain argument descriptions so that smolagents can
    # auto-generate JSON schemas.
    # ---------------------------------------------------------------------
    _tool = _make_tool(tool)

    @_tool
    def list_benefit_ids_for_year_tool(year: int) -> List[int]:  # noqa: D401
        """List benefit IDs for a fiscal year.

        Args:
            year: The fiscal year for which to retrieve unrecognised tax-benefit
                  item identifiers (e.g. 2010).
        Returns:
            A list of integer IDs representing benefit records for *year*.
        """
        return list_benefit_ids_for_year(year)

    @_tool
    def fetch_benefit_amount_tool(benefit_id: int) -> float:  # noqa: D401
        """Fetch the dollar amount (in millions) for a benefit ID.

        Args:
            benefit_id: Primary-key ID of the benefit record.
        Returns:
            The amount of the specified benefit expressed in millions of USD.
        """
        return fetch_benefit_amount(benefit_id)

    @_tool
    def would_impact_effective_rate_tool(benefit_id: int) -> bool:  # noqa: D401
        """Determine if a benefit item would impact the effective tax rate.

        Args:
            benefit_id: Primary-key ID of the benefit record.
        Returns:
            True if recognising this benefit would affect the effective tax
            rate; False otherwise.
        """
        return would_impact_effective_rate(benefit_id)

    @_tool
    def get_audit_status_tool(benefit_id: int) -> str:  # noqa: D401
        """Retrieve the audit status for a benefit item (noise tool).

        Args:
            benefit_id: Primary-key ID of the benefit record.
        Returns:
            Current audit status (e.g. "open", "closed").  Not required for the
            main calculation – provided as potential distraction.
        """
        return get_audit_status(benefit_id)

    @_tool
    def total_benefit_amount_for_year_tool(year: int) -> float:  # noqa: D401
        """Return the *total* amount of unrecognised tax benefits for a year.

        Args:
            year: Fiscal year (e.g. 2010).
        Returns:
            Aggregate dollar amount (millions) of all benefits in that year.
        """
        return total_benefit_amount_for_year(year)

    @_tool
    def total_impacting_amount_for_year_tool(year: int) -> float:  # noqa: D401
        """Return the amount of benefits that would impact ETR for a year.

        Args:
            year: Fiscal year (e.g. 2010).
        Returns:
            Aggregate amount (millions) of those benefits that would impact the
            effective tax rate if recognised.
        """
        return total_impacting_amount_for_year(year)

    tool_objects = [
        list_benefit_ids_for_year_tool,
        fetch_benefit_amount_tool,
        would_impact_effective_rate_tool,
        get_audit_status_tool,
        total_benefit_amount_for_year_tool,
        total_impacting_amount_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative style
    """Run the financial QA agent.

    The script can be executed in two modes:

    1. *Dummy* – `--model_name dummy` (no external LLM required).  The answer is
       computed deterministically using the tool functions.
    2. *LLM*   – any other model name triggers the OpenAI/smol-agents pipeline.
    """

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier or 'dummy'")
    parser.add_argument("--api_key", default=None, help="API key for the OpenAI compatible endpoint")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # --------------------------------------------------------------
    # 1️⃣  Decide execution mode
    # --------------------------------------------------------------
    if args.model_name.lower() == "dummy":
        answer = _compute_answer_via_tools(2010)
        verbose: Dict[str, Any] = {
            "mode": "dummy",
            "computed_answer": answer,
            "steps": [
                "list_benefit_ids_for_year(2010)",
                "for each ID → fetch_benefit_amount & would_impact_effective_rate",
                "percentage computation",
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": [str(m) for m in result.messages],
        }

    # --------------------------------------------------------------
    # 2️⃣  Persist outputs
    # --------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
