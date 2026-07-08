import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_events_by_date,
    get_instrument_for_event,
    get_rate_for_event,
    compute_difference,
    format_percentage,
    list_all_instruments,
    get_stated_rate_for_event,
)

###############################################################################
# 1.  Wrap every callable with a *complete* docstring – this is **mandatory**
#     for `smolagents` so that it can derive a JSON schema for each tool.
###############################################################################

@_tool
def list_events_by_date_tool(month: str, year: int) -> List[int]:  # noqa: D401
    """Return the IDs of **all** events that occurred in *month*/*year*.

    Args:
        month: Month name (case-insensitive), e.g. "august".
        year: Four-digit calendar year, e.g. 2012.

    Returns:
        A list of integer event IDs that match the date criteria.  If no
        events are found, the list is empty.
    """
    return list_events_by_date(month, year)


@_tool
def get_instrument_for_event_tool(event_id: int) -> str:  # noqa: D401
    """Resolve *event_id* to the associated instrument name.

    Args:
        event_id: Primary-key value from the *events* table.

    Returns:
        Human-readable name of the instrument linked to the event.
    """
    return get_instrument_for_event(event_id)


@_tool
def get_rate_for_event_tool(event_id: int, rate_type: str = "effective") -> float:  # noqa: D401
    """Fetch the first rate of *rate_type* for *event_id*.

    Args:
        event_id: Event identifier obtained from *list_events_by_date*.
        rate_type: Rate category – typically "effective" or "stated".  The
            default is "effective".

    Returns:
        Numeric interest-rate value expressed in percentage points (e.g., 3.11).
    """
    return get_rate_for_event(event_id, rate_type)


@_tool
def compute_difference_tool(old_rate: float, new_rate: float) -> float:  # noqa: D401
    """Return *new_rate − old_rate* (percentage-point arithmetic).

    Args:
        old_rate: Older/base interest rate (percentage).
        new_rate: Newer/comparison interest rate (percentage).

    Returns:
        Difference expressed in percentage points.  Can be positive or
        negative.
    """
    return compute_difference(old_rate, new_rate)


@_tool
def format_percentage_tool(value: float) -> str:  # noqa: D401
    """Pretty-format *value* with a sign, two decimals and a trailing "%".

    Args:
        value: Numeric value in percentage points.

    Returns:
        Formatted string such as "-0.21%" or "+0.45%".
    """
    return format_percentage(value)

# -------------------- Optional / decoy tools (still documented) ------------

@_tool
def list_all_instruments_tool() -> List[str]:  # noqa: D401
    """Return the names of every instrument in the database.

    This information is *not* required to answer the target question but is
    provided to increase the action space for the agent.

    Returns:
        List of instrument names.
    """
    return list_all_instruments()


@_tool
def get_stated_rate_for_event_tool(event_id: int) -> Optional[float]:  # noqa: D401
    """Return the *stated* (coupon) rate for the event, if present.

    Args:
        event_id: Identifier of the event row.

    Returns:
        The stated rate as a float, or ``None`` if the event lacks a stated
        rate entry.
    """
    return get_stated_rate_for_event(event_id)

###############################################################################
# 2.  Build the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Create a `ToolCallingAgent` wired to all finance tools defined above.

    Args:
        model_name: Name of the chat-completion model (e.g., "gpt-3.5-turbo").
        api_key:    API credential for the model provider (OpenAI-compatible).
        api_base:   Optional custom API base URL.

    Returns:
        A configured `ToolCallingAgent` ready to execute.
    """

    tool_objects: List[Tool] = [
        list_events_by_date_tool,
        get_instrument_for_event_tool,
        get_rate_for_event_tool,
        compute_difference_tool,
        format_percentage_tool,
        # Decoys / distractors
        list_all_instruments_tool,
        get_stated_rate_for_event_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,   # Silent; details captured separately
        return_full_result=True,
    )

###############################################################################
# 3.  Helper – make the run-trace JSON-serialisable
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:  # noqa: D401
    """Convert arbitrary message objects to JSON-serialisable structures."""
    serialised: List[Any] = []
    for m in msgs:
        if hasattr(m, "dict"):
            serialised.append(m.dict())  # pydantic
        else:
            try:
                json.dumps(m)  # type: ignore[arg-type]
                serialised.append(m)
            except TypeError:
                serialised.append(str(m))
    return serialised

###############################################################################
# 4.  CLI entry-point – run the agent
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning steps & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer)

    verbose_payload = {
        "answer": answer,
        "messages": _serialise_messages(run_result.messages),  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
