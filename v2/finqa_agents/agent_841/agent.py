import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – expected in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluated environment must satisfy deps
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    get_year_end_balance,
    convert_amount,
    compute_percentage_change,
)

###############################################################################
# ─────────────────────── smolagents-compatible tool wrappers ────────────────
###############################################################################

@_make_tool
def search_instruments_tool(keyword: str) -> List[str]:
    """Search for instruments whose *name* contains the given keyword.

    Args:
        keyword: Case-insensitive substring that will be matched against the
            *instrument.name* column (e.g., ``"commercial paper"``).

    Returns:
        A list of matching instrument names sorted alphabetically.  Example::

            ["Commercial Paper", "Commercial Paper – Europe"]
    """
    return search_instruments(keyword)


@_make_tool
def get_year_end_balance_tool(instrument_name: str, year: int) -> Dict[str, Any]:
    """Return the 31-December balance for the specified instrument & year.

    Args:
        instrument_name: Exact name of the instrument (e.g., ``"Commercial Paper"``).
        year: Four-digit calendar year (e.g., ``2008``).

    Returns:
        A mapping with two keys:
            * ``amount`` – *float* numeric value.
            * ``unit``   – *str* ("million" or "billion").
        Example::

            {"amount": 2.59, "unit": "billion"}
    """
    amount, unit = get_year_end_balance(instrument_name, year)
    return {"amount": amount, "unit": unit}


@_make_tool
def convert_amount_tool(amount: float, unit: str, to_unit: str = "billion") -> float:
    """Convert *amount* from one unit to another (million ↔ billion).

    Args:
        amount: Numeric value to be converted.
        unit: Unit in which *amount* is expressed ("million" or "billion").
        to_unit: Desired output unit.  Default is "billion".

    Returns:
        The converted numeric value **in the *to_unit* denomination**.
    """
    return convert_amount(amount, unit, to_unit)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer / subsequent figure.
        old_value: The baseline / earlier figure.

    Returns:
        Percentage change expressed as a float, *not rounded* (e.g., ``9.745...``).
    """
    return compute_percentage_change(new_value, old_value)

###############################################################################
# ───────────────────────────── Agent assembly ───────────────────────────────
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our financial-query tools."""

    tool_registry: List[Tool] = [
        search_instruments_tool,
        get_year_end_balance_tool,
        convert_amount_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,          # plenty for this task
        verbosity_level=20,    # include chain-of-thought & tool calls
        return_full_result=True,
    )

###############################################################################
# ──────────────────────────────── CLI wrapper ───────────────────────────────
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing detailed agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to invoke")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs — *answer* plus verbose trace
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()