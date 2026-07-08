import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to be present in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required in the execution environment. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_metric_source,
    get_cashflow_amount,
    get_reconciliation_amount,
    calculate_percentage,
    list_all_metric_names,
    get_capital_expenditure,
)

###############################################################################
# Wrap python functions with @tool so the LLM can invoke them                 #
###############################################################################

@make_tool
def lookup_metric_source_tool(logical_metric: str) -> Tuple[str, str]:
    """Resolve where a logical metric is stored in the database.

    Args:
        logical_metric: A human-readable metric name such as
            "cash from operations" or "non cash items".

    Returns:
        A tuple ``(table_name, key)`` where ``table_name`` is the DB table that
        contains the metric (e.g. ``"cashflow_summary"``) and ``key`` is the
        value to look up within that table (e.g. ``"operations"``).
    """
    return lookup_metric_source(logical_metric)


@make_tool
def get_cashflow_amount_tool(year: int, category: str) -> float:
    """Return the cash-flow amount (in millions of USD).

    Args:
        year: Fiscal year of interest (e.g. 2018).
        category: Cash-flow category (e.g. "operations", "investing").

    Returns:
        Amount in millions of USD for the requested year and category.
    """
    return get_cashflow_amount(year, category)


@make_tool
def get_reconciliation_amount_tool(year: int, item_name: str) -> float:
    """Return the reconciliation amount (in millions of USD).

    Args:
        year: Fiscal year of interest (e.g. 2018).
        item_name: Name of the reconciliation item (e.g. "non cash items").

    Returns:
        Amount in millions of USD for the requested year and item.
    """
    return get_reconciliation_amount(year, item_name)


@make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 0) -> str:
    """Convert a fraction into a percentage string.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must not be zero).
        decimals: Number of decimal places to round to. Defaults to 0 (whole %).

    Returns:
        Percentage formatted as a string (e.g. "12%" or "12.3%").
    """
    return calculate_percentage(numerator, denominator, decimals)


###############################################################################
# Extra / distraction tools (not required for the optimal solution)          #
###############################################################################

@make_tool
def list_all_metric_names_tool() -> List[str]:
    """List every logical metric name known to the system.

    Returns:
        A list of logical metric names (strings). May include irrelevant ones.
    """
    return list_all_metric_names()


@make_tool
def get_capital_expenditure_tool(year: int) -> float:
    """Return capital expenditures for the given year (in millions).

    Args:
        year: Fiscal year of interest.

    Returns:
        Capital expenditure amount in millions of USD.
    """
    return get_capital_expenditure(year)


# ---------------------------------------------------------------------------
# Helper to build the smolagents ToolCallingAgent                            #
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the LLM agent wired up to our tools."""

    tools = [
        lookup_metric_source_tool,
        get_cashflow_amount_tool,
        get_reconciliation_amount_tool,
        calculate_percentage_tool,
        list_all_metric_names_tool,
        get_capital_expenditure_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point                                                            #
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent run details")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – can use env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents.AgentResult

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
