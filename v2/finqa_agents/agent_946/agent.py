import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (supplied by the evaluation harness) ------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided by the eval harness
    raise ImportError(
        "The 'smolagents' package is required for running the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset) -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_entity_id,
    list_series_for_entity,
    get_series_snapshot_value,
    compute_percentage_change,
    get_quarterly_dividends,  # distraction
    get_latest_analyst_rating,  # distraction
)

###############################################################################
# Wrap Python callables as *smolagents* tools                                 #
###############################################################################


@_tool
def find_entity_id_tool(entity_name: str) -> Optional[int]:
    """Look up the internal numeric identifier of a company or index.

    Args:
        entity_name: Full name of the entity (case-insensitive), e.g. "apple inc .".

    Returns:
        The entity’s ID if found, otherwise ``None``.
    """
    return find_entity_id(entity_name)


@_tool
def list_series_for_entity_tool(
    entity_name: str, description_filter: Optional[str] = None
) -> List[tuple]:
    """List investment-return series that belong to *entity_name*.

    Args:
        entity_name: Name of the company or index.
        description_filter: Optional substring (case-insensitive) that must be
            present in the series description (e.g. "5Y").  If ``None`` all
            series are returned.

    Returns:
        A list of tuples ``(series_id, description)``.
    """
    return list_series_for_entity(entity_name, description_filter)


@_tool
def get_series_snapshot_value_tool(series_id: int, date_label: str) -> Optional[float]:
    """Return the numeric snapshot value for *series_id* at *date_label*.

    Args:
        series_id: Identifier obtained from ``list_series_for_entity``.
        date_label: Fiscal-year label (e.g. "september2018").

    Returns:
        The snapshot value or ``None`` if no record exists.
    """
    return get_series_snapshot_value(series_id, date_label)


@_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Calculate the cumulative percentage change between two values.

    Args:
        start_value: Numeric starting value (e.g. 100).
        end_value: Numeric ending value (e.g. 359).

    Returns:
        The percentage change expressed as a float (e.g. 259.0).
    """
    return compute_percentage_change(start_value, end_value)


# ----------------------------- Distraction tools -----------------------------


@_tool
def get_quarterly_dividends_tool(entity_name: str, start_date: str, end_date: str) -> List[tuple]:
    """Return dividend payments for *entity_name* between *start_date* and *end_date*.

    Args:
        entity_name: Company / index name.
        start_date: Inclusive start date in ``YYYY-MM-DD`` format.
        end_date: Inclusive end date in ``YYYY-MM-DD`` format.

    Returns:
        A list of tuples ``(ex_date, amount)`` ordered by date.
    """
    return get_quarterly_dividends(entity_name, start_date, end_date)


@_tool
def get_latest_analyst_rating_tool(entity_name: str) -> Optional[Dict[str, Any]]:
    """Return the most recent analyst rating for *entity_name*.

    Args:
        entity_name: Company / index name.

    Returns:
        A dict with keys ``{"as_of", "rating", "price_target"}`` or ``None``.
    """
    return get_latest_analyst_rating(entity_name)


###############################################################################
# Helper to build the ToolCallingAgent                                       #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our toolset.

    Args:
        model_name: Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key: Optional API key for the model backend.
        api_base: Optional custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    toolset = [
        find_entity_id_tool,
        list_series_for_entity_tool,
        get_series_snapshot_value_tool,
        compute_percentage_change_tool,
        get_quarterly_dividends_tool,  # noise
        get_latest_analyst_rating_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


###############################################################################
# Utility: safely convert agent messages to a JSON-serialisable form          #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[str]:
    """Convert a list of ChatMessage-like objects into string form for JSON dump."""
    return [str(m) for m in msgs]


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file where the reasoning trace will be stored"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent ---------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # RunResult from smolagents

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    trace = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(trace, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()