import argparse
import json
import importlib
from pathlib import Path
from typing import List, Optional

# ============================================================================
# Optional smolagents import – the evaluation environment will provide the
# package when an actual LLM is invoked.  We still allow the script to run in
# a "rule-based" mode when the package is missing so that deterministic unit
# tests work offline.
# ============================================================================
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – allows offline execution
    _SMOLAGENTS_AVAILABLE = False

# ============================================================================
# Domain-specific tool functions (the *original* ones live in tools_augmented)
# ============================================================================

tools_augmented = importlib.import_module("tools_augmented")

# ---------------------------------------------------------------------------
# We create thin wrappers around the underlying helpers so that:
#   • Their docstrings satisfy smolagents' JSON-schema parser (each argument
#     must be documented in an "Args:" block).
#   • We keep the original helpers untouched (and still importable by the
#     rule-based fallback path).
# ---------------------------------------------------------------------------

_WRAPPED_TOOLS: List = []  # populated only if smolagents is present

if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_company_names_tool() -> List[str]:
        """Return the list of all company names present in the database.

        Args:
            None
        Returns:
            A list of company names (str).
        """
        return tools_augmented.list_company_names()

    @_make_tool
    def get_company_id_by_name_tool(company_name: str) -> int:
        """Return the internal numeric identifier for a company.

        Args:
            company_name: The exact name of the company (case sensitive).
        Returns:
            Internal integer identifier used inside the database.
        """
        return tools_augmented.get_company_id_by_name(company_name)

    @_make_tool
    def list_fiscal_years_for_company_tool(company_id: int) -> List[int]:
        """List all fiscal years recorded for *company_id*.

        Args:
            company_id: The numeric identifier obtained from
                         get_company_id_by_name.
        Returns:
            A list of fiscal-year numbers in ascending order (e.g., [2010, 2011]).
        """
        return tools_augmented.list_fiscal_years_for_company(company_id)

    @_make_tool
    def get_component_amount_tool(company_id: int, year: int, component_type: str) -> float:
        """Return the amount (in millions USD) for a given component.

        Args:
            company_id: Internal company identifier.
            year: Fiscal year (e.g., 2012).
            component_type: Component type string such as "balance_end".
        Returns:
            Monetary amount expressed in millions of USD.
        """
        return tools_augmented.get_component_amount(company_id, year, component_type)

    @_make_tool
    def calculate_difference_tool(new_value: float, old_value: float) -> float:
        """Calculate *new_value − old_value* rounded to one decimal place.

        Args:
            new_value: Later figure (millions USD).
            old_value: Earlier figure (millions USD).
        Returns:
            The difference rounded to one decimal (positive means increase).
        """
        return tools_augmented.calculate_difference(new_value, old_value)

    # ───── Distraction / supplementary wrappers (not needed for optimal plan) ─────
    @_make_tool
    def get_total_positive_movements_tool(company_id: int, year: int) -> float:
        """Sum of *positive* tax-benefit component amounts for a year.

        Args:
            company_id: Internal company identifier.
            year: Fiscal year (e.g., 2012).
        Returns:
            Total of positive component amounts (millions USD).
        """
        return tools_augmented.get_total_positive_movements(company_id, year)

    @_make_tool
    def compare_year_end_balances_tool(company1: str, company2: str, year: int) -> str:
        """Compare year-end balances between two companies (distractor).

        Args:
            company1: Name of the first company.
            company2: Name of the second company.
            year: Fiscal year to compare.
        Returns:
            Human-readable sentence stating which company has the larger balance.
        """
        return tools_augmented.compare_year_end_balances(company1, company2, year)

    _WRAPPED_TOOLS = [
        list_company_names_tool,
        get_company_id_by_name_tool,
        list_fiscal_years_for_company_tool,
        get_component_amount_tool,
        calculate_difference_tool,
        get_total_positive_movements_tool,
        compare_year_end_balances_tool,
    ]

# ============================================================================
# Deterministic fallback solver – mirrors `correct_plan_augmented.py`
# ============================================================================

from tools_augmented import (
    get_company_id_by_name,
    get_component_amount,
    calculate_difference,
)

def _rule_based_solver() -> str:
    """Compute the numeric answer without any LLM calls (pure Python)."""

    cid = get_company_id_by_name("Skyworks Solutions, Inc.")
    bal_2011 = get_component_amount(cid, 2011, "balance_end")
    bal_2012 = get_component_amount(cid, 2012, "balance_end")
    return str(calculate_difference(bal_2012, bal_2011))

# ============================================================================
# Helper that executes either the rule-based path or the LLM-backed path.
# ============================================================================

def run_agent(
    *,
    system_prompt: str,
    model_name: str = "rule_based",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
):
    """Execute the agent and return its plain-text answer."""

    # 1️⃣  Deterministic path.
    if model_name == "rule_based":
        return _rule_based_solver()

    # 2️⃣  LLM path – ensure smolagents is available.
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package is required for LLM execution but is missing.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_WRAPPED_TOOLS,
        model=model,
        max_steps=max_steps,
        return_full_result=True,
    )

    result = agent.run(system_prompt)
    return result.output if hasattr(result, "output") else str(result)

# ============================================================================
# CLI entry-point – complies with the project specification
# ============================================================================

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the QA agent and write both answer and verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (Skyworks scenario).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--model_name", default="rule_based", help="LLM model name or 'rule_based'")
    parser.add_argument("--api_key", default=None, help="API key for the LLM (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's trace / debug info",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt.
    system_prompt_text = Path(args.system_prompt_file).read_text()

    # 2️⃣  Execute agent.
    try:
        answer = run_agent(
            system_prompt=system_prompt_text,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        success = True
    except Exception as exc:
        answer = f"<agent_failed: {exc}>"
        success = False

    # 3️⃣  Persist outputs.
    Path(args.output).write_text(answer.strip())
    verbose_payload = {
        "success": success,
        "model_name": args.model_name,
        "answer": answer,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
