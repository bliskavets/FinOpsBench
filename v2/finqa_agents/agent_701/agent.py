import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment must have it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific helpers coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_event_types,
    list_quarters_for_year,
    get_quarterly_cash_for_event,
    compute_sum,
    compute_ratio,
)

###############################################################################
# Tool wrappers exposed to the language model
###############################################################################


@make_tool
def list_event_types_tool() -> List[str]:
    """Return the names of **all** cash-flow event types present in the dataset.

    Returns:
        List[str]: A list such as ``[\"DIVIDEND\", \"SHARE_REPURCHASE\", \"STOCK_OPT_EX\", ...]``.
    """

    return list_event_types()


@make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the quarter numbers that have data for the specified fiscal year.

    Args:
        year (int): Four-digit fiscal year (e.g. ``2013``).

    Returns:
        List[int]: Sorted list of available quarters, e.g. ``[1, 2, 3, 4]``.
    """

    return list_quarters_for_year(year)


@make_tool
def get_quarterly_cash_for_event_tool(
    year: int,
    quarter: int,
    event_name: str,
    currency: str = "USD",
) -> Optional[float]:
    """Fetch the cash amount for a given *event* / *year* / *quarter* combination.

    Args:
        year (int): Fiscal year (e.g. 2013).
        quarter (int): Quarter number (1-4).
        event_name (str): Event type name, e.g. ``"STOCK_OPT_EX"``.
        currency (str, optional): ISO currency code to filter on. Defaults to ``"USD"``.

    Returns:
        Optional[float]: Cash amount in *millions* of the requested currency or ``None``
            if the combination does not exist.
    """

    return get_quarterly_cash_for_event(year, quarter, event_name, currency=currency)


@make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the supplied *values*.

    Args:
        values (List[float]): Numeric values to add together.

    Returns:
        float: The total of the numbers.
    """

    return compute_sum(values)


@make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Compute ``numerator / denominator`` rounded to a fixed number of decimals.

    Args:
        numerator (float): Value that appears on the top of the fraction.
        denominator (float): Value that appears on the bottom of the fraction.
        decimals (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted ratio, e.g. ``"1.88"``.
    """

    return compute_ratio(numerator, denominator, decimals=decimals)


###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired up with the wrappers defined above.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom API base URL, if any.

    Returns:
        ToolCallingAgent: Configured agent instance ready for execution.
    """

    tools = [
        list_event_types_tool,
        list_quarters_for_year_tool,
        get_quarterly_cash_for_event_tool,
        compute_sum_tool,
        compute_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # generous budget for multi-hop reasoning
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
# CLI entry point
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial-ratio agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "final_answer": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
