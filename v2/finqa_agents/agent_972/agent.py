import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party deps: smolagents (function-calling LLM wrapper)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – installed in eval env
    raise ImportError(
        "The 'smolagents' Python package is required (pip install smolagents)"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (already implemented)  
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_amount,
    calculate_net_rental_expense,
    list_metrics_for_year,
    calculate_percentage_change,
    format_percentage,
    get_random_expense,
)

###############################################################################
# Wrap raw functions with @tool so the agent can invoke them.                  #
# The *smolagents* library expects parameter descriptions in the docstrings    #
# for JSON-schema generation – we therefore provide explicit Args sections.    #
###############################################################################

@_tool
def get_metric_amount_tool(metric: str, year: int, currency: str = "USD") -> int:  # noqa: D401
    """Return the stored amount for the given metric & year.

    Args:
        metric: Metric name exactly as stored in the DB (e.g., ``"gross_rental_expense"``).
        year:   Fiscal year (e.g., 2003).
        currency: ISO currency code. Defaults to "USD".

    Returns:
        Amount in *thousands* of USD for the requested metric/year.
    """
    return get_metric_amount(metric, year, currency)


@_tool
def calculate_net_rental_expense_tool(year: int) -> int:  # noqa: D401
    """Compute *net* rental expense for the specified fiscal year.

    Args:
        year: Fiscal year (e.g., 2004).

    Returns:
        Net rental expense (thousands of USD).
    """
    return calculate_net_rental_expense(year)


@_tool
def list_metrics_for_year_tool(year: int) -> List[str]:  # noqa: D401
    """List all metric names available for a given fiscal year (exploratory helper).

    Args:
        year: Fiscal year.

    Returns:
        A list of metric names present in the database for that year.
    """
    return list_metrics_for_year(year)


@_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against the baseline.

    Returns:
        Percentage change expressed as a floating-point number.
    """
    return calculate_percentage_change(old_value, new_value)


@_tool
def format_percentage_tool(value: float, decimals: int = 0) -> str:  # noqa: D401
    """Format a numeric percentage with sign and trailing '%'.

    Args:
        value:    Numeric percentage (e.g., -6.0).
        decimals: Number of decimal places to keep. Defaults to 0 (whole %).

    Returns:
        Human-readable percentage string (e.g., "-6%" or "+3.5%").
    """
    return format_percentage(value, decimals)


@_tool
def get_random_expense_tool(year: int) -> int:  # noqa: D401
    """Return a random expense figure for the given year (pure distractor).

    Args:
        year: Fiscal year.

    Returns:
        Random expense amount (thousands of USD).
    """
    return get_random_expense(year)

###############################################################################
# Helper to construct the agent instance                                       
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up with our finance tools.

    Args:
        model_name:  Name / ID of the chat model.
        api_key:     OpenAI API key (if required by selected backend).
        api_base:    Alternative API base URL.

    Returns:
        A configured ToolCallingAgent ready for execution.
    """

    tools = [
        get_metric_amount_tool,
        calculate_net_rental_expense_tool,
        list_metrics_for_year_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        get_random_expense_tool,  # distraction tool kept intentionally
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=2,   # concise; full trace still captured
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                              
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning/tool usage trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Load system prompt & build agent
    # --------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # --------------------------------------------------------------
    # 2. Run agent
    # --------------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # --------------------------------------------------------------
    # 3. Persist outputs for evaluation harness
    # --------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
