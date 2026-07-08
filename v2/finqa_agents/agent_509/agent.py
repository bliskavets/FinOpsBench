import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents* -------------------------------------------------
# The evaluation harness is expected to have the package pre-installed.  If it
# is missing we fail early with a helpful message.
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it with\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_market_names as _list_market_names,
    get_market_id as _get_market_id,
    list_available_metrics as _list_available_metrics,
    get_target_metric_name as _get_target_metric_name,
    get_supply_value as _get_supply_value,
    calculate_percentage as _calculate_percentage,
    round_to_whole as _round_to_whole,
    get_average_cabin_size_sqft as _get_average_cabin_size_sqft,
    get_total_passengers as _get_total_passengers,
)

###############################################################################
# Tool wrappers – each is decorated so that *smolagents* can auto-generate the
# JSON schema required for the OpenAI tool-calling protocol.  The docstrings
# must include per-argument descriptions, otherwise `smolagents` rightfully
# refuses to build the schema (this caused the earlier crash).
###############################################################################

@_make_tool
def list_market_names() -> List[str]:
    """Return the list of geographic market names tracked in the database.

    Returns:
        A list of market names, e.g. ``["asia", "europe", "global", ...]``.
    """
    return _list_market_names()


@_make_tool
def get_market_id(market_name: str) -> int:
    """Translate a market name into its internal numeric identifier.

    Args:
        market_name: Human-readable market name such as ``"global"`` or
            ``"north_america"``.

    Returns:
        The integer *market_id* used internally in the database.
    """
    return _get_market_id(market_name)


@_make_tool
def list_available_metrics() -> List[str]:
    """Enumerate the metric labels present in the fact table.

    Returns:
        A list of metric labels, e.g. ``["TARGET", "total_passengers", ...]``.
    """
    return _list_available_metrics()


@_make_tool
def get_target_metric_name() -> str:
    """Return the metric label corresponding to *weighted-average berth supply*.

    Returns:
        The literal string that identifies the berth-supply metric (``"TARGET"``).
    """
    return _get_target_metric_name()


@_make_tool
def get_supply_value(year: int, market_id: int, metric: str) -> int:
    """Fetch the supply figure for the specified triple.

    Args:
        year: Four-digit fiscal year (e.g. ``2005``).
        market_id: The numeric identifier of the cruise market (obtained via
            :pyfunc:`get_market_id`).
        metric: Metric label (usually the value returned by
            :pyfunc:`get_target_metric_name`).

    Returns:
        The integer *supply* value stored in the database.
    """
    return _get_supply_value(year, market_id, metric)


@_make_tool
def calculate_percentage(part: float, whole: float) -> float:
    """Compute *part* expressed as a percentage of *whole*.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation (must be non-zero).

    Returns:
        The raw percentage (unrounded).
    """
    return _calculate_percentage(part, whole)


@_make_tool
def round_to_whole(number: float) -> int:
    """Round a floating-point number to the nearest integer.

    Args:
        number: The value to round.

    Returns:
        ``number`` rounded using *banker’s rounding* (Python’s built-in ``round``).
    """
    return _round_to_whole(number)

###############################################################################
# Distraction / red-herring tools – exposed to make the environment noisier.
###############################################################################

@_make_tool
def get_average_cabin_size_sqft(year: int, market_name: str) -> int:
    """Return the (irrelevant) average cabin size for the given parameters.

    Args:
        year: Fiscal year of interest (e.g. ``2007``).
        market_name: Human-readable market name (e.g. ``"europe"``).

    Returns:
        A pseudo-random integer representing cabin size in square feet.
    """
    return _get_average_cabin_size_sqft(year, market_name)


@_make_tool
def get_total_passengers(year: int, market_name: str) -> int:
    """Return the (irrelevant) total passengers carried for the given parameters.

    Args:
        year: Fiscal year (e.g. ``2004``).
        market_name: Cruise market name (e.g. ``"global"``).

    Returns:
        A pseudo-random integer representing passenger count.
    """
    return _get_total_passengers(year, market_name)


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired to the tools defined above.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ``ToolCallingAgent`` with our tool registry.

    Args:
        model_name: Name of the OpenAI chat model to use.
        api_key: OpenAI API key (if the environment variable isn't set).
        api_base: Alternate API base URL (for Azure / proxy setups).

    Returns:
        A configured :class:`~smolagents.ToolCallingAgent` instance.
    """

    tool_objects = [
        list_market_names,
        get_market_id,
        list_available_metrics,
        get_target_metric_name,
        get_supply_value,
        calculate_percentage,
        round_to_whole,
        get_average_cabin_size_sqft,
        get_total_passengers,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,  # generous yet bounded
        verbosity_level=20,  # capture reasoning chain in the verbose artefact
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – read prompt, run agent, persist both short & verbose outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine for CLIs
    """Execute the agent using the provided system prompt file."""

    parser = argparse.ArgumentParser(description="Run the cruise-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final answer*")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent ------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
