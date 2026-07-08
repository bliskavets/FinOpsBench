import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# third-party deps: *smolagents* (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_investing_components,
    convert_millions_to_billions,
    calculate_signed_amount,
    get_net_investing_cash_flow,
    absolute_value,
    calculate_percentage_change,
    format_as_percentage,
    # --- decoys (intentionally exposed to enlarge action-space) -----------
    list_financing_components,
    get_net_financing_cash_flow,
)

###############################################################################
# Wrapper functions decorated with @make_tool so that smolagents can discover #
# and call them.  *smolagents* relies on Google-style docstrings that declare  #
# EVERY argument and the return value; otherwise it raises an exception.       #
###############################################################################

@make_tool
def list_investing_components_tool(year: int) -> List[Dict[str, Any]]:
    """Return investing cash-flow components for the requested fiscal *year*.

    Args:
        year (int): Fiscal year (e.g., ``2010``).

    Returns:
        List[Dict[str, Any]]: Each element is a dictionary with keys::

            {
                "component": <str>,       # descriptive name
                "direction": <str>,       # "inflow" | "outflow"
                "amount_millions": <float>
            }
    """
    return list_investing_components(year)


@make_tool
def convert_millions_to_billions_tool(value_millions: float) -> float:
    """Convert an amount expressed in *millions* of USD to *billions* of USD.

    Args:
        value_millions (float): Amount in millions of U.S. dollars.

    Returns:
        float: Equivalent amount in billions of U.S. dollars.
    """
    return convert_millions_to_billions(value_millions)


@make_tool
def calculate_signed_amount_tool(value_millions: float, direction: str) -> float:
    """Apply sign (±) based on *direction* and convert to billions.

    Args:
        value_millions (float): Absolute magnitude in millions USD.
        direction (str): Either ``"inflow"`` (positive) or ``"outflow"`` (negative).

    Returns:
        float: Signed amount in billions USD.
    """
    return calculate_signed_amount(value_millions, direction)


@make_tool
def get_net_investing_cash_flow_tool(year: int) -> float:
    """Return the **net** investing cash-flow for a given *year*.

    Args:
        year (int): Fiscal year of interest (e.g., 2009).

    Returns:
        float: Net investing cash-flow in billions USD (negative ⇒ used).
    """
    return get_net_investing_cash_flow(year)


@make_tool
def absolute_value_tool(value: float) -> float:
    """Return the absolute value of *value*.

    Args:
        value (float): Numeric input that may be positive or negative.

    Returns:
        float: ``abs(value)``.
    """
    return absolute_value(value)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* ⇒ *new_value*.

    Args:
        new_value (float): The more recent value (numerator in the formula).
        old_value (float): The base value (denominator in the formula).

    Returns:
        float: Percentage change, i.e. ``(new − old) / old × 100``.
    """
    return calculate_percentage_change(new_value, old_value)


@make_tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format a floating-point *value* as a percentage string.

    Args:
        value (float): Numeric percentage value (e.g., ``31.25``).
        decimals (int, optional): Number of decimal places to display. Defaults to ``2``.

    Returns:
        str: Formatted string, e.g., ``"31.25%"``.
    """
    return format_as_percentage(value, decimals)

# ---------------------------------------------------------------------------
#               Decoy / distraction tools – NOT required for answer          
# ---------------------------------------------------------------------------

@make_tool
def list_financing_components_tool(year: int) -> List[Dict[str, Any]]:
    """Return financing cash-flow components for *year* (decoy).

    Args:
        year (int): Fiscal year (e.g., 2010).

    Returns:
        List[Dict[str, Any]]: Financing components in the same structure as
        investing components.
    """
    return list_financing_components(year)


@make_tool
def get_net_financing_cash_flow_tool(year: int) -> float:
    """Return net financing cash-flow for *year* (decoy).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Net financing cash-flow (scale intentionally different).
    """
    return get_net_financing_cash_flow(year)

###############################################################################
# Agent construction                                                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name (str): Identifier of the chat-model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternate base URL for the API (if any).

    Returns:
        ToolCallingAgent: Ready-to-use agent capable of invoking tools.
    """

    toolset = [
        list_investing_components_tool,
        convert_millions_to_billions_tool,
        calculate_signed_amount_tool,
        get_net_investing_cash_flow_tool,
        absolute_value_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        # -- decoys --------------------------------------------------------
        list_financing_components_tool,
        get_net_financing_cash_flow_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=10,
        verbosity_level=20,  # increase for more detailed traces
        return_full_result=True,
    )
    return agent

###############################################################################
# Main CLI                                                                    #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point: run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose reasoning trail (messages, tool calls, etc.)
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
