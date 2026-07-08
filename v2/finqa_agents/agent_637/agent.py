import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the eval environment must have smolagents
    raise ImportError(
        "The 'smolagents' Python package is required to run agent.py. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_store_types,
    list_regions_for_store_type,
    get_store_count,
    get_total_store_count,
    calculate_percentage,
    list_exchange_pairs,
    get_exchange_rate,
)

###############################################################################
#                           Tool-wrapper definitions                           #
# --------------------------------------------------------------------------- #
# Every wrapper is a direct pass-through but exposes a Google-style docstring  #
# so that smolagents can derive an OpenAI-tool JSON schema without errors.     #
###############################################################################


@_tool
def list_store_types_tool(snapshot_date: str = "2014-03-29") -> List[str]:
    """Return every distinct ``store_type`` value recorded for the given date.

    Args:
        snapshot_date: The snapshot date in the format ``YYYY-MM-DD``. Defaults
            to the scenario’s authoritative date ``2014-03-29``.

    Returns:
        A list containing the distinct *store_type* strings that are present in
        the database for *snapshot_date* (sorted alphabetically).
    """

    return list_store_types(snapshot_date)


@_tool
def list_regions_for_store_type_tool(
    store_type: str, snapshot_date: str = "2014-03-29"
) -> List[str]:
    """List region names that have counts for *store_type* on the given date.

    Args:
        store_type: The store type whose regional availability you want to
            inspect (e.g. ``"factory"``).
        snapshot_date: The snapshot date in the format ``YYYY-MM-DD``. Defaults
            to ``2014-03-29``.

    Returns:
        A list of region names (strings) that have a row for the requested
        (*store_type*, *snapshot_date*) combination.
    """

    return list_regions_for_store_type(store_type, snapshot_date)


@_tool
def get_store_count_tool(
    region: str, store_type: str = "factory", snapshot_date: str = "2014-03-29"
) -> int:
    """Return ``store_count`` for one (region, store_type, date) triple.

    Args:
        region: Name (or substring) of the region you are interested in, e.g.
            ``"Americas"``.
        store_type: Store type such as ``"factory"`` or ``"outlet"``. Defaults
            to ``"factory"``.
        snapshot_date: The snapshot date in the format ``YYYY-MM-DD``. Defaults
            to ``2014-03-29``.

    Returns:
        The integer store count corresponding to the requested triple.
    """

    return get_store_count(region, store_type, snapshot_date)


@_tool
def get_total_store_count_tool(
    store_type: str = "factory", snapshot_date: str = "2014-03-29"
) -> int:
    """Return the *total* store count for a store type on the given date.

    Args:
        store_type: Store type whose grand total you need. Defaults to
            ``"factory"``.
        snapshot_date: The snapshot date in the format ``YYYY-MM-DD``. Defaults
            to ``2014-03-29``.

    Returns:
        The integer value from the row whose region is exactly ``"total"`` for
        the (*store_type*, *snapshot_date*) slice.
    """

    return get_total_store_count(store_type, snapshot_date)


@_tool
def calculate_percentage_tool(part: int, total: int) -> str:
    """Convert *part* / *total* into a rounded whole-number percentage string.

    Args:
        part: Numerator in the percentage calculation.
        total: Denominator in the percentage calculation. Must be non-zero.

    Returns:
        A string such as ``"64%"`` representing ``round(part / total * 100)``.
    """

    return calculate_percentage(part, total)


# ---------------------------------------------------------------------------
# Distraction tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------


@_tool
def list_exchange_pairs_tool(snapshot_date: str = "2014-03-29") -> List[str]:
    """Return foreign-exchange pairs present in the database (distractor).

    Args:
        snapshot_date: Snapshot date in ``YYYY-MM-DD`` format. Defaults to
            ``2014-03-29``.

    Returns:
        A list of currency pairs, e.g. ``["USD/JPY", "USD/EUR"]``.
    """

    return list_exchange_pairs(snapshot_date)


@_tool
def get_exchange_rate_tool(pair: str, snapshot_date: str = "2014-03-29") -> float:
    """Return the FX rate for *pair* on *snapshot_date* (pure distraction).

    Args:
        pair: ISO currency pair in the form ``"USD/JPY"``.
        snapshot_date: Snapshot date in ``YYYY-MM-DD`` format. Defaults to
            ``2014-03-29``.

    Returns:
        The floating-point exchange rate for the requested pair/date.
    """

    return get_exchange_rate(pair, snapshot_date)


# ---------------------------------------------------------------------------
# Helper – assemble the agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our wrapper tools.

    Args:
        model_name: Model identifier passed to the smolagents OpenAI backend.
        api_key: OpenAI API key (or compatible backend key).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects: List[Tool] = [
        list_store_types_tool,
        list_regions_for_store_type_tool,
        get_store_count_tool,
        get_total_store_count_tool,
        calculate_percentage_tool,
        list_exchange_pairs_tool,  # distractor
        get_exchange_rate_tool,    # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit plenty of debug info
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the factory-store analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    parser.add_argument("--output", required=True, help="File in which to write the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will capture the agent's reasoning + tool-call history.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
