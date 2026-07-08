import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must provide this
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_name,
    get_metric_value,
    compute_change,
    list_all_metric_aliases,
    list_business_units,
    get_unit_metric_value,
)

# ===========================================================================
# smolagents tool wrappers – every callable *must* have Google-style docstrings
# ===========================================================================


@_make_tool
def resolve_metric_name_tool(name_or_alias: str) -> Optional[int]:
    """Resolve a metric **name** or **alias** to its internal identifier.

    Args:
        name_or_alias: Canonical metric name *or* any registered alias.

    Returns:
        The unique ``metric_id`` if the string can be resolved, otherwise ``None``.
    """
    return resolve_metric_name(name_or_alias)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> Optional[int]:
    """Fetch the amount (in millions of USD) for a metric and year.

    Args:
        metric_id: Internal identifier obtained via ``resolve_metric_name_tool``.
        year: Calendar year (e.g. 2008 or 2009).

    Returns:
        Amount in millions of dollars, or ``None`` if the record is absent.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def compute_change_tool(new_value: int, old_value: int) -> int:
    """Return the arithmetic difference ``new_value - old_value``.

    Args:
        new_value: Later-period value (e.g. 2009 figure).
        old_value: Earlier-period value (e.g. 2008 figure).

    Returns:
        The computed change; a negative number denotes a decrease.
    """
    return compute_change(new_value, old_value)


# ---------------------------- Supplementary / distractor tools -------------


@_make_tool
def list_all_metric_aliases_tool(metric_id: int) -> List[str]:
    """List every alias registered for a metric (mostly noise).

    Args:
        metric_id: Internal identifier of the metric in question.

    Returns:
        A list containing all aliases associated with the metric.
    """
    return list_all_metric_aliases(metric_id)


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return names of all business units (pure distractor).

    Returns:
        List of business-unit names stored in the database.
    """
    return list_business_units()


@_make_tool
def get_unit_metric_value_tool(unit_name: str, metric_id: int, year: int) -> Optional[int]:
    """Retrieve a metric value for a specific business unit and year.

    Args:
        unit_name: Name of the business unit (case-insensitive).
        metric_id: Internal identifier for the metric.
        year: Calendar year of interest.

    Returns:
        Amount in millions of USD if present, otherwise ``None``.
    """
    return get_unit_metric_value(unit_name, metric_id, year)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure a smolagents ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the chat model (e.g. *gpt-3.5-turbo-0613*).
        api_key: API key for the model provider (if required).
        api_base: Custom base URL for self-hosted endpoints (optional).

    Returns:
        A ready-to-run ``ToolCallingAgent`` wired to our tools.
    """
    tool_objects = [
        resolve_metric_name_tool,
        get_metric_value_tool,
        compute_change_tool,
        list_all_metric_aliases_tool,
        list_business_units_tool,
        get_unit_metric_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # optimal path <5 steps; extra budget for safety
        verbosity_level=0,     # silence stdout; reasoning captured separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility: JSON-serialise arbitrary python objects for verbose output
# ---------------------------------------------------------------------------

def _serialise(obj: Any) -> Any:  # pylint: disable=missing-return-doc
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialise(x) for x in obj]
    return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script interface
    """Execute the LLM agent and write its answer to disk."""

    parser = argparse.ArgumentParser(description="Run the finance QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call trace.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = getattr(result, "output", str(result)).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
