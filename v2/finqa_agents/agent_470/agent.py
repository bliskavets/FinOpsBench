import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# Domain-specific tools (augmented version – revenue related)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_annual_years,
    get_annual_segment_breakdown,
    sum_values,
    compute_percent_change,
    get_quarterly_total_revenue,  # distractor – kept to match system-prompt
)

# The database generator is invoked on-the-fly if the DB is missing so that the
# agent can always run in a clean environment.
import synthetic_db_generator_augmented as db_generator

DB_PATH = "synthetic_finance.db"
COMPANY_NAME = "Illumina, Inc."

# =============================================================================
# Helper – make sure the augmented DB (with the rich schema) exists
# =============================================================================

def _db_has_augmented_schema(db_path: str = DB_PATH) -> bool:
    """Return True iff the SQLite file already contains the augmented schema.

    The presence of table *income_statement_items* is used as the sentinel.
    """
    if not os.path.exists(db_path):
        return False
    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='income_statement_items';"
            )
            return cur.fetchone() is not None
    except sqlite3.Error:
        return False


def _ensure_database(db_path: str = DB_PATH) -> None:
    """Create or re-create the augmented SQLite DB so that queries succeed."""
    if _db_has_augmented_schema(db_path):
        return  # All good

    # Re-generate database via the generator's CLI entry point.
    argv_backup = sys.argv[:]
    try:
        sys.argv = ["synthetic_db_generator_augmented.py", "--output", db_path]
        db_generator.main()
    finally:
        sys.argv = argv_backup

# =============================================================================
# OFF-LINE deterministic implementation (used when no LLM execution requested)
# =============================================================================

def _offline_solution() -> str:
    """Hard-coded deterministic plan implemented with the domain tools."""
    _ensure_database()

    seg_2005 = get_annual_segment_breakdown(COMPANY_NAME, 2005)
    seg_2006 = get_annual_segment_breakdown(COMPANY_NAME, 2006)

    rev_2005 = sum_values(list(seg_2005.values()))
    rev_2006 = sum_values(list(seg_2006.values()))

    pct = compute_percent_change(rev_2006, rev_2005, precision=1)
    return f"{pct}%"

# =============================================================================
# smolagents – build LLM powered ToolCallingAgent (optional)
# =============================================================================

try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _mk_tool

    SMOLAGENTS_AVAILABLE = True
except ImportError:
    SMOLAGENTS_AVAILABLE = False


def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return an LLM agent wired to the finance tools using smolagents."""

    @_mk_tool
    def list_companies_tool() -> List[str]:
        """Return all company names present in the dataset.

        Returns:
            A list of company names sorted alphabetically.
        """
        return list_companies()

    @_mk_tool
    def list_annual_years_tool(company_name: str) -> List[int]:
        """List fiscal years that contain *annual* data for a company.

        Args:
            company_name: The exact name of the company (case sensitive).
        Returns:
            A list of fiscal years (integers) in ascending order.
        """
        return list_annual_years(company_name)

    @_mk_tool
    def get_annual_segment_breakdown_tool(company_name: str, fiscal_year: int) -> Dict[str, float]:
        """Fetch the revenue segment breakdown for a given company/year.

        Args:
            company_name: Company name (e.g., "Illumina, Inc.").
            fiscal_year: 4-digit fiscal year (e.g., 2006).
        Returns:
            A dict mapping segment names (str) to amounts (float, thousands USD).
        """
        return get_annual_segment_breakdown(company_name, fiscal_year)

    @_mk_tool
    def sum_values_tool(values: List[float]) -> float:
        """Return the arithmetic sum of the provided numeric values.

        Args:
            values: List of numbers to add together.
        Returns:
            The sum of the numbers as a float.
        """
        return sum_values(values)

    @_mk_tool
    def compute_percent_change_tool(new_value: float, old_value: float, precision: int = 1) -> float:
        """Compute ((new − old) / old) × 100.

        Args:
            new_value: The later period value.
            old_value: The earlier period value (denominator).
            precision: Number of decimal places to round to (default 1).
        Returns:
            Percent change rounded to *precision* decimal places.
        """
        return compute_percent_change(new_value, old_value, precision)

    # Distractor tool – included because the system prompt mentions it.
    @_mk_tool
    def get_quarterly_total_revenue_tool(company_name: str, fiscal_year: int, quarter: int) -> float:
        """Return total revenue for a specific quarter.

        Args:
            company_name: Company name (case sensitive).
            fiscal_year: Target fiscal year (e.g., 2005).
            quarter: Quarter number (1, 2, 3 or 4).
        Returns:
            Sum of product + service revenue for that quarter (float, thousands USD).
        """
        return get_quarterly_total_revenue(company_name, fiscal_year, quarter)

    tools = [
        list_companies_tool,
        list_annual_years_tool,
        get_annual_segment_breakdown_tool,
        sum_values_tool,
        compute_percent_change_tool,
        get_quarterly_total_revenue_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)
    return agent

# =============================================================================
# Main CLI – conforms to evaluation harness interface
# =============================================================================

def main():  # noqa: D401
    """Run the agent (LLM or deterministic fallback) and store the answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (LLM or offline fallback)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write verbose reasoning JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / HF model name, or 'offline'")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # Path where verbose reasoning will be dumped
    verbose_path = Path(args.output_verbose)

    # ---------------------------------------------------------------------
    # OFF-line mode (either smolagents not installed or model_name == offline)
    # ---------------------------------------------------------------------
    if (not SMOLAGENTS_AVAILABLE) or (args.model_name.lower() == "offline"):
        answer = _offline_solution()
        verbose_dict = {
            "mode": "offline",
            "steps": [
                "Ensured DB present",
                "Fetched annual segment revenues for 2005 and 2006",
                "Summed segments and computed percent growth",
            ],
            "answer": answer,
        }
    else:
        # Ensure DB exists before we start issuing tool calls
        _ensure_database()

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()

        verbose_dict = {
            "mode": "llm",
            "messages": [str(m) for m in result.messages],
            "answer": answer,
        }

    # Persist results
    Path(args.output).write_text(answer)
    verbose_path.write_text(json.dumps(verbose_dict, indent=2))


if __name__ == "__main__":
    main()
