import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_metrics_for_company,
    list_available_years,
    get_metric_value,
    compute_percentage_change,
    get_operating_income,   # decoy
    get_gross_revenue,      # decoy
)

# ---------------------------------------------------------------------------
# smolagents (only needed in online mode)
# ---------------------------------------------------------------------------
_SMOLAGENTS_AVAILABLE = False
try:
    from smolagents import ToolCallingAgent                         # type: ignore
    from smolagents.tools import tool as make_tool                  # type: ignore
    from smolagents.models import OpenAIModel                       # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ModuleNotFoundError:
    pass  # Offline mode will still work

###############################################################################
# Deterministic – reference solution (no LLM required)                        #
###############################################################################

def _deterministic_answer() -> str:
    """Return the correct answer using direct function calls (offline mode)."""

    matches: List[str] = search_companies("entergy louisiana")
    if len(matches) != 1:
        raise RuntimeError(f"Expected one company match, got: {matches}")
    company = matches[0]

    metrics = list_metrics_for_company(company)
    if "NET_REV" not in metrics:
        raise RuntimeError("Metric 'NET_REV' not available for the company.")

    years = list_available_years(company, "NET_REV")
    if 2007 not in years or 2008 not in years:
        raise RuntimeError("Years 2007 and 2008 not available for NET_REV.")

    rev_2007 = get_metric_value(company, 2007, "NET_REV")
    rev_2008 = get_metric_value(company, 2008, "NET_REV")

    return compute_percentage_change(rev_2007, rev_2008, decimals=1)

###############################################################################
# Helper – build a smolagents ToolCallingAgent                                #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return a ToolCallingAgent wired to our domain helpers.

    This function is invoked **only** when running in online mode (i.e. when
    `model_name` is not "offline").  It wraps each Python helper with
    `@smolagents.tools.tool` so the LLM can invoke them.
    """

    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents is not installed; cannot run online mode.")

    # ---------------------------------------------------------------------
    # Tool wrappers – each docstring must list *all* parameters so that
    # smolagents can build a JSON schema without raising DocstringParsingException.
    # ---------------------------------------------------------------------

    @make_tool
    def search_companies_tool(keyword: str) -> List[str]:
        """Search for companies whose name contains the given *keyword*.

        Args:
            keyword: Sub-string to match (case-insensitive) against company names.

        Returns:
            A list of matching company names sorted alphabetically.
        """
        return search_companies(keyword)

    @make_tool
    def list_metrics_for_company_tool(company_name: str) -> List[str]:
        """List the metric codes tracked for *company_name*.

        Args:
            company_name: Exact company name as stored in the database.

        Returns:
            A list of metric codes (e.g. ["NET_REV", "OPER_INC" …]).
        """
        return list_metrics_for_company(company_name)

    @make_tool
    def list_available_years_tool(company_name: str, metric_code: str) -> List[int]:
        """Return years for which *metric_code* exists for *company_name*.

        Args:
            company_name: Exact company name.
            metric_code: Financial metric code (e.g. "NET_REV").

        Returns:
            A sorted list of integer years.
        """
        return list_available_years(company_name, metric_code)

    @make_tool
    def get_metric_value_tool(company_name: str, year: int, metric_code: str) -> float:
        """Get the numeric value for a specific company / year / metric.

        Args:
            company_name: Exact company name.
            year: Fiscal year (e.g. 2008).
            metric_code: Financial metric code (e.g. "NET_REV").

        Returns:
            The metric amount expressed in millions of USD.
        """
        return get_metric_value(company_name, year, metric_code)

    @make_tool
    def compute_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
        """Compute percentage change from *old_value* to *new_value*.

        Args:
            old_value: Baseline numeric value.
            new_value: New numeric value.
            decimals: Number of decimal places to include in the formatted result.

        Returns:
            A formatted percentage string (e.g. "-3.2%").
        """
        return compute_percentage_change(old_value, new_value, decimals)

    # ------------------------------  decoys  -------------------------------
    @make_tool
    def get_operating_income_tool(company_name: str, year: int) -> float:
        """Return operating income (decoy helper).

        Args:
            company_name: Exact company name.
            year: Fiscal year.

        Returns:
            Operating income in millions of USD.
        """
        return get_operating_income(company_name, year)

    @make_tool
    def get_gross_revenue_tool(company_name: str, year: int) -> float:
        """Return gross revenue (decoy helper).

        Args:
            company_name: Exact company name.
            year: Fiscal year.

        Returns:
            Gross revenue in millions of USD.
        """
        return get_gross_revenue(company_name, year)

    # ---------------------------------------------------------------------
    # Assemble agent
    # ---------------------------------------------------------------------
    tools = [
        search_companies_tool,
        list_metrics_for_company_tool,
        list_available_years_tool,
        get_metric_value_tool,
        compute_percentage_change_tool,
        get_operating_income_tool,   # decoy
        get_gross_revenue_tool,      # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # We read the system prompt even in offline mode for interface consistency.
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------  OFFLINE  -----------------------------
    if args.model_name.lower() == "offline":
        answer = _deterministic_answer()
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "answer": answer,
            "reasoning": "Deterministic tool chain executed without LLM.",
        }
    else:  # -------------------------  ONLINE  ----------------------------
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(_)  # type: ignore[arg-type]
        answer = result.output.strip()
        verbose_payload = {
            "mode": "online",
            "model_name": args.model_name,
            "answer": answer,
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],  # type: ignore[attr-defined]
        }

    # Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()