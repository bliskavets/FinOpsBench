import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Dependencies – smolagents must be installed in the evaluation environment.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level functions come from our augmented tool layer.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    get_region_id,
    list_periods,
    get_period_id,
    get_projection,
    get_fx_rate,
    convert_to_usd,
    calculate_average_annual,
)

###############################################################################
# Wrap every domain function with the @tool decorator so that the agent can   #
# invoke them.  Each docstring **must** mention every argument (smolagents’   #
# JSON-schema generator relies on that).                                      #
###############################################################################


@_tool
def list_regions_tool() -> List[str]:
    """Return all pension-projection regions known to the system."""

    return list_regions()


@_tool
def get_region_id_tool(region_name: str) -> Optional[int]:
    """Resolve a human-readable region name to the internal numeric ID.

    Args:
        region_name: Region name such as "International" (case-insensitive).

    Returns:
        The integer *id* of the region, or **None** if not found.
    """

    return get_region_id(region_name)


@_tool
def list_periods_tool() -> List[Dict[str, int]]:
    """Return every period span present in the database.

    Returns:
        A list of dictionaries.  Each dict contains:
            * ``start_year`` – first year in the span (inclusive)
            * ``end_year``   – last  year in the span (inclusive)
    """

    return list_periods()


@_tool
def get_period_id_tool(start_year: int, end_year: int) -> Optional[int]:
    """Return the internal identifier for the given period span.

    Args:
        start_year: First year of the span (inclusive).
        end_year:   Last  year of the span (inclusive).

    Returns:
        The integer *id* of the period, or **None** if the span does not exist.
    """

    return get_period_id(start_year, end_year)


@_tool
def get_projection_tool(region_id: int, period_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve the projection amount & currency for a region/period pair.

    Args:
        region_id: Numeric ID of the region (see ``get_region_id_tool``).
        period_id: Numeric ID of the period (see ``get_period_id_tool``).

    Returns:
        ``{"amount": float, "currency": str}`` or **None** if absent.
    """

    return get_projection(region_id, period_id)


@_tool
def get_fx_rate_tool(year: int, from_currency: str, to_currency: str) -> Optional[float]:
    """Return the FX rate for *from_currency* → *to_currency* in a given year.

    Args:
        year:          Calendar year of the desired rate (e.g. 2025).
        from_currency: ISO code of the source currency (e.g. "EUR").
        to_currency:   ISO code of the target currency (e.g. "USD").

    Returns:
        The FX rate as a float, or **None** if no rate is stored.
    """

    return get_fx_rate(year, from_currency, to_currency)


@_tool
def convert_to_usd_tool(amount: float, year: int, currency: str) -> float:
    """Convert a monetary *amount* into USD using the stored FX rate.

    Args:
        amount:   Monetary amount expressed in *currency* (millions).
        year:     Year that determines which FX rate to use.
        currency: ISO currency code of the *amount* (e.g. "EUR").

    Returns:
        The converted amount in USD (millions).
    """

    return convert_to_usd(amount, year, currency)


@_tool
def calculate_average_annual_tool(amount: float, start_year: int, end_year: int) -> float:
    """Divide a multi-year total evenly across its inclusive span.

    Args:
        amount:     Total amount that covers the entire span (millions).
        start_year: First year in the span (inclusive).
        end_year:   Last  year in the span (inclusive).

    Returns:
        Average *per-year* amount rounded to two decimals.
    """

    return calculate_average_annual(amount, start_year, end_year)


###############################################################################
# Helper – assemble the ToolCallingAgent wired to our eight tools             #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ready-to-run ToolCallingAgent instance.

    Args:
        model_name:  Chat-model identifier (default: ``gpt-3.5-turbo-0613``).
        api_key:     OpenAI API key (if required in the execution environment).
        api_base:    Alternate base URL for the API (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready to process a prompt.
    """

    tool_objs: List[Tool] = [
        list_regions_tool,
        get_region_id_tool,
        list_periods_tool,
        get_period_id_tool,
        get_projection_tool,
        get_fx_rate_tool,
        convert_to_usd_tool,
        calculate_average_annual_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include intermediate reasoning in the verbose dump
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – expected by the evaluation harness                         #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the pension-forecast QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File for the agent's final answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path for verbose JSON dump of reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )
    result = agent.run(system_prompt)

    # The smolagents result object exposes .output (final answer) and .messages
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.dict() if hasattr(m, "dict") else str(m)  # type: ignore[arg-type]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
