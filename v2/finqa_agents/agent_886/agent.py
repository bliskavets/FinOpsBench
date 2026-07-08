import argparse
import json
from pathlib import Path
from typing import Any, List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval runner
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    list_years_with_quarterly_data,
    get_quarterly_expenses,
    get_annual_expense,
    compute_simple_average,
    get_total_expenses_for_year,
    get_random_financial_fact,
)

###############################################################################
# Tool wrappers – every function below is exposed to the LLM via @tool        #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every distinct expense category name that exists.

    Returns:
        List[str]: Alphabetically-sorted list of category names such as
        "CAPEX", "OPEX", etc.
    """
    return list_expense_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401, ANN001
    """Translate a category *name* to its internal numeric identifier.

    Args:
        category_name (str): Human-readable category label, e.g. "CAPEX".

    Returns:
        int: Internal primary-key ID used in the database.
    """
    return get_category_id(category_name)


@_make_tool
def list_years_with_quarterly_data_tool() -> List[int]:
    """List all fiscal years for which any quarterly data are available.

    Returns:
        List[int]: Sorted list of four-digit years (e.g. [2014, 2015, 2016]).
    """
    return list_years_with_quarterly_data()


@_make_tool
def get_quarterly_expenses_tool(year: int, category_name: str) -> List[Tuple[int, int]]:  # noqa: D401, ANN001
    """Fetch quarterly expense figures for a specific year and category.

    Args:
        year (int): Fiscal year of interest (e.g. 2016).
        category_name (str): Expense category name (e.g. "CAPEX").

    Returns:
        List[Tuple[int, int]]: A list of (quarter, amount_in_millions) tuples
        sorted by quarter ascending.  Empty list if no records found.
    """
    return get_quarterly_expenses(year, category_name)


@_make_tool
def get_annual_expense_tool(year: int, category_name: str) -> int:  # noqa: D401, ANN001
    """Return the *annual* amount for a given year & category.

    Args:
        year (int): Fiscal year (e.g. 2015).
        category_name (str): Category label (e.g. "CAPEX").

    Returns:
        int: Sum of the four quarterly figures, expressed in millions.
    """
    return get_annual_expense(year, category_name)


@_make_tool
def compute_simple_average_tool(numbers: List[int]) -> int:  # noqa: D401, ANN001
    """Compute the integer average (floor) of a list of numbers.

    Args:
        numbers (List[int]): Sequence of integers.

    Returns:
        int: ⌊(sum(numbers) / len(numbers))⌋
    """
    return compute_simple_average(numbers)

# -------------------- supplementary / decoy tools ------------------------- #


@_make_tool
def get_total_expenses_for_year_tool(year: int) -> int:  # noqa: D401, ANN001
    """Return the sum of *all* expense categories for the supplied year.

    Args:
        year (int): Four-digit fiscal year.

    Returns:
        int: Total expenses (millions) across every category.  Provided mainly
        as distraction; **not necessary** for solving the CAPEX task.
    """
    return get_total_expenses_for_year(year)


@_make_tool
def get_random_financial_fact_tool() -> str:  # noqa: D401
    """Deliver a random, fun—but irrelevant—financial fact.

    Returns:
        str: An arbitrary trivia statement unrelated to the core question.
    """
    return get_random_financial_fact()

###############################################################################
# Helper: construct the ToolCallingAgent                                     #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all declared tools.

    Args:
        model_name (str): OpenAI-compatible chat model ID.
        api_key (Optional[str]): Credentials for the chosen model provider.
        api_base (Optional[str]): Alternative base URL for the API (if any).

    Returns:
        ToolCallingAgent: Ready-to-run agent capable of invoking our tools.
    """

    tool_objects: List[Tool] = [
        list_expense_categories_tool,
        get_category_id_tool,
        list_years_with_quarterly_data_tool,
        get_quarterly_expenses_tool,
        get_annual_expense_tool,
        compute_simple_average_tool,
        # Decoys
        get_total_expenses_for_year_tool,
        get_random_financial_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,      # Sufficient for multi-hop reasoning
        verbosity_level=1, # 0=silent, 20=very chatty
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent (ToolCallingAgent-based).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's *final answer* (text)")
    parser.add_argument("--output_verbose", required=True, help="File to store the agent's reasoning trace (JSON)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Serialise the full result for debugging
    def _safe(obj: Any) -> Any:
        """Helper for JSON serialisation of arbitrary Python objects."""
        try:
            json.dumps(obj)
            return obj
        except TypeError:
            return str(obj)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "raw_result": _safe(agent_result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
