import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run this script. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers exposed as TOOLS
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_contract_id,
    get_balance_record,
    get_unit_multiplier,
    convert_to_dollars,
    subtract,
    divide,
    get_currency_symbol,
)

###############################################################################
# 1)  Wrappers – each function is decorated so the agent can call it.
###############################################################################


@_tool
def find_contract_id_tool(contract_name: str) -> int:
    """Return the internal numeric identifier for a derivative contract.

    Args:
        contract_name: Full name of the contract (case-insensitive).
    Returns:
        Integer primary-key ID used in the database.
    """
    return find_contract_id(contract_name)


@_tool
def get_balance_record_tool(contract_id: int, year: int) -> list:
    """Retrieve the raw balance amount and its unit code for a given year.

    Args:
        contract_id: Numeric ID obtained from *find_contract_id_tool*.
        year: Four-digit fiscal year (e.g., 2009).
    Returns:
        [amount: int, unit_code: str]
    """
    amount, unit_code = get_balance_record(contract_id, year)  # type: ignore
    return [amount, unit_code]


@_tool
def get_unit_multiplier_tool(unit_code: str) -> int:
    """Return the multiplier associated with a given unit code.

    Args:
        unit_code: Storage unit code such as "ONES", "THOUSANDS", or "MILLIONS".

    Returns:
        The integer multiplier that converts a stored amount expressed in *unit_code*
        into plain dollars.  Example: "THOUSANDS" → 1_000.
    """
    return get_unit_multiplier(unit_code)


@_tool
def convert_to_dollars_tool(amount: int, unit_code: str) -> int:
    """Convert *amount* expressed in *unit_code* to absolute dollars.

    Args:
        amount: Numeric amount as stored in the database.
        unit_code: Corresponding unit code (e.g., "THOUSANDS").

    Returns:
        Amount translated into plain U.S. dollars.
    """
    return convert_to_dollars(amount, unit_code)


@_tool
def subtract_tool(value_a: int, value_b: int) -> int:
    """Return *value_a − value_b*.

    Args:
        value_a: Minuend (number to subtract from).
        value_b: Subtrahend (number that will be subtracted).

    Returns:
        Algebraic difference of the two numbers.
    """
    return subtract(value_a, value_b)


@_tool
def divide_tool(value: int, divisor: int) -> float:
    """Return *value / divisor*.

    Args:
        value: Numerator.
        divisor: Denominator (must be non-zero).

    Returns:
        Floating-point division result.
    """
    return divide(value, divisor)


@_tool
def get_currency_symbol_tool(currency_code: str) -> str:
    """Return the currency symbol (e.g., "$", "€") for a given ISO code.

    Args:
        currency_code: ISO 4217 currency code such as "USD" or "EUR".

    Returns:
        The corresponding currency symbol.
    """
    return get_currency_symbol(currency_code)

###############################################################################
# 2)  Helper – build the agent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up with all tool wrappers."""

    tool_functions: List = [
        find_contract_id_tool,
        get_balance_record_tool,
        get_unit_multiplier_tool,
        convert_to_dollars_tool,
        subtract_tool,
        divide_tool,
        get_currency_symbol_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_functions,
        model=model,
        max_steps=10,          # safeguard against endless loops
        verbosity_level=20,    # include tool traces in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# 3)  CLI entry-point
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the tool-calling agent on a financial QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Instantiate & invoke the agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise verbose trace
    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # smolagents >=1.3 supports pydantic objects
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
