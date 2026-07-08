import argparse
import json
from pathlib import Path
from typing import Any, List, Dict

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_canonical_years,
    resolve_year_id,
    list_expense_categories,
    get_category_percentage,
    get_fuel_expense,
    compute_total_operating_expenses,
    get_misc_operational_metrics,
    get_average_fuel_price,
)

###############################################################################
# OFF-LINE FALLBACK – deterministic solution without any LLM / smolagents
###############################################################################

def _solve_offline() -> str:
    """Return the answer with **no** LLM calls (pure Python logic)."""
    year_id = resolve_year_id(2013)
    fuel_exp = get_fuel_expense(year_id)
    pct = get_category_percentage(year_id, "Fuel")
    return str(compute_total_operating_expenses(fuel_exp, pct))

###############################################################################
# Lazy construction of a smolagents ToolCallingAgent (import only if needed)
###############################################################################

def _build_agent_factory():
    """Return a factory that instantiates a *smolagents* ToolCallingAgent.

    Importing *smolagents* is deferred so that the script can still run in
    `--model_name offline` mode without the package installed.
    """

    try:
        from smolagents.tools import tool as _tool
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Running in LLM mode requires the 'smolagents' package. Install it via\n"
            "    pip install smolagents"
        ) from exc

    # ---------------------------------------------------------------------
    # Wrap each domain helper with the @tool decorator so that smolagents
    # can automatically derive JSON schemas.  **Every docstring must list
    # parameters explicitly or the decorator will raise.**
    # ---------------------------------------------------------------------

    @_tool
    def list_canonical_years_tool() -> List[int]:
        """Return every calendar year stored in the internal database."""
        return list_canonical_years()

    @_tool
    def resolve_year_id_tool(canonical_year: int) -> str:
        """Convert *canonical_year* to the opaque internal identifier.

        Args:
            canonical_year: Plain calendar year (e.g. ``2013``).

        Returns:
            The internal *year_id* string (e.g. ``"2013 ( a )"``) used by
            other tables and tools.
        """
        return resolve_year_id(canonical_year)

    @_tool
    def list_expense_categories_tool(year_id: str) -> List[str]:
        """List all operating-expense categories for *year_id*.

        Args:
            year_id: Internal identifier returned by :pyfunc:`resolve_year_id_tool`.

        Returns:
            A list of category names (e.g. ``["Fuel", "Salaries", ...]``).
        """
        return list_expense_categories(year_id)

    @_tool
    def get_category_percentage_tool(year_id: str, category: str) -> float:
        """Return the percentage share of *category* for *year_id*.

        Args:
            year_id: Internal identifier for the fiscal year.
            category: Expense category name (case-sensitive).

        Returns:
            Percentage share (e.g. ``35.4`` for **35.4 %**).
        """
        return get_category_percentage(year_id, category)

    @_tool
    def get_fuel_expense_tool(year_id: str) -> float:
        """Return aircraft fuel expense (millions USD) for *year_id*.

        Args:
            year_id: Internal year identifier.

        Returns:
            Aircraft fuel expense expressed in **millions** of USD.
        """
        return get_fuel_expense(year_id)

    @_tool
    def compute_total_operating_expenses_tool(cost: float, pct_share: float) -> int:
        """Compute total operating expenses from component cost and share.

        Args:
            cost: Component cost value in millions USD.
            pct_share: Percentage that *cost* represents of the total (e.g. ``35.4``).

        Returns:
            Total operating expenses, rounded to the nearest million (integer).
        """
        return compute_total_operating_expenses(cost, pct_share)

    # --- Decoy tools (kept for parity with the system prompt) -------------

    @_tool
    def get_misc_operational_metrics_tool(year_id: str) -> Dict[str, float]:
        """Return miscellaneous operational KPIs for *year_id*.

        Args:
            year_id: Internal year identifier.

        Returns:
            Mapping of metric names to their numeric values.  *Not required* to
            answer the main question.
        """
        return get_misc_operational_metrics(year_id)

    @_tool
    def get_average_fuel_price_tool(year_id: str) -> float:
        """Return the average jet-fuel price (USD/gal) for *year_id*.

        Args:
            year_id: Internal year identifier.

        Returns:
            Average fuel price per gallon (float).  Mostly a distraction.
        """
        return get_average_fuel_price(year_id)

    tool_list = [
        list_canonical_years_tool,
        resolve_year_id_tool,
        list_expense_categories_tool,
        get_category_percentage_tool,
        get_fuel_expense_tool,
        compute_total_operating_expenses_tool,
        get_misc_operational_metrics_tool,
        get_average_fuel_price_tool,
    ]

    def _factory(model_name: str, api_key: str | None, api_base: str | None):
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(
            tools=tool_list,
            model=model,
            max_steps=10,
            return_full_result=True,
        )

    return _factory

###############################################################################
# CLI ENTRY-POINT
###############################################################################

def _make_json_serialisable(obj: Any):
    """Fallback serializer for ``json.dumps`` on unknown types."""
    try:
        return obj.__dict__
    except AttributeError:
        return str(obj)


def main() -> None:
    """Run the QA agent and persist both the answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    parser.add_argument("--model_name", default="offline", help="Model name or 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (if applicable)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # OFFLINE deterministic execution
    # ------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        answer = _solve_offline()
        messages = [
            {"role": "system", "content": "offline mode – computed answer without LLM calls"}
        ]
    else:
        # LLM mode – requires smolagents
        system_prompt = Path(args.system_prompt_file).read_text()
        factory = _build_agent_factory()
        agent = factory(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()
        messages = result.messages  # May contain non-serialisable objects

    # Persist the plain answer
    Path(args.output).write_text(answer)

    # Serialise the trace safely
    serialisable = json.dumps({"messages": messages, "output": answer}, default=_make_json_serialisable)
    Path(args.output_verbose).write_text(serialisable)


if __name__ == "__main__":
    main()
