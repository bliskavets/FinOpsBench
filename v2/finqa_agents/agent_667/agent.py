import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "`pip install smolagents` before execution.") from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_yearly_beginning_balance,
    fetch_yearly_ending_balance,
    fetch_month_end_balance,
    add_numbers,
    divide,
    get_closing_price,
)

###############################################################################
# Wrap raw Python callables into *smolagents* Tool objects
###############################################################################

@tool
def fetch_yearly_beginning_balance_tool(year: int) -> float:
    """Return the shares outstanding (in millions) at the very beginning of a
    calendar year.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        Shares outstanding as of 1-January of *year* (millions of shares).
    """
    return fetch_yearly_beginning_balance(year)


@tool
def fetch_yearly_ending_balance_tool(year: int) -> float:
    """Return the shares outstanding (in millions) at 31-December of a given
    calendar year.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        Shares outstanding as of 31-December of *year* (millions of shares).
    """
    return fetch_yearly_ending_balance(year)


@tool
def fetch_month_end_balance_tool(year: int, month: int) -> float:
    """Return the shares outstanding (in millions) on the last calendar day of
    a specified month.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).
        month: Month number (``1`` = January … ``12`` = December).

    Returns:
        Shares outstanding on the month-end date (millions of shares).
    """
    return fetch_month_end_balance(year, month)


@tool
def add_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of all provided numbers.

    Args:
        values: List of numeric values to be added together.

    Returns:
        Sum of the *values* list.
    """
    return add_numbers(values)


@tool
def divide_tool(value: float, divisor: float) -> float:
    """Divide *value* by *divisor*.

    Args:
        value: Numerator of the division.
        divisor: Denominator of the division (must be non-zero).

    Returns:
        Quotient of the division ``value / divisor``.
    """
    return divide(value, divisor)


# Distractor tool – still exposed so the agent *could* call it.
@tool
def get_closing_price_tool(iso_date: str) -> float:
    """Return the (synthetic) closing share price for a trading day.

    Args:
        iso_date: Trading-day date in ISO format (``YYYY-MM-DD``).

    Returns:
        Closing share price for *iso_date* (USD).
    """
    return get_closing_price(iso_date)


###############################################################################
# Helper that assembles the ToolCallingAgent
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a *smolagents* `ToolCallingAgent` wired to our tools.

    Args:
        model_name: Identifier of the chat model to use (e.g., ``gpt-3.5-turbo-0613``).
        api_key: OpenAI API key; can be ``None`` if env-var based auth is used.
        api_base: Optional override for the OpenAI base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tools = [
        fetch_yearly_beginning_balance_tool,
        fetch_yearly_ending_balance_tool,
        fetch_month_end_balance_tool,
        add_numbers_tool,
        divide_tool,
        get_closing_price_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,   # minimal console noise – full trace saved separately
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the share-balance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env-var alternative works too)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer and verbose trace
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    # Convert messages dataclass objects to plain dict for JSON serialisation
    verbose_payload = {
        "answer": final_answer,
        "messages": [getattr(m, "__dict__", str(m)) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
