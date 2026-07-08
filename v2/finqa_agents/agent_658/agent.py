import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_supported_transaction_types,
    get_transaction_amount,
    compute_year_end_balance,
    compute_percentage_change,
    get_other_financial_metric,
)

# ---------------------------------------------------------------------------
# Wrap each helper so the LLM can invoke it through the ToolCallingAgent
# ---------------------------------------------------------------------------


@tool
def list_supported_transaction_types_tool() -> List[str]:
    """Return the full set of transaction-type *codes* kept in the database.

    Returns
    -------
    List[str]
        A sorted list of codes, e.g. ``["DEC", "FINAL", "INC", "INIT"]``.
    """

    return list_supported_transaction_types()


@tool
def get_transaction_amount_tool(year: int, txn_type_code: str) -> int:
    """Fetch the signed monetary amount for a specific transaction type.

    Args:
        year: Calendar year for which the data is requested (e.g. ``2011``).
        txn_type_code: Transaction-type code such as ``"INC"`` or ``"DEC"``.

    Returns:
        The amount in **USD thousands**.  Negative values indicate reductions
        in the valuation allowance.
    """

    return get_transaction_amount(year, txn_type_code)


@tool
def compute_year_end_balance_tool(year: int) -> int:
    """Return the valuation-allowance closing balance for *year*.

    Args:
        year: Calendar year (e.g. ``2012``).

    Returns:
        Balance at 31-December of the given year (USD thousands).
    """

    return compute_year_end_balance(year)


@tool
def compute_percentage_change_tool(start_value: int, end_value: int) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Initial monetary figure.
        end_value: Subsequent monetary figure.

    Returns:
        Percentage change (negative when the value declined).
    """

    return compute_percentage_change(start_value, end_value)


# ---------------------------- Distractor tool -----------------------------


@tool
def get_other_financial_metric_tool(year: int, metric_name: str) -> float:  # pragma: no cover
    """Return a miscellaneous financial metric (included as a distractor).

    Args:
        year: Calendar year for which the metric is requested.
        metric_name: Name of the metric (e.g. ``"total_assets"``).

    Returns:
        The metric value (float).  Not needed to answer the main question.
    """

    return get_other_financial_metric(year, metric_name)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to all registered tools."""

    tools = [
        list_supported_transaction_types_tool,
        get_transaction_amount_tool,
        compute_year_end_balance_tool,
        compute_percentage_change_tool,
        get_other_financial_metric_tool,  # irrelevant but present per prompt
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent with the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the valuation-allowance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise the verbose reasoning / messages
    try:
        messages_serialisable = [m.model_dump() for m in run_result.messages]  # type: ignore[attr-defined]
    except Exception:  # pragma: no cover – fall-back path
        messages_serialisable = [str(m) for m in run_result.messages]

    verbose_payload = {
        "output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
