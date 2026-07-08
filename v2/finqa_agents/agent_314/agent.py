import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented tool layer + DB generator)
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as db_gen
from tools_augmented import (
    DB_PATH,
    list_available_asset_types,
    get_asset_type_id,
    get_fx_impact,
    get_ending_aum,
    get_market_change,
    get_average_daily_fx_rate,
    calculate_percentage,
    format_percentage,
)

###############################################################################
# smolagents – wrap each callable we wish to expose (adding **rich docstrings**)#
###############################################################################


@_make_tool
def list_available_asset_types_tool() -> List[str]:
    """Return every asset-type label present in the database.

    Returns:
        A list of asset-type names (strings) sorted alphabetically.
    """

    return list_available_asset_types()


@_make_tool
def get_asset_type_id_tool(asset_type_name: str) -> Optional[int]:
    """Translate a human-readable asset-type name to its internal identifier.

    Args:
        asset_type_name: The plain-text label of the asset class (e.g. ``"multi_asset"``).

    Returns:
        The integer ``asset_type_id`` if the name exists, otherwise **None**.
    """

    return get_asset_type_id(asset_type_name)


@_make_tool
def get_fx_impact_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the FX-impact component (in millions).

    Args:
        year: Calendar year for which to obtain the FX impact (e.g. ``2014``).
        asset_type_id: Internal identifier of the asset type obtained via
            :pyfunc:`get_asset_type_id_tool`.

    Returns:
        The FX-impact expressed in *millions* of currency units, or **None** if
        the (year, asset_type_id) tuple is absent.
    """

    return get_fx_impact(year, asset_type_id)


@_make_tool
def get_ending_aum_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the year-end AUM (in millions).

    Args:
        year: Calendar year of interest (e.g. ``2014``).
        asset_type_id: Internal identifier of the asset type.

    Returns:
        Ending AUM in *millions* for the specified year / asset type, or
        **None** when unavailable.
    """

    return get_ending_aum(year, asset_type_id)


@_make_tool
def get_market_change_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the market-appreciation component (in millions).

    Args:
        year: Calendar year (e.g. ``2014``).
        asset_type_id: Internal identifier of the asset type.

    Returns:
        Market-driven change in AUM (millions) or **None**.
    """

    return get_market_change(year, asset_type_id)


@_make_tool
def get_average_daily_fx_rate_tool(currency: str, start_date: str, end_date: str) -> Optional[float]:
    """Return the average daily FX rate for *currency* between two dates.

    Args:
        currency: ISO currency code (e.g. ``"EUR"``).
        start_date: Start of the period in ``YYYY-MM-DD`` format.
        end_date: End of the period in ``YYYY-MM-DD`` format (inclusive).

    Returns:
        Average FX rate as a float, or **None** if no data exist.
    """

    return get_average_daily_fx_rate(currency, start_date, end_date)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Express *numerator* as a percentage of *denominator*.

    Args:
        numerator: The part value.
        denominator: The whole value (must be non-zero).

    Returns:
        The resulting percentage value (e.g. ``-3.4``).
    """

    return calculate_percentage(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage value as a string with a trailing % sign.

    Args:
        value: Numeric percentage (e.g. ``-3.37``).
        decimals: Number of decimal places to keep; defaults to ``1``.

    Returns:
        A string like ``"-3.4%"``.
    """

    return format_percentage(value, decimals)


###############################################################################
# Helper – ensure the SQLite DB exists                                        #
###############################################################################

def _ensure_db() -> None:
    """Create the augmented SQLite database the first time the agent runs."""

    if not Path(DB_PATH).exists():
        db_gen.build_db(DB_PATH)


###############################################################################
# Build ToolCallingAgent                                                     #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ``ToolCallingAgent`` wired to the wrapped tools."""

    tool_objs = [
        list_available_asset_types_tool,
        get_asset_type_id_tool,
        get_fx_impact_tool,
        get_ending_aum_tool,
        get_market_change_tool,
        get_average_daily_fx_rate_tool,
        calculate_percentage_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # keep full reasoning trace for debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full internal reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if applicable)")
    args = parser.parse_args()

    # 1️⃣  Ensure database is present -------------------------------------
    _ensure_db()

    # 2️⃣  Read system prompt --------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 3️⃣  Build & run agent ---------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 4️⃣  Persist outputs -------------------------------------------------
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
