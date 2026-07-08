import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_liability_types,
    get_liability_type_id,
    fetch_liability_balance_million,
    get_unit_multiplier,
    subtract_numbers,
    multiply_numbers,
    get_liability_note,
)

###############################################################################
# ╭──────────────────────────────────────────────────────────────────────────╮ #
# │                          Tool wrappers (public)                         │ #
# ╰──────────────────────────────────────────────────────────────────────────╯ #
#
# Each wrapper is decorated with `@tool` so that *smolagents* can create the
# JSON schema it needs for function-calling.  The parser used by smolagents
# expects **Google-style** docstrings.  Using another style (NumPy / reST)
# causes `DocstringParsingException`s.  Therefore we follow the format:
#
# """Brief one-liner.
# 
# Args:
#     param_name: Description …
# 
# Returns:
#     Description …
# """
###############################################################################


@_tool
def list_all_liability_types_tool() -> List[Tuple[int, str]]:
    """Return every liability type stored in the synthetic database.

    Returns:
        A list of ``(id, name)`` tuples for all liability types.
    """
    return list_all_liability_types()


@_tool
def get_liability_type_id_tool(liability_name: str) -> Optional[int]:
    """Resolve the internal identifier for the given liability.

    Args:
        liability_name: Human-readable name of the liability (case-insensitive),
            e.g. "Asset Retirement Obligation".

    Returns:
        The primary-key *id* if the liability exists; otherwise ``None``.
    """
    return get_liability_type_id(liability_name)


@_tool
def fetch_liability_balance_million_tool(liability_type_id: int, year: int) -> Optional[float]:
    """Retrieve the 31-Dec balance (in millions USD) for a liability.

    Args:
        liability_type_id: Internal id obtained from
            ``get_liability_type_id_tool``.
        year: Four-digit fiscal year, e.g. 2003.

    Returns:
        Balance in millions of USD, or ``None`` if no data is found.
    """
    return fetch_liability_balance_million(liability_type_id, year)


@_tool
def get_unit_multiplier_tool(unit: str) -> Optional[float]:
    """Return the numeric multiplier for a given unit label.

    Args:
        unit: Unit keyword such as ``"million_usd"`` or ``"thousand_usd"``.

    Returns:
        The multiplier if the unit exists; otherwise ``None``.
    """
    return get_unit_multiplier(unit)


@_tool
def subtract_numbers_tool(value_later: float, value_earlier: float) -> float:
    """Compute ``value_later − value_earlier``.

    Args:
        value_later: Numeric value representing the later period.
        value_earlier: Numeric value representing the earlier period.

    Returns:
        The arithmetic difference, expressed in the same units as the inputs.
    """
    return subtract_numbers(value_later, value_earlier)


@_tool
def multiply_numbers_tool(value: float, multiplier: float) -> float:
    """Multiply two numbers.

    Args:
        value: Base numeric value.
        multiplier: Factor by which to multiply ``value``.

    Returns:
        The product ``value × multiplier``.
    """
    return multiply_numbers(value, multiplier)


@_tool
def get_liability_note_tool(liability_type_id: int) -> str:
    """Return a narrative note for the chosen liability (distractor).

    Args:
        liability_type_id: Internal id of the liability whose note you wish to
            read.

    Returns:
        Narrative text describing the liability.  *Not needed for numeric
        results.*
    """
    return get_liability_note(liability_type_id)


###############################################################################
#                           Agent construction                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all finance tools.

    Args:
        model_name: Chat-model identifier, e.g. "gpt-3.5-turbo-0613".
        api_key: Provider API key (may be ``None`` in offline evals).
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        Configured ``ToolCallingAgent`` ready to run.
    """

    tools = [
        list_all_liability_types_tool,
        get_liability_type_id_tool,
        fetch_liability_balance_million_tool,
        get_unit_multiplier_tool,
        subtract_numbers_tool,
        multiply_numbers_tool,
        get_liability_note_tool,  # deliberate distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include tool calls in trace
        return_full_result=True,
    )


###############################################################################
#                                    CLI                                     #
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
