import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (defined in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_financial_statement_id,
    get_balance_sheet_items,
    list_item_names_for_year,
    get_item_amount_for_year,
    get_glossary_definition,
    get_financial_ratio,
    sample_random_balance_sheet_items,
    compute_current_ratio_from_items,
)

###############################################################################
# 🛠  Wrap each helper in a `Tool` so the LLM can invoke it                     #
###############################################################################


@_make_tool
def get_financial_statement_id_tool(year: int, statement_type: str = "Balance Sheet") -> int:
    """Return the internal identifier of a financial statement.

    Args:
        year: Fiscal year whose statement id is requested (e.g. 2008).
        statement_type: The category of the statement (default: "Balance Sheet").

    Returns:
        The *statement_id* if it exists; otherwise **-1**.
    """
    return get_financial_statement_id(year, statement_type)


@_make_tool
def get_balance_sheet_items_tool(statement_id: int) -> Dict[str, int]:
    """Retrieve all items that belong to a particular balance-sheet statement.

    Args:
        statement_id: The identifier returned by ``get_financial_statement_id``.

    Returns:
        A mapping ``{item_name: amount_millions}`` for that statement.  An empty
        dict is returned if the id is invalid.
    """
    return get_balance_sheet_items(statement_id)


@_make_tool
def list_item_names_for_year_tool(year: int) -> List[str]:
    """List the names of every balance-sheet line-item recorded for *year*.

    Args:
        year: Fiscal year whose item names are requested.

    Returns:
        A list of line-item names present for the specified year.
    """
    return list_item_names_for_year(year)


@_make_tool
def get_item_amount_for_year_tool(year: int, item_name: str) -> Optional[int]:
    """Fetch the numeric amount (in millions) for a single balance-sheet item.

    Args:
        year: Fiscal year of interest (e.g. 2008).
        item_name: Exact name of the balance-sheet item (case-insensitive).

    Returns:
        The amount in millions of USD if the item exists; otherwise **None**.
    """
    return get_item_amount_for_year(year, item_name)


@_make_tool
def get_glossary_definition_tool(term: str) -> Optional[str]:
    """Look up the glossary definition of a finance term.

    Args:
        term: Finance keyword to be defined (e.g. "Working Capital").

    Returns:
        The textual definition if the term is present; otherwise **None**.
    """
    return get_glossary_definition(term)


@_make_tool
def get_financial_ratio_tool(year: int, ratio_name: str) -> Optional[float]:
    """Retrieve a pre-computed financial ratio (e.g. Debt-to-Equity).

    Args:
        year: Fiscal year of interest.
        ratio_name: Name of the ratio (case-insensitive).

    Returns:
        The ratio value if available; otherwise **None**.
    """
    return get_financial_ratio(year, ratio_name)


@_make_tool
def sample_random_balance_sheet_items_tool(year: int, n: int = 3) -> Dict[str, int]:
    """Return *n* random balance-sheet items as a distraction/exploration aid.

    Args:
        year: Fiscal year to sample from.
        n: Number of random items to return (default: 3).

    Returns:
        A mapping ``{item_name: amount_millions}`` with *n* randomly selected
        items.  The sample may or may not contain data useful for the task.
    """
    return sample_random_balance_sheet_items(year, n)


@_make_tool
def compute_current_ratio_from_items_tool(year: int) -> Optional[float]:
    """Compute *Current Ratio* directly from database values.

    Args:
        year: Fiscal year whose Current Ratio is to be computed.

    Returns:
        Current Assets ÷ Current Liabilities as a float, or **None** if either
        component is unavailable.
    """
    return compute_current_ratio_from_items(year)

###############################################################################
# 🧠  Build the ToolCallingAgent                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a smolagents *ToolCallingAgent*."""

    tool_objects: List[Tool] = [
        get_financial_statement_id_tool,
        get_balance_sheet_items_tool,
        list_item_names_for_year_tool,
        get_item_amount_for_year_tool,
        get_glossary_definition_tool,
        get_financial_ratio_tool,
        sample_random_balance_sheet_items_tool,
        compute_current_ratio_from_items_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )

###############################################################################
# 🚀  CLI entry-point                                                          #
###############################################################################

def main() -> None:
    """Run the agent, persist the short answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract the final answer safely --------------------------------------
    if isinstance(result, dict):
        final_answer: str = str(result.get("output", "")).strip()
        trace_serialisable: Any = result
    else:
        # Newer smolagents returns a Result object
        final_answer = str(getattr(result, "output", "")).strip()
        trace_serialisable = {
            "output": getattr(result, "output", None),
            "messages": getattr(result, "messages", None),
        }

    # 4️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(trace_serialisable, indent=2, default=str))


if __name__ == "__main__":
    main()
