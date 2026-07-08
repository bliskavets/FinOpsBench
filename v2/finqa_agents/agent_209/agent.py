import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External libs (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – package expected to be present in the eval env
    raise ImportError(
        "The `smolagents` package is required by `agent.py` but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# High-level helper functions imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_expense_amount,
    get_share_positions,
    convert_shares,
    usd_per_share,
    get_random_financial_quote,
)

# =============================================================================
# 1️⃣  Wrap low-level helpers as *smolagents* tools
# =============================================================================


@make_tool
def get_expense_amount_tool(award_name: str, report_date: str, expense_type: str = "unrecognised") -> float:
    """Return the requested compensation-expense amount in USD.

    Args:
        award_name: Name of the equity-award programme (e.g. "performance_retention").
        report_date: Measurement date in ISO format, such as "2009-12-31".
        expense_type: Expense category to retrieve; typically "recognised" or
            "unrecognised".  Defaults to "unrecognised".

    Returns:
        Amount expressed in plain USD (not millions).
    """
    return get_expense_amount(award_name, report_date, expense_type=expense_type)


@make_tool
def get_share_positions_tool(award_name: str, report_date: str) -> List[Dict]:
    """Return **all** share-position rows for the given award and date.

    Args:
        award_name: Equity-award programme name.
        report_date: Measurement date in ISO format (YYYY-MM-DD).

    Returns:
        A list where each element is a dict with the keys ``shares`` (float) and
        ``unit`` (str – one of "units", "thousand", or "million").
    """
    return get_share_positions(award_name, report_date)


@make_tool
def convert_shares_tool(value: float, from_unit: str, to_unit: str = "units") -> float:
    """Convert a share count between magnitude units.

    Args:
        value: Numeric share count to convert.
        from_unit: Unit of *value* – "units", "thousand", or "million".
        to_unit: Desired output unit.  Defaults to "units".

    Returns:
        Converted share count in the requested unit.
    """
    return convert_shares(value, from_unit, to_unit)


@make_tool
def usd_per_share_tool(total_usd: float, number_of_shares_units: float) -> float:
    """Compute dollars per share.

    Args:
        total_usd: Dollar amount (numerator).
        number_of_shares_units: Share count in individual units (denominator).

    Returns:
        USD per share.
    """
    return usd_per_share(total_usd, number_of_shares_units)


@make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random (and irrelevant) investing quote – distraction only."""
    return get_random_financial_quote()


# =============================================================================
# 2️⃣  Helper – construct a ToolCallingAgent wired to the above tools
# =============================================================================

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent instance."""

    tools = [
        get_expense_amount_tool,
        get_share_positions_tool,
        convert_shares_tool,
        usd_per_share_tool,
        get_random_financial_quote_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit detailed reasoning traces
        return_full_result=True,
    )
    return agent


# =============================================================================
# 3️⃣  CLI entry-point
# =============================================================================

def main() -> None:  # noqa: D401 – simple script
    """Run the agent with the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the equity-compensation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Alternate LLM base URL, if any")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # Build and run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # Prepare verbose payload (serialisable)
    verbose_payload = {
        "answer": final_answer,
        "messages": [msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages],
    }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
