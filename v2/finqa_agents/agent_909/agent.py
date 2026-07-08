import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _wrap_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool-suite)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_periods,
    get_period_date_range,
    get_purchase_types,
    get_total_shares_for_type,
    get_average_price_for_type,
    compute_dollar_value,
    # Distractor helpers
    get_total_shares_all_types,
    get_board_authorisations,
    get_fx_rate,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################
# The @tool decorator from *smolagents* expects docstrings that explicitly     #
# document every argument so that it can build a JSON schema.  Omitting an     #
# argument description will raise a DocstringParsingException.                 #
###############################################################################


@_wrap_tool
def list_reporting_periods_tool() -> List[str]:
    """Return every reporting-period label available in the database."""

    return list_reporting_periods()


@_wrap_tool
def get_period_date_range_tool(period_label: str) -> tuple:
    """Return the date range for *period_label*.

    Args:
        period_label: The human-readable label of the reporting period, e.g.
            "10/2/05 to 10/29/05".

    Returns:
        A tuple ``(start_date_iso, end_date_iso)``.
    """

    return get_period_date_range(period_label)


@_wrap_tool
def get_purchase_types_tool(period_label: str) -> List[str]:
    """List purchase categories (``purchase_type``) for *period_label*.

    Args:
        period_label: Reporting-period label.

    Returns:
        A list of distinct purchase-type strings recorded for the period.
    """

    return get_purchase_types(period_label)


@_wrap_tool
def get_total_shares_for_type_tool(period_label: str, purchase_type: str) -> int:
    """Get number of shares bought in *period_label* for *purchase_type*.

    Args:
        period_label: Reporting-period label.
        purchase_type: Category of purchase (e.g. "repurchase_program").

    Returns:
        Total shares (integer).
    """

    return get_total_shares_for_type(period_label, purchase_type)


@_wrap_tool
def get_average_price_for_type_tool(period_label: str, purchase_type: str) -> float:
    """Get average price per share (USD) for *period_label* and *purchase_type*.

    Args:
        period_label: Reporting-period label.
        purchase_type: Category of purchase.

    Returns:
        Average price in US dollars.
    """

    return get_average_price_for_type(period_label, purchase_type)


@_wrap_tool
def compute_dollar_value_tool(shares: int, avg_price: float) -> int:
    """Multiply *shares* × *avg_price* and round to the nearest whole dollar.

    Args:
        shares: Number of shares.
        avg_price: Average price per share (USD).

    Returns:
        Dollar value (whole USD).
    """

    return compute_dollar_value(shares, avg_price)

# ---------------------------------------------------------------------------
# Distractor tools – present to increase the action space for the agent.      #
# ---------------------------------------------------------------------------


@_wrap_tool
def get_total_shares_all_types_tool(period_label: str) -> int:
    """Return aggregate shares across *all* purchase types for the period.

    Args:
        period_label: Reporting-period label.

    Returns:
        Total shares for that period irrespective of purchase category.
    """

    return get_total_shares_all_types(period_label)


@_wrap_tool
def get_board_authorisations_tool() -> List[Dict[str, Any]]:
    """Return board authorisations for share-repurchase programmes.

    Returns:
        A list of dicts with keys ``board_date`` and ``authorised_usd``.
    """

    return get_board_authorisations()


@_wrap_tool
def get_fx_rate_tool(date_iso: str, currency: str) -> float:
    """Return the USD exchange rate for *currency* on *date_iso*.

    Args:
        date_iso: Date in ISO format (YYYY-MM-DD).
        currency: ISO currency code (e.g. "EUR").

    Returns:
        USD per 1 unit of the specified currency.
    """

    return get_fx_rate(date_iso, currency)


###############################################################################
#                           Build the agent                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        list_reporting_periods_tool,
        get_period_date_range_tool,
        get_purchase_types_tool,
        get_total_shares_for_type_tool,
        get_average_price_for_type_tool,
        compute_dollar_value_tool,
        # Distractors
        get_total_shares_all_types_tool,
        get_board_authorisations_tool,
        get_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent on a given prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path for the JSON trace of the agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
