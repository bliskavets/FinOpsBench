import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required to run the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    list_available_metrics,
    get_years_for_metric,
    get_amount_for_event,
    list_meta_keys,
    fetch_meta_for_event,
)

###############################################################################
#                           Tool wrappers (⚙️)                                #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return every business-unit name present in the finance database."""

    return list_business_units()


@_make_tool
def list_available_metrics_tool(unit_name: str = None) -> List[str]:
    """List the distinct *metric* values recorded in the database.

    Args:
        unit_name: Optional; restrict the search to a single business unit.
            If omitted (``None``) the metrics across *all* business units are
            returned.
    Returns:
        A list of metric names (e.g. ``["operating_profit", "net_sales"]``).
    """

    return list_available_metrics(unit_name)


@_make_tool
def get_years_for_metric_tool(unit_name: str, metric: str, direction: str) -> List[int]:
    """Return fiscal years in which a specific financial event occurred.

    Args:
        unit_name: The business-unit name (e.g. ``"M&FC"``).
        metric:    The metric of interest (e.g. ``"operating_profit"``).
        direction: Either ``"increase"`` or ``"decrease"``.
    Returns:
        A list of years (ascending) for which the event exists.
    """

    return get_years_for_metric(unit_name, metric=metric, direction=direction)


@_make_tool
def get_amount_for_event_tool(unit_name: str, metric: str, direction: str, year: int) -> Optional[float]:
    """Retrieve the amount (in millions) of a specific financial event.

    Args:
        unit_name: Business-unit name.
        metric:    Financial metric (e.g. ``"operating_profit"``).
        direction: ``"increase"`` or ``"decrease"``.
        year:      Fiscal year of the event.
    Returns:
        The amount in millions of USD, or ``None`` if the event is absent.
    """

    return get_amount_for_event(unit_name, metric=metric, direction=direction, year=year)


# --------------------------- Supplementary tools ---------------------------


@_make_tool
def list_meta_keys_tool() -> List[str]:
    """Return the distinct keys used for meta-information attached to events."""

    return list_meta_keys()


@_make_tool
def fetch_meta_for_event_tool(year: int, unit_name: str) -> List[tuple]:
    """Retrieve all meta-information linked to a unit's events for a year.

    Args:
        year:       Fiscal year.
        unit_name:  Business-unit name.
    Returns:
        A list of ``(meta_key, meta_val)`` pairs.
    """

    return fetch_meta_for_event(year, unit_name)


###############################################################################
#                         Agent construction helper                           #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired with our finance tools."""

    tool_objects: List[Tool] = [
        list_business_units_tool,
        list_available_metrics_tool,
        get_years_for_metric_tool,
        get_amount_for_event_tool,
        list_meta_keys_tool,
        fetch_meta_for_event_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,           # generous to allow exploration
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


###############################################################################
#                       Utility: serialise messages                           #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert smolagents ChatMessage objects into JSON-serialisable dicts."""

    serialised: List[Any] = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        serialised.append({"role": role, "content": content})
    return serialised


###############################################################################
#                              CLI entry-point                                #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and save the answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent -------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
