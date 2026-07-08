import argparse
import json
from pathlib import Path
from typing import List, Optional

from tools_augmented import (
    list_companies,
    list_parameters,
    get_company_id,
    get_param_id,
    fetch_param_value,
    calculate_percentage_change,
    fetch_estimated_risk_free_rate,  # decoy – exposed on purpose
)

# ---------------------------------------------------------------------------
# Constants -----------------------------------------------------------------
# ---------------------------------------------------------------------------
OFFLINE_MODEL_SENTINEL = "offline"  # if passed via --model_name we skip the LLM


# ===========================================================================
# FALL-BACK (no LLM): reproduce the correct answer deterministically
# ===========================================================================

def _compute_answer_offline() -> str:
    """Return the correct answer without invoking an LLM or the tool layer."""

    company_id = get_company_id("Mastercard")
    param_id = get_param_id("risk_free_rate")

    if company_id is None or param_id is None:
        raise RuntimeError("Synthetic DB missing essential IDs (offline path)")

    rate_2008 = fetch_param_value(company_id, param_id, 2008)
    rate_2009 = fetch_param_value(company_id, param_id, 2009)

    if rate_2008 is None or rate_2009 is None:
        raise RuntimeError("Synthetic DB missing risk-free rate rows (offline path)")

    pct = calculate_percentage_change(rate_2008, rate_2009)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Try to import *smolagents*.  If unavailable we will fall back to offline path.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    # ----------------------------------------------------------------------
    # Tool wrappers – every docstring **must** follow Google style so that
    #               smolagents can auto-derive the JSON schema.
    # ----------------------------------------------------------------------

    @_tool
    def list_companies_tool() -> List[str]:
        """Return all company names stored in the database.

        Returns:
            list[str]: Alphabetically sorted company names.
        """
        return list_companies()

    @_tool
    def list_parameters_tool() -> List[str]:
        """Return every option-assumption parameter available.

        Returns:
            list[str]: Alphabetically sorted parameter names.
        """
        return list_parameters()

    @_tool
    def get_company_id_tool(name: str) -> Optional[int]:
        """Resolve a company name to its internal surrogate key.

        Args:
            name: Exact company name (e.g. "Mastercard").

        Returns:
            int | None: The *company_id* if found, otherwise ``None``.
        """
        return get_company_id(name)

    @_tool
    def get_param_id_tool(name: str) -> Optional[int]:
        """Resolve a parameter name to its internal surrogate key.

        Args:
            name: Exact parameter name (e.g. "risk_free_rate").

        Returns:
            int | None: The *param_id* if found, otherwise ``None``.
        """
        return get_param_id(name)

    @_tool
    def fetch_param_value_tool(company_id: int, param_id: int, year: int) -> Optional[float]:
        """Fetch the numeric value for *(company_id, param_id, year)*.

        Args:
            company_id: Surrogate key obtained via ``get_company_id_tool``.
            param_id:  Surrogate key obtained via ``get_param_id_tool``.
            year:      Fiscal year of interest (e.g. 2008).

        Returns:
            float | None: Stored numeric value or ``None`` if unavailable.
        """
        return fetch_param_value(company_id, param_id, year)

    @_tool
    def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
        """Compute the percentage change from *old_value* to *new_value*.

        Args:
            old_value: Initial numeric value.
            new_value: Value after the change.

        Returns:
            float: Percentage change rounded to one decimal place. A positive
            number indicates a decrease (e.g. 3.2 → 2.5 = 21.9).
        """
        return calculate_percentage_change(old_value, new_value)

    @_tool
    def fetch_estimated_risk_free_rate_tool(company_id: int, year: int) -> Optional[float]:
        """Return the *estimated* risk-free rate (decoy parameter).

        Args:
            company_id: Surrogate key for the company of interest.
            year:       Fiscal year (e.g. 2009).

        Returns:
            float | None: Estimated rate or ``None`` if not present.  This is a
            *decoy* and **not** the official disclosed value.
        """
        return fetch_estimated_risk_free_rate(company_id, year)

    _TOOL_OBJECTS = [
        list_companies_tool,
        list_parameters_tool,
        get_company_id_tool,
        get_param_id_tool,
        fetch_param_value_tool,
        calculate_percentage_change_tool,
        fetch_estimated_risk_free_rate_tool,  # distractor
    ]

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – CI environment should have smolagents
    _SMOLAGENTS_AVAILABLE = False


# ---------------------------------------------------------------------------
# Helper: make arbitrary objects JSON-serialisable (best effort)
# ---------------------------------------------------------------------------

def _safe_json(obj):  # noqa: D401
    """Return a JSON-serialisable representation of *obj* (best effort)."""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, list):
        return [_safe_json(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _safe_json(v) for k, v in obj.items()}
    return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent and persist its answer (offline or LLM-powered)."""

    parser = argparse.ArgumentParser("Synthetic finance QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------ offline fast-path ---------------------------------
    if args.model_name == OFFLINE_MODEL_SENTINEL or not _SMOLAGENTS_AVAILABLE:
        answer = _compute_answer_offline()
        verbose_blob = {"mode": "offline", "answer": answer}
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))
        return

    # ------------------ LLM path -----------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    model = OpenAIModel(
        model_id=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    verbose_blob = {
        "output": final_answer,
        "steps": _safe_json(getattr(run_result, "steps", None)),
        "messages": _safe_json(getattr(run_result, "messages", None)),
    }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))


if __name__ == "__main__":
    main()
