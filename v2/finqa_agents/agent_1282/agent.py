import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required to run the agent. Install it with:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id_by_name,
    get_metric_value,
    compute_roi,
    format_percentage,
    list_all_entities,
    get_entity_type,
    list_date_labels_for_year,
)

###############################################################################
# smolagents Tool wrappers – each wrapper MUST have fully-described docstrings
###############################################################################


@_make_tool
def get_entity_id_by_name_tool(name: str) -> Optional[int]:
    """Translate a human-readable company or index *name* to its internal id.

    Args:
        name: Full name of the company or index exactly as stored in the DB
              (e.g. "O'Reilly Automotive Inc.").

    Returns:
        The numeric primary-key (entity_id) that represents *name* inside the
        database, or ``None`` when the entity is absent.
    """
    return get_entity_id_by_name(name)


@_make_tool
def get_metric_value_tool(entity_id: int, date_label: str, metric: str) -> Optional[float]:
    """Fetch a *metric* value for the specified entity and date.

    Args:
        entity_id: Internal numeric identifier of the entity whose data is
                    requested.
        date_label: Date label exactly as stored in the DB
                     (e.g. "december 31 , 2011").
        metric: The metric name to retrieve (e.g. ``"cumulative_total_return"``).

    Returns:
        The numeric metric value if present, else ``None``.
    """
    return get_metric_value(entity_id, date_label, metric)


@_make_tool
def compute_roi_tool(start_value: float, end_value: float) -> float:
    """Calculate the raw Return-on-Investment percentage.

    Args:
        start_value: Investment value at the *start* date.
        end_value: Investment value at the *end* date.

    Returns:
        ROI expressed as a float – e.g. 32.0 means a 32 % return.
    """
    return compute_roi(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage to a whole-number string with a % sign.

    Args:
        value: Percentage value as a float (e.g. 32.0).

    Returns:
        A human-readable percentage such as ``"32%"``.
    """
    return format_percentage(value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – exposed but not needed for the answer
# ---------------------------------------------------------------------------

@_make_tool
def list_all_entities_tool() -> List[str]:
    """List every company or index stored in the database.

    Returns:
        A list containing the full names of all entities in alphabetical order.
    """
    return list_all_entities()


@_make_tool
def get_entity_type_tool(name: str) -> Optional[str]:
    """Identify whether *name* is a ``"company"`` or an ``"index"``.

    Args:
        name: Full name whose type is requested.

    Returns:
        The string ``"company"`` or ``"index"``; ``None`` if *name* is absent.
    """
    return get_entity_type(name)


@_make_tool
def list_date_labels_for_year_tool(year: int) -> List[str]:
    """Retrieve every stored date-label for a given *calendar year*.

    Args:
        year: Four-digit calendar year (e.g. 2011).

    Returns:
        A chronologically-sorted list of date labels within *year*.
    """
    return list_date_labels_for_year(year)


###############################################################################
# Helper: build the ToolCallingAgent wired to the above tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the smolagents *ToolCallingAgent* instance."""

    tool_objects = [
        get_entity_id_by_name_tool,
        get_metric_value_tool,
        compute_roi_tool,
        format_percentage_tool,
        list_all_entities_tool,
        get_entity_type_tool,
        list_date_labels_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=8,            # more than enough for the task
        verbosity_level=20,     # increase for richer logs if desired
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to dump the agent's full reasoning JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()