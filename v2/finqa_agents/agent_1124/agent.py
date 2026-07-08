import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents (tool-calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # orchestrator
    from smolagents.models import OpenAIModel  # LLM wrapper (OpenAI-compatible)
    from smolagents.tools import tool as _make_tool  # decorator that exposes a
    # Python function as a JSON-schema-aware callable tool for the agent.
except ImportError as exc:  # pragma: no cover – the eval environment provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset (step-6)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_units_by_segment,
    get_segment_name_for_unit,
    get_impairment_event_dates,
    get_impairment_charge,
    get_remaining_goodwill,
    compute_pre_impairment_goodwill,
    get_total_impairment_for_unit,
)

###############################################################################
#  Tool wrappers – each function is decorated so the LLM can invoke it         #
###############################################################################


@_make_tool
def list_reporting_units_by_segment_tool(segment_name: str) -> List[str]:
    """Return names of *all* reporting units in a given operating segment.

    Args:
        segment_name: The exact name of the operating segment (e.g.,
            "Resource Industries").

    Returns:
        A list of reporting-unit names that belong to *segment_name* sorted in
        case-insensitive alphabetical order.
    """

    return list_reporting_units_by_segment(segment_name)


@_make_tool
def get_segment_name_for_unit_tool(unit_name: str) -> str:
    """Return the operating-segment to which a reporting unit belongs.

    Args:
        unit_name: Human-readable reporting-unit name, for example
            "Surface Mining & Technology".

    Returns:
        The name of the operating segment that owns *unit_name*.
    """

    return get_segment_name_for_unit(unit_name)


@_make_tool
def get_impairment_event_dates_tool(unit_name: str, only_positive: bool = False) -> List[str]:
    """List the dates on which goodwill-impairment events were recorded.

    Args:
        unit_name: The reporting unit we are interested in.
        only_positive: If *True* filter out events whose impairment charge is
            zero, returning only events that recognised a *positive* charge.

    Returns:
        A chronologically sorted list (ISO-8601 strings) of impairment event
        dates for *unit_name* that satisfy the *only_positive* constraint.
    """

    return get_impairment_event_dates(unit_name, only_positive)


@_make_tool
def get_impairment_charge_tool(unit_name: str, event_date: str) -> int:
    """Return the goodwill impairment charge for a specific event.

    Args:
        unit_name: Reporting-unit name.
        event_date: Date of the impairment event (YYYY-MM-DD).

    Returns:
        The impairment charge in *millions* of U.S. dollars recorded for the
        event.
    """

    return get_impairment_charge(unit_name, event_date)


@_make_tool
def get_remaining_goodwill_tool(unit_name: str, event_date: str) -> int:
    """Return the *post-impairment* goodwill balance for a specific event.

    Args:
        unit_name: Reporting-unit name.
        event_date: Date of the impairment event (YYYY-MM-DD).

    Returns:
        Goodwill remaining *after* the impairment (millions of USD).
    """

    return get_remaining_goodwill(unit_name, event_date)


@_make_tool
def compute_pre_impairment_goodwill_tool(
    impairment_charge_millions: int,
    remaining_goodwill_millions: int,
) -> int:
    """Compute goodwill *immediately before* an impairment event.

    Args:
        impairment_charge_millions: The impairment charge recognised (millions
            USD).
        remaining_goodwill_millions: The goodwill that *remained* after the
            charge (millions USD).

    Returns:
        The goodwill balance (millions USD) that existed *prior* to recording
        the impairment.
    """

    return compute_pre_impairment_goodwill(impairment_charge_millions, remaining_goodwill_millions)


# Distractor tool – available but *not* needed for the optimal reasoning path.
@_make_tool
def get_total_impairment_for_unit_tool(unit_name: str) -> int:
    """Return the cumulative impairment charge for a reporting unit.

    Args:
        unit_name: Reporting-unit name.

    Returns:
        Sum of all impairment charges (millions USD) ever recognised for
        *unit_name*.
    """

    return get_total_impairment_for_unit(unit_name)

###############################################################################
#                      Agent construction helper                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ToolCallingAgent instance.

    The agent is configured with:
    • The callable tool wrappers defined above.
    • An OpenAI-compatible chat model specified via CLI arguments.
    • A modest *max_steps* budget to prevent runaway executions.
    """

    tools = [
        list_reporting_units_by_segment_tool,
        get_segment_name_for_unit_tool,
        get_impairment_event_dates_tool,
        get_impairment_charge_tool,
        get_remaining_goodwill_tool,
        compute_pre_impairment_goodwill_tool,
        get_total_impairment_for_unit_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # optimal solution needs ~4 steps; leave headroom
        verbosity_level=1,  # concise runtime logs
        return_full_result=True,
    )

###############################################################################
#                                CLI wrapper                                  #
###############################################################################

def _serialise_messages(messages):
    """Convert ChatMessage-like objects to JSON-serialisable dicts."""

    serialised = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        serialised.append({"role": role, "content": content}) if role and content else serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401
    """Run the tool-enabled LLM agent and save its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the goodwill-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model endpoint (if non-default)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_run = agent.run(system_prompt)
    final_answer: str = agent_run.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(agent_run.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
