import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected in evaluation image
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import our previously defined helper layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_acquisitions_by_keyword,
    get_share_issuances_for_acquisition,
    get_specific_share_issuance,
    convert_thousands_to_dollars,
    convert_currency,
    round_to_single_decimal,
)

###############################################################################
# Wrap the raw Python callables into *smolagents* Tool objects so that the LLM
# may invoke them through the standard JSON-tool mechanism.
###############################################################################


@_tool
def search_acquisitions_by_keyword_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search for acquisitions whose *name* contains the provided **keyword**.

    Args:
        keyword: Case-insensitive substring to look for inside each acquisition
            name.

    Returns:
        A list of dictionaries with the following keys::

            id              – primary-key of the acquisition (int)
            name            – full acquisition name (str)
            announce_date   – ISO date string (str)
            target_country  – country of the target (str)
            industry        – target's industry (str)
    """
    return search_acquisitions_by_keyword(keyword)


@_tool
def get_share_issuances_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """Return *all* share-issuance rows for the given **acquisition_id**.

    Args:
        acquisition_id: Primary-key of the desired acquisition.

    Returns:
        A list of dictionaries, each containing::

            share_class            – share class name (str)
            shares_issued          – number of shares issued (int)
            fair_value_thousands   – aggregate fair value, *in thousands* (float)
            currency               – ISO currency code of the value (str)
    """
    return get_share_issuances_for_acquisition(acquisition_id)


@_tool
def get_specific_share_issuance_tool(acquisition_id: int, share_class: str) -> Dict[str, Any]:
    """Fetch the issuance data for a particular **share_class** within an acquisition.

    Args:
        acquisition_id: Numeric id of the acquisition.
        share_class: Exact (case-insensitive) name of the share class (e.g.,
            "Hologic common").

    Returns:
        A dictionary with keys::

            shares_issued          – number of shares issued (int)
            fair_value_thousands   – aggregate fair value, *in thousands* (float)
            currency               – ISO currency code of the value (str)
    """
    return get_specific_share_issuance(acquisition_id, share_class)


@_tool
def convert_thousands_to_dollars_tool(amount_thousands: float) -> float:
    """Convert a figure expressed in **thousands** of currency units to plain units.

    Args:
        amount_thousands: Numeric value that is currently expressed in *thousands*.
            For example, passing ``5.3`` represents 5.3 *thousand* (i.e. 5,300).

    Returns:
        The same number scaled to *full* currency units.  Using the example
        above, the tool would return ``5300.0``.
    """
    return convert_thousands_to_dollars(amount_thousands)


@_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str = "USD") -> float:
    """Convert *amount* from **from_currency** into **to_currency**.

    Args:
        amount: The numeric amount to convert.
        from_currency: ISO currency code of the *amount*'s current denomination.
        to_currency: ISO currency code of the desired denomination.  Defaults
            to ``"USD"``.  For this particular dataset only conversions *into*
            USD are supported.

    Returns:
        The *amount* converted into the desired currency.
    """
    return convert_currency(amount, from_currency, to_currency)


@_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round *value* to one decimal place (0.1 precision).

    Args:
        value: The number that needs rounding.

    Returns:
        The rounded number with exactly one digit after the decimal point.
    """
    return round_to_single_decimal(value)


###############################################################################
# Helper – build the ToolCallingAgent instance
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the LLM-powered agent pre-wired with our finance tools."""

    tool_objects: List[Tool] = [
        search_acquisitions_by_keyword_tool,
        get_share_issuances_for_acquisition_tool,
        get_specific_share_issuance_tool,
        convert_thousands_to_dollars_tool,
        convert_currency_tool,
        round_to_single_decimal_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Hologic valuation agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path where ONLY the agent's final answer will be stored.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env or CLI).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output,
        "messages": result.messages,  # chat transcript incl. tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()