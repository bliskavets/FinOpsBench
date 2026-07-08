import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation harness provides *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the harness must ship smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_investments,
    get_investment_name,
    list_investment_transactions,
    get_transaction_metric,
    list_metrics_for_transaction,
    convert_to_percentage,
    get_total_expenses_for_investment,
)

###############################################################################
# Tool wrappers – each gets a docstring that fully specifies arguments & return
###############################################################################


@_tool
def search_investments_tool(keyword: str) -> List[int]:
    """Search the investment universe for names that contain *keyword*.

    Args:
        keyword: Sub-string (case-insensitive) that must appear in the
            investment's *name*.

    Returns:
        A list of numeric **investment IDs** whose names include *keyword*.
    """
    return search_investments(keyword)


@_tool
def get_investment_name_tool(investment_id: int) -> Optional[str]:
    """Resolve an *investment_id* to its human-readable name.

    Args:
        investment_id: The numeric primary-key of the investment record.

    Returns:
        The investment's name, or **None** if the ID does not exist.
    """
    return get_investment_name(investment_id)


@_tool
def list_investment_transactions_tool(
    investment_id: int, fiscal_year: Optional[int] = None
) -> List[int]:
    """List transaction IDs that belong to a given investment.

    Args:
        investment_id: Numeric ID of the investment whose transactions you
            want to enumerate.
        fiscal_year: Optional fiscal year filter (e.g., 2013).  If *None*,
            transactions from **all** years are returned.

    Returns:
        A list of numeric **transaction IDs** ordered by insertion.
    """
    return list_investment_transactions(investment_id, fiscal_year)


@_tool
def get_transaction_metric_tool(transaction_id: int, metric: str) -> Optional[float]:
    """Fetch a monetary *metric* for a specific transaction.

    Args:
        transaction_id: Numeric ID of the transaction.
        metric: Name of the metric to retrieve (e.g., ``"proceeds"`` or
            ``"gain"``).  Case-insensitive.

    Returns:
        The metric value expressed in *millions of USD*, or **None** if the
        metric is not present for the transaction.
    """
    return get_transaction_metric(transaction_id, metric)


@_tool
def list_metrics_for_transaction_tool(transaction_id: int) -> List[str]:
    """Show which metrics are available for *transaction_id*.

    Args:
        transaction_id: Numeric ID of the transaction to inspect.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """
    return list_metrics_for_transaction(transaction_id)


@_tool
def convert_to_percentage_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> Optional[str]:
    """Convert a ratio into a human-readable percentage.

    Args:
        numerator: The top part of the ratio (will become the *gain* in our
            use-case).
        denominator: The bottom part of the ratio (will become the *proceeds*
            in our use-case).
        decimals: Number of decimal places to include in the formatted string
            (defaults to **1**, producing results such as ``"93.4%"``).

    Returns:
        The formatted percentage string, or **None** if *denominator* equals
        zero.
    """
    return convert_to_percentage(numerator, denominator, decimals)


@_tool
def get_total_expenses_for_investment_tool(investment_id: int, fiscal_year: int) -> Optional[float]:
    """Return the aggregated *expenses* metric for an investment.

    This is a *supplementary* tool not required for the optimal solution, but
    it adds plausible distraction.

    Args:
        investment_id: Numeric ID of the investment of interest.
        fiscal_year: The fiscal year for which to sum expenses.

    Returns:
        Total expenses (in millions) or **None** if no matching data exists.
    """
    return get_total_expenses_for_investment(investment_id, fiscal_year)

###############################################################################
# Agent factory – returns a configured ToolCallingAgent instance
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate *smolagents* ToolCallingAgent wired to our toolset.

    Args:
        model_name: Identifier of the chat-model (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (may be **None** if the
            provider handles auth via environment variables).
        api_base: Optional custom base URL for the model's REST endpoint.

    Returns:
        A ready-to-use ``ToolCallingAgent``.
    """

    tool_objects = [
        search_investments_tool,
        get_investment_name_tool,
        list_investment_transactions_tool,
        get_transaction_metric_tool,
        list_metrics_for_transaction_tool,
        convert_to_percentage_tool,
        get_total_expenses_for_investment_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,          # optimal chain ~5; leave head-room
        return_full_result=True,
    )

###############################################################################
# Serialisation helper – make *result.messages* JSON-serialisable
###############################################################################

def _serialise_messages(raw: List[Any]) -> List[Any]:
    """Convert chat messages to plain Python types so *json.dumps* works."""
    serialised: List[Any] = []
    for msg in raw:
        if hasattr(msg, "to_dict"):
            try:
                serialised.append(msg.to_dict())  # type: ignore[attr-defined]
                continue
            except Exception:  # pragma: no cover – ultra-defensive
                pass
        serialised.append(str(msg))
    return serialised

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM API")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose run details")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (answer & verbose trace)
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
