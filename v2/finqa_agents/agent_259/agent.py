import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – caught by evaluation harness
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic layer (augmented version) – **already implemented**
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    list_metric_names_for_period,
    get_metric_value,
    calculate_percentage_change,
    list_share_repurchase_programs,
    get_authorized_amount_after,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################
# NOTE ▸ smolagents introspects the docstring to auto-generate JSON schemas for
#        the function arguments.  Therefore **every parameter** *must* have a
#        corresponding `Args:` / `Parameters` section entry.
###############################################################################


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels currently stored in the database."""

    return list_period_labels()


@_make_tool
def list_metric_names_for_period_tool(period_label: str) -> List[str]:
    """List every metric name recorded for *period_label*.

    Args:
        period_label: The exact textual period label (as returned by
            `list_period_labels_tool`).

    Returns:
        A list with the metric names (e.g. ``[\"effective_price_per_share\", ...]``).
    """

    return list_metric_names_for_period(period_label)


@_make_tool
def get_metric_value_tool(period_label: str, metric_name: str) -> Optional[float]:
    """Retrieve the numeric value of *metric_name* for *period_label*.

    Args:
        period_label: Period label string obtained from `list_period_labels_tool`.
        metric_name:  Exact metric name obtained from
            `list_metric_names_for_period_tool`.

    Returns:
        The metric value as a float, or ``None`` if that (period, metric)
        combination is absent.
    """

    return get_metric_value(period_label, metric_name)  # type: ignore[return-value]


@_make_tool
def calculate_percentage_change_tool(old_price: float, new_price: float, decimal_places: int = 1) -> str:  # noqa: E501
    """Calculate the percentage change from *old_price* to *new_price*.

    Args:
        old_price:       Original value (denominator).
        new_price:       New value (numerator).
        decimal_places:  Number of decimal places to round the result to.

    Returns:
        A human-readable string such as ``"23.3%"``.
    """

    return calculate_percentage_change(old_price, new_price, decimal_places)


# ---------------------------------------------------------------------------
# The following two tools are *decoys* – they are unrelated to the optimal
# solution but are exposed to increase the action space.
# ---------------------------------------------------------------------------


@_make_tool
def list_share_repurchase_programs_tool() -> List[Dict[str, float]]:  # type: ignore[type-arg]
    """Return all share-repurchase program announcements. (Decoy)"""

    return list_share_repurchase_programs()


@_make_tool
def get_authorized_amount_after_tool(date_iso: str) -> List[Tuple[str, float]]:
    """Return repurchase programs announced *after* ``date_iso``. (Decoy)

    Args:
        date_iso: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        A list of tuples ``(announced_on, authorized_amount)``.
    """

    return get_authorized_amount_after(date_iso)


###############################################################################
#                               Agent factory                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the finance toolset.

    Args:
        model_name: OpenAI model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    OpenAI API key (or compatible vendor key).
        api_base:   Alternative API base URL (optional).

    Returns:
        Configured `ToolCallingAgent` instance.
    """

    tool_objects = [
        list_period_labels_tool,
        list_metric_names_for_period_tool,
        get_metric_value_tool,
        calculate_percentage_change_tool,
        list_share_repurchase_programs_tool,
        get_authorized_amount_after_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
#                                 CLI                                        #
###############################################################################

def main() -> None:
    """Run the LLM-powered agent and save its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to store the verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent & execute
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    # Result is normally serialisable via `.dict()`, but we add a safety net.
    try:
        serialisable: Dict = result.dict()  # type: ignore[attr-defined]
    except Exception:
        serialisable = {
            "output": getattr(result, "output", None),
            "messages": str(getattr(result, "messages", "")),
        }
    Path(args.output_verbose).write_text(json.dumps(serialisable, indent=2))


if __name__ == "__main__":
    main()
