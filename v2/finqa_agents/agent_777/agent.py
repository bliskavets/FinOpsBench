import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment will provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commodities,
    get_commodity_id_by_name,
    list_price_sources,
    get_most_reliable_source,
    get_annual_average_price,
    calculate_percentage,
    get_daily_spot_price,
)

###############################################################################
# ⚙️  Wrap each helper in a @tool-decorated callable that includes a complete
#     Google-style docstring.  smolagents parses the *Args* section to build
#     the JSON schema, so every parameter **must** be documented.
###############################################################################

@_make_tool
def list_all_commodities_tool() -> List[str]:
    """Return every commodity that is tracked in the database.

    Returns:
        List[str]: Alphabetically sorted list of commodity names such as
            ["BRENT_OIL", "NATURAL_GAS", "WTI_OIL"].
    """
    return list_all_commodities()


@_make_tool
def get_commodity_id_by_name_tool(name: str) -> Optional[int]:
    """Translate a commodity *name* to its internal numeric identifier.

    Args:
        name (str): The exact commodity name, e.g. ``"WTI_OIL"`` or
            ``"NATURAL_GAS"``.

    Returns:
        Optional[int]: The primary-key ID if the commodity exists, otherwise
            ``None``.
    """
    return get_commodity_id_by_name(name)


@_make_tool
def list_price_sources_tool() -> List[Tuple[str, float]]:
    """List all price data sources together with their reliability scores.

    Returns:
        List[Tuple[str, float]]: A list like ``[("EIA_SPOT", 0.95),
        ("REUTERS", 0.85), ...]`` where the second element is the reliability
        (0–1, higher is better).
    """
    return list_price_sources()


@_make_tool
def get_most_reliable_source_tool() -> Optional[str]:
    """Return the *name* of the most reliable price source in the database.

    Returns:
        Optional[str]: The source name (e.g. ``"EIA_SPOT"``). ``None`` if no
        sources are present.
    """
    return get_most_reliable_source()


@_make_tool
def get_annual_average_price_tool(
    commodity_name: str,
    year: int,
    source_name: Optional[str] = None,
) -> Optional[float]:
    """Fetch the annual-average price for a commodity in a given year.

    Args:
        commodity_name (str): Human-readable commodity name, e.g. ``"WTI_OIL"``.
        year (int): Four-digit fiscal year, e.g. ``2017``.
        source_name (Optional[str], optional): Specific data source to query. If
            omitted, the most reliable source will be used automatically.

    Returns:
        Optional[float]: The price value if found, else ``None``.
    """
    return get_annual_average_price(commodity_name, year, source_name=source_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> str:
    """Compute *part* as a percentage of *whole* and format it.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (must not be zero).
        decimals (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted percentage string, e.g. ``"5.89%"``.
    """
    return calculate_percentage(part, whole, decimals=decimals)


@_make_tool
def get_daily_spot_price_tool(
    commodity_name: str,
    iso_date: str,
    source_name: Optional[str] = None,
) -> Optional[float]:
    """Retrieve a single day's *spot* price for a commodity.

    Args:
        commodity_name (str): Commodity name, e.g. ``"WTI_OIL"``.
        iso_date (str): Calendar date in ISO format ``YYYY-MM-DD``.
        source_name (Optional[str], optional): Desired price source. If ``None``
            the function will default to the first source alphabetically (may
            not be the most reliable).

    Returns:
        Optional[float]: The day's price, or ``None`` if not available.
    """
    return get_daily_spot_price(commodity_name, iso_date, source_name=source_name)


# ---------------------------------------------------------------------------
# Helper: construct a ToolCallingAgent wired with the above tool objects
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents *ToolCallingAgent* for QA tasks.

    Args:
        model_name (str): Chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the provider. If ``None`` the
            environment variable expected by the provider must be set.
        api_base (Optional[str]): Custom base URL for compatible endpoints.

    Returns:
        ToolCallingAgent: Configured agent ready to process prompts.
    """

    tool_objs = [
        list_all_commodities_tool,
        get_commodity_id_by_name_tool,
        list_price_sources_tool,
        get_most_reliable_source_tool,
        get_annual_average_price_tool,
        calculate_percentage_tool,
        get_daily_spot_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# 🏃‍♂️  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & invoke with the prompt
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results (plain answer + verbose JSON)
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
