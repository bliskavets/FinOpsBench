import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_beginning_nonvested_units,
    get_net_units_for_event_type,
    compute_year_end_without_grants,
    get_total_granted_units,
    list_all_event_types_for_year,
)

###############################################################################
# 🛠️  Wrap helpers with the smolagents `@tool` decorator & rich docstrings
###############################################################################


@_make_tool
def get_beginning_nonvested_units_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return non-vested PSUs outstanding at the beginning of a fiscal year.

    Args:
        fiscal_year: The fiscal year (e.g. ``2011``).

    Returns:
        The number of non-vested performance share units outstanding at
        **January 1** of the specified fiscal year.
    """

    return get_beginning_nonvested_units(fiscal_year)


@_make_tool
def get_net_units_for_event_type_tool(fiscal_year: int, event_type: str) -> int:  # noqa: D401
    """Return the net signed units linked to a specific in-year event.

    Args:
        fiscal_year: Fiscal year (e.g. ``2011``).
        event_type: Event type string such as ``"GRANT"`` or ``"VESTING"``.

    Returns:
        The **net** number of performance share units (signed integer) that are
        associated with the given *event_type* during the specified fiscal
        year.
    """

    return get_net_units_for_event_type(fiscal_year, event_type)


@_make_tool
def compute_year_end_without_grants_tool(start_units: int, vesting_change: int) -> int:  # noqa: D401
    """Compute a hypothetical year-end balance *excluding* new grants.

    Args:
        start_units: Non-vested units outstanding at the beginning of the year.
        vesting_change: Net units that left the pool due to vesting/transfer
            events (negative number).

    Returns:
        Hypothetical non-vested balance at year-end if **no new grants** had
        occurred during the fiscal year.
    """

    return compute_year_end_without_grants(start_units, vesting_change)


@_make_tool
def get_total_granted_units_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return total PSUs granted during a fiscal year.

    Args:
        fiscal_year: Fiscal year to query (e.g. ``2011``).

    Returns:
        Total number of performance share units granted in the year.
    """

    return get_total_granted_units(fiscal_year)


@_make_tool
def list_all_event_types_for_year_tool(fiscal_year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """List every event type and its net unit impact for a fiscal year.

    Args:
        fiscal_year: Fiscal year (e.g. ``2011``).

    Returns:
        A list of ``(event_type, net_units)`` tuples covering all distinct
        events recorded for the specified fiscal year.
    """

    return list_all_event_types_for_year(fiscal_year)


###############################################################################
# Helper that wires the tools to a ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent with our domain tools."""

    tools: List[Tool] = [
        get_beginning_nonvested_units_tool,
        get_net_units_for_event_type_tool,
        compute_year_end_without_grants_tool,
        get_total_granted_units_tool,
        list_all_event_types_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Financial-analysis QA agent runner")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain answer and verbose trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": agent_result.messages,
    }
    # Use default=str to make any non-serialisable objects JSON-friendly
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
