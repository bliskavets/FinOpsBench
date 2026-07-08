import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party imports --------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will supply
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions ------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_alias,
    list_metric_value_ids,
    get_value_and_unit_by_id,
    list_all_aliases_for_metric,
    list_metric_value_ids_any_timeframe,
    get_metric_description,
)

# ---------------------------------------------------------------------------
# Wrap helpers as *smolagents* Tool objects                                   
# ---------------------------------------------------------------------------
@make_tool
def resolve_metric_alias_tool(alias: str) -> int:
    """Resolve an alias such as "dividend_yield" to its canonical *metric_id*.

    Args:
        alias: A human-readable shorthand or alias for a metric (e.g. ``"dy"``).

    Returns:
        The integer primary key (``metric_id``) that uniquely identifies the
        metric inside the database.
    """
    return resolve_metric_alias(alias)


@make_tool
def list_metric_value_ids_tool(metric_id: int, start_year: int, end_year: int, time_frame: str = "annual") -> List[int]:
    """List row-IDs for a metric over a period and time-frame.

    Args:
        metric_id: Canonical numeric identifier of the metric.
        start_year: First fiscal year in the *inclusive* range.
        end_year: Last fiscal year in the *inclusive* range.
        time_frame: Granularity of the observation (default: ``"annual"``).

    Returns:
        A list of integer row-IDs matching the criteria.
    """
    return list_metric_value_ids(metric_id, start_year, end_year, time_frame=time_frame)


@make_tool
def get_value_and_unit_by_id_tool(value_id: int) -> List[Any]:
    """Retrieve the numeric *value* and its *unit* for a single observation.

    Args:
        value_id: Primary-key ID of the desired observation row.

    Returns:
        A 2-element list ``[value, unit]`` – for example ``[3.884, "%"]``.
    """
    value, unit = get_value_and_unit_by_id(value_id)
    # Convert to list for JSON-serialisability without extra effort.
    return [value, unit]

# ----------------------------- supplementary / distractor tools ------------
@make_tool
def list_all_aliases_for_metric_tool(metric_id: int) -> List[str]:
    """Return every alias string that references *metric_id*.

    Args:
        metric_id: Canonical numeric identifier of the metric.

    Returns:
        A list of alias strings.
    """
    return list_all_aliases_for_metric(metric_id)


@make_tool
def list_metric_value_ids_any_timeframe_tool(metric_id: int, start_year: int, end_year: int) -> List[int]:
    """List all observation IDs for a metric irrespective of *time_frame*.

    Args:
        metric_id: Canonical numeric identifier of the metric.
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).

    Returns:
        A list of integer row-IDs covering *all* time-frames (annual + quarterly).
    """
    return list_metric_value_ids_any_timeframe(metric_id, start_year, end_year)


@make_tool
def get_metric_description_tool(metric_id: int) -> str:
    """Fetch the long-form textual description of a metric.

    Args:
        metric_id: Canonical numeric identifier of the metric.

    Returns:
        A human-readable description string.
    """
    return get_metric_description(metric_id)

# ---------------------------------------------------------------------------
# Helper to build the agent --------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the wrapped tools."""

    tools: List[Tool] = [
        resolve_metric_alias_tool,
        list_metric_value_ids_tool,
        get_value_and_unit_by_id_tool,
        list_all_aliases_for_metric_tool,
        list_metric_value_ids_any_timeframe_tool,
        get_metric_description_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# Utility for safe JSON serialisation ---------------------------------------
# ---------------------------------------------------------------------------

def _to_json_serialisable(obj: Any) -> Any:  # noqa: D401
    """Best-effort conversion of arbitrary objects to JSON-serialisable form."""
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, (list, tuple)):
        return [_to_json_serialisable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_json_serialisable(v) for k, v in obj.items()}
    # fall-back to string representation
    return str(obj)

# ---------------------------------------------------------------------------
# Main CLI entry-point -------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its answer plus reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the dividend-yield QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # smolagents returns either a string or an object with .output & .messages
    if isinstance(agent_result, str):
        final_answer = agent_result.strip()
        messages = []
    else:
        final_answer = str(agent_result.output).strip()
        messages = getattr(agent_result, "messages", [])

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _to_json_serialisable(messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
