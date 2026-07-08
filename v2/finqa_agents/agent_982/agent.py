import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval environment provides this
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`.\n"
        + str(exc)
    )

# ---------------------------------------------------------------------------
# Problem-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_report_dates,
    list_foreign_subsidiaries,
    get_cash_balance_bln,
    sum_numbers,
    difference,
    round_to_single_decimal,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each wrapped with a rich docstring so smolagents can build a
# JSON schema automatically.
# ---------------------------------------------------------------------------


@make_tool
def list_report_dates_tool() -> List[str]:
    """Return all report dates that appear in the dataset.

    Returns:
        A list of ISO-formatted dates (yyyy-mm-dd) for which at least one
        subsidiary reported a cash & cash-equivalent balance.
    """

    return list_report_dates()


@make_tool
def list_foreign_subsidiaries_tool() -> List[str]:
    """Return the names of subsidiaries classified as foreign.

    Returns:
        A list of subsidiary names that are outside the home country.
    """

    return list_foreign_subsidiaries()


@make_tool
def get_cash_balance_bln_tool(subsidiary_name: str, report_date: str) -> float:
    """Fetch a subsidiary's cash & cash-equivalent balance on a specific date.

    Args:
        subsidiary_name: Exact legal name of the subsidiary (case-sensitive).
        report_date: ISO date string (yyyy-mm-dd) representing the fiscal period end.

    Returns:
        The amount of cash & cash-equivalents *in billions of USD* that the
        subsidiary reported on the given date.
    """

    return get_cash_balance_bln(subsidiary_name, report_date)


@make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Sum a sequence of numbers.

    Args:
        numbers: Numeric values to be added together.

    Returns:
        The arithmetic sum of *numbers* (no rounding).
    """

    return sum_numbers(numbers)


@make_tool
def difference_tool(later_value: float, earlier_value: float) -> float:
    """Compute *later_value − earlier_value*.

    Args:
        later_value: Value for the later date.
        earlier_value: Value for the earlier date.

    Returns:
        The raw difference (could be negative).
    """

    return difference(later_value, earlier_value)


@make_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round a number to a single decimal place.

    Args:
        value: Numeric value to round.

    Returns:
        The value rounded to one decimal place (0.1 precision).
    """

    return round_to_single_decimal(value)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent configured with our finance-specific tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_report_dates_tool,
        list_foreign_subsidiaries_tool,
        get_cash_balance_bln_tool,
        sum_numbers_tool,
        difference_tool,
        round_to_single_decimal_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # generous reasoning budget
        verbosity_level=20,  # capture chain-of-thought & tool calls
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility for JSON serialisation of smolagents messages
# ---------------------------------------------------------------------------

def _serialisable_message(msg: Any) -> Any:
    """Best-effort conversion of a smolagents ChatMessage (or similar) to JSON-serialisable form."""

    # Prefer built-in serialisation helpers if present
    if hasattr(msg, "to_dict") and callable(getattr(msg, "to_dict")):
        return msg.to_dict()

    # Fallback – use string representation
    return str(msg)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent for the finance QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier for the chat model")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult

    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [_serialisable_message(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
