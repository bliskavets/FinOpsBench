import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the package is present in eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented set)                               
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_period_id_for_year,
    get_period_end_date,
    get_inventory_amount,
    calculate_difference,
    cfo_effect_from_inventory_change,
    get_currency_description,
    list_valuation_methods,
)

###############################################################################
# Helper – wrap each callable so the LLM can invoke it via the function tool  #
###############################################################################


@make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return an ordered list of fiscal years present in the inventory data.

    Returns:
        List[int]: A sorted list of fiscal years for which inventory snapshots
            exist in the synthetic database.
    """

    return list_available_fiscal_years()


@make_tool
def get_period_id_for_year_tool(fiscal_year: int) -> int:
    """Map *fiscal_year* to its internal fiscal-period identifier.

    Args:
        fiscal_year (int): Fiscal year whose full-year period identifier is
            requested (e.g. ``2016``).

    Returns:
        int: Primary-key id of the corresponding full-year period.
    """

    return get_period_id_for_year(fiscal_year)


@make_tool
def get_period_end_date_tool(period_id: int) -> str:
    """Return the calendar date on which a fiscal period ended.

    Args:
        period_id (int): Primary-key identifier obtained from
            ``get_period_id_for_year_tool``.

    Returns:
        str: ISO-formatted date string (``YYYY-MM-DD``).
    """

    return get_period_end_date(period_id)


@make_tool
def get_inventory_amount_tool(
    period_id: int,
    valuation_method_code: str,
    gross_or_net: str = "NET",
) -> int:
    """Fetch an inventory amount (THOUSANDS USD) for a given period & method.

    Args:
        period_id (int): Identifier from ``get_period_id_for_year_tool``.
        valuation_method_code (str): Valuation method code such as ``"LIFO"`` or
            ``"FIFO"``.
        gross_or_net (str, optional): Either ``"NET"`` (default) or ``"GROSS"``.

    Returns:
        int: Inventory amount stored in the database (thousands of USD).
    """

    return get_inventory_amount(period_id, valuation_method_code, gross_or_net)


@make_tool
def calculate_difference_tool(start_value: int, end_value: int) -> int:
    """Compute *end_value − start_value*.

    Args:
        start_value (int): Beginning-of-period amount (thousands USD).
        end_value (int): End-of-period amount (thousands USD).

    Returns:
        int: Positive if the value increased; negative if it decreased.
    """

    return calculate_difference(start_value, end_value)


@make_tool
def cfo_effect_from_inventory_change_tool(change_thousands: int) -> int:
    """Convert an inventory change into its Cash-Flow-from-Operations impact.

    Args:
        change_thousands (int): Change in inventory (thousands USD). Positive
            denotes an increase; negative denotes a decrease.

    Returns:
        int: CFO impact in thousands USD (inventory increase ⇒ negative number).
    """

    return cfo_effect_from_inventory_change(change_thousands)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@make_tool
def get_currency_description_tool(code: str) -> Optional[str]:
    """Return the human-readable description for a currency code.

    Args:
        code (str): ISO currency code, e.g. ``"USD"``.

    Returns:
        Optional[str]: Textual description or ``None`` if not found.
    """

    return get_currency_description(code)


@make_tool
def list_valuation_methods_tool() -> List[str]:
    """List all valuation-method codes available in the database.

    Returns:
        List[str]: Valuation method codes (e.g. ``["FIFO", "LIFO"]``).
    """

    return list_valuation_methods()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our domain-specific tools.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternate API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent ready to process prompts.
    """

    tools = [
        list_available_fiscal_years_tool,
        get_period_id_for_year_tool,
        get_period_end_date_tool,
        get_inventory_amount_tool,
        calculate_difference_tool,
        cfo_effect_from_inventory_change_tool,
        # decoys
        get_currency_description_tool,
        list_valuation_methods_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # capture reasoning for debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple procedural entry-point
    """Run the agent on the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if any)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()