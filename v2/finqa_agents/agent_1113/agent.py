import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_properties,
    get_property_carrying_amount,
    list_aro_components,
    get_aro_component_amount,
    convert_thousand_to_million,
    convert_million_to_thousand,
    calculate_percentage,
    get_average_commodity_price,
    list_equity_transactions,
)

###############################################################################
#   smolagents requires **type-hints** AND **argument descriptions** in       #
#   docstrings for every exposed tool.  Missing pieces trigger a              #
#   DocstringParsingException, which is what we are fixing here.              #
###############################################################################

@make_tool
def search_properties_tool(keyword: str) -> List[Tuple[int, str]]:
    """Find properties whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to look for inside the description.

    Returns:
        A list of tuples ``(property_id, description)`` sorted by ``property_id``.
    """
    return search_properties(keyword)


@make_tool
def get_property_carrying_amount_tool(property_id: int, year: int) -> Optional[float]:
    """Return the carrying amount (million USD) for a property and year.

    Args:
        property_id: Identifier obtained via ``search_properties_tool``.
        year: Fiscal year (e.g. ``2017``).

    Returns:
        Carrying amount expressed in *million USD* or ``None`` if unavailable.
    """
    return get_property_carrying_amount(property_id, year)


@make_tool
def list_aro_components_tool(year: int) -> List[str]:
    """List component names of the ARO roll-forward for a given year.

    Args:
        year: Fiscal year for which the ARO components should be listed.

    Returns:
        A list of component names such as ``"carrying_amount_at_beginning"``.
    """
    return list_aro_components(year)


@make_tool
def get_aro_component_amount_tool(year: int, component: str) -> Optional[float]:
    """Fetch the amount (thousand USD) for an ARO *component* & year.

    Args:
        year: Fiscal year (e.g. ``2017``).
        component: Component name as returned by ``list_aro_components_tool``.

    Returns:
        Amount expressed in *thousand USD* or ``None`` if the record is absent.
    """
    return get_aro_component_amount(year, component)


@make_tool
def convert_thousand_to_million_tool(value_thousand: float) -> float:
    """Convert an amount from *thousands* to *millions* of USD.

    Args:
        value_thousand: Monetary value expressed in *thousand USD*.

    Returns:
        The same value expressed in *million USD*.
    """
    return convert_thousand_to_million(value_thousand)


@make_tool
def convert_million_to_thousand_tool(value_million: float) -> float:
    """Convert an amount from *millions* to *thousands* of USD.

    Args:
        value_million: Monetary value expressed in *million USD*.

    Returns:
        The same value expressed in *thousand USD*.
    """
    return convert_million_to_thousand(value_million)


@make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute a percentage with configurable precision.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation (must be non-zero).
        precision: Number of decimal places to include in the result (default 2).

    Returns:
        Percentage formatted as a string, e.g. ``"40.53%"``.
    """
    return calculate_percentage(part, whole, precision)

###############################################################################
#   Distractor tools – present but *not* needed for the optimal plan          #
###############################################################################

@make_tool
def get_average_commodity_price_tool(year: int, commodity: str) -> Optional[float]:
    """Return a synthetic average commodity price (USD).

    Args:
        year: Fiscal year.
        commodity: Commodity name, e.g. ``"oil"`` or ``"gas"``.

    Returns:
        Average price (float) or ``None`` if unavailable. *Irrelevant to task.*
    """
    return get_average_commodity_price(year, commodity)


@make_tool
def list_equity_transactions_tool(min_year: int = 2015, max_year: int = 2019) -> List[Tuple[int, int, int, float]]:
    """List synthetic equity transactions for a range of years.

    Args:
        min_year: Start of the year range (inclusive).
        max_year: End of the year range (inclusive).

    Returns:
        A list of tuples ``(year, shares_issued, proceeds_million)``.
    """
    return list_equity_transactions(min_year, max_year)

###############################################################################
#   Build the ToolCallingAgent                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the wrappers above.

    Args:
        model_name: ID of the chat-completion model (e.g. ``"gpt-3.5-turbo"``).
        api_key: API key for the model provider.
        api_base: Optional alternate base URL for self-hosted endpoints.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """
    tools = [
        search_properties_tool,
        get_property_carrying_amount_tool,
        list_aro_components_tool,
        get_aro_component_amount_tool,
        convert_thousand_to_million_tool,
        convert_million_to_thousand_tool,
        calculate_percentage_tool,
        # Distractors
        get_average_commodity_price_tool,
        list_equity_transactions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # sufficient for multi-hop reasoning
        verbosity_level=0,     # keep stdout clean; verbose log is captured
        return_full_result=True,
    )

###############################################################################
#   CLI entry-point                                                          #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser("LLM Tool-Calling Agent Runner")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model backend")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ``FullAgentResult``
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
