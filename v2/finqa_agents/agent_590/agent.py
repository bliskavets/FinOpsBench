import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain–specific tool functions (augmented tool-set) ------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    list_fiscal_years,
    get_expense_amount_cents,
    cents_to_millions,
    calculate_percentage_growth,
    format_percentage,
    get_total_expenses_for_year,
    get_random_finance_quote,
)

################################################################################
# 1.  Deterministic fallback – runs with **no** LLM / Internet connectivity   #
################################################################################

def _offline_answer() -> str:
    """Return the correct answer without calling any LLM.

    The logic mirrors *correct_plan_augmented.py* so the whole
    environment can be evaluated offline when the caller passes
    ``--model_name offline`` (or similar).
    """
    # 1️⃣  Locate the G&A expense category
    ga_category: Optional[str] = None
    for cat in list_expense_categories():
        if cat.lower() == "general and administrative expense":
            ga_category = cat
            break
    if ga_category is None:
        for cat in list_expense_categories():
            if "general" in cat.lower() and "administrative" in cat.lower():
                ga_category = cat
                break
    if ga_category is None:
        raise RuntimeError("General & Administrative expense category not found in DB.")

    # 2️⃣  Retrieve amounts (stored in *cents*)
    cents_2015 = get_expense_amount_cents(ga_category, 2015)
    cents_2016 = get_expense_amount_cents(ga_category, 2016)

    # 3️⃣  Convert to millions (absolute magnitude)
    mil_2015 = cents_to_millions(cents_2015, absolute=True)
    mil_2016 = cents_to_millions(cents_2016, absolute=True)

    # 4️⃣  Compute growth and format
    pct_growth = calculate_percentage_growth(mil_2015, mil_2016)
    return format_percentage(pct_growth, decimals=1)

################################################################################
# 2.  Helper – make arbitrary objects JSON serialisable                      #
################################################################################

def _to_jsonable(obj: Any) -> Any:
    """Recursively convert *obj* to something ``json.dumps`` can handle."""
    if hasattr(obj, "role") and hasattr(obj, "content"):
        return {"role": getattr(obj, "role"), "content": getattr(obj, "content")}

    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj

    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(x) for x in obj]

    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}

    return str(obj)

################################################################################
# 3.  Build an LLM agent via *smolagents*                                    #
################################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a *smolagents.ToolCallingAgent* wired to our tools."""
    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _tool
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required. Install via `pip install smolagents`."
        ) from exc

    # ---------------------------  Wrap each tool  ---------------------------

    @_tool
    def list_expense_categories_tool() -> List[str]:
        """List every distinct expense or income category available in the database."""
        return list_expense_categories()

    @_tool
    def list_fiscal_years_tool() -> List[int]:
        """Return the fiscal years for which the database has data."""
        return list_fiscal_years()

    @_tool
    def get_expense_amount_cents_tool(category: str, year: int) -> int:
        """Fetch the signed amount (in *cents*) for a category and fiscal year.

        Args:
            category: Exact category name as returned by ``list_expense_categories``.
            year: Fiscal year of interest (e.g., 2015).

        Returns:
            Monetary amount in cents (expenses are negative, income positive).
        """
        return get_expense_amount_cents(category, year)

    @_tool
    def cents_to_millions_tool(amount_cents: int, absolute: bool = True) -> float:
        """Convert *cents* to millions of USD.

        Args:
            amount_cents: Monetary amount in **cents**.
            absolute: If True (default) return absolute magnitude; otherwise preserve sign.

        Returns:
            Amount expressed in millions of dollars.
        """
        return cents_to_millions(amount_cents, absolute=absolute)

    @_tool
    def calculate_percentage_growth_tool(previous_value: float, current_value: float) -> float:
        """Compute percentage growth between two values.

        Args:
            previous_value: Baseline value.
            current_value: New value being compared.

        Returns:
            Percentage change from *previous_value* to *current_value*.
        """
        return calculate_percentage_growth(previous_value, current_value)

    @_tool
    def format_percentage_tool(value: float, decimals: int = 1) -> str:
        """Format a numeric value as a percentage string.

        Args:
            value: Numeric percentage (e.g., 15.386).
            decimals: Number of decimal places.

        Returns:
            String such as ``"15.4%"``.
        """
        return format_percentage(value, decimals=decimals)

    # --------------  Distractor tools ---------------------------------------

    @_tool
    def get_total_expenses_for_year_tool(year: int) -> float:
        """Return the aggregate magnitude (in millions) of **all** expenses for a year.

        Args:
            year: Fiscal year (e.g., 2016).

        Returns:
            Absolute magnitude of total expenses in millions of dollars.
        """
        return get_total_expenses_for_year(year)

    @_tool
    def get_random_finance_quote_tool() -> str:
        """Return a random motivational finance quote (decorative only)."""
        return get_random_finance_quote()

    # Assemble agent ---------------------------------------------------------
    tools = [
        list_expense_categories_tool,
        list_fiscal_years_tool,
        get_expense_amount_cents_tool,
        cents_to_millions_tool,
        calculate_percentage_growth_tool,
        format_percentage_tool,
        get_total_expenses_for_year_tool,
        get_random_finance_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=12, verbosity_level=10, return_full_result=True)

################################################################################
# 4.  CLI entry-point                                                        #
################################################################################

def main() -> None:  # noqa: D401
    """Run the agent and persist both the answer and a verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Finance-QA agent runner")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="offline", help="Model name or 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key (if any)")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt (only needed for LLM mode)
    # ------------------------------------------------------------------
    system_prompt: str = ""
    if Path(args.system_prompt_file).exists():
        system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Decide execution path
    # ------------------------------------------------------------------
    if args.model_name.lower() in {"offline", "deterministic", "mock"}:
        answer = _offline_answer()
        trace: Dict[str, Any] = {"mode": "offline", "answer": answer}
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer = str(agent_result.output).strip()
        trace = {
            "mode": "llm",
            "messages": _to_jsonable(agent_result.messages),
            "raw_output": _to_jsonable(agent_result.output),
        }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(_to_jsonable(trace), indent=2))


if __name__ == "__main__":
    sys.exit(main())