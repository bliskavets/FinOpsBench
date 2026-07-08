import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#  External dependency – the evaluation harness must provide ``smolagents``
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – handled by evaluation runtime
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_shareholder_return_event_ids,
    get_event_subcategory,
    get_cash_total_for_event_direction,
    list_event_ids_for_year,
    fetch_operational_event_ids,
    get_sum_cash_outflows_for_year,
)

###############################################################################
#  Tool wrappers exposed to the language-model agent
###############################################################################


@_tool
def fetch_shareholder_return_event_ids_tool(year: int) -> List[int]:
    """Return identifiers of *shareholder-return* events for a given year.

    Args:
        year: Calendar year (e.g., ``2012``) for which event IDs are requested.

    Returns:
        A list of integer IDs corresponding to events whose category is
        ``'shareholder_return'`` in the specified year.
    """
    return fetch_shareholder_return_event_ids(year)


@_tool
def get_event_subcategory_tool(event_id: int) -> str:
    """Return the *subcategory* (e.g. ``'dividends'``) for an event.

    Args:
        event_id: Primary-key identifier of the event (as returned by other
            tools).

    Returns:
        The textual sub-category stored for the given event – for example,
        ``'dividends'`` or ``'share_repurchases'``.
    """
    return get_event_subcategory(event_id)


@_tool
def get_cash_total_for_event_direction_tool(event_id: int, direction: str = "outflow") -> float:
    """Return the signed cash total for *event_id* filtered by *direction*.

    Args:
        event_id: Identifier of the event whose cash transactions are queried.
        direction: Either ``'outflow'`` or ``'inflow'`` – determines whether
            the returned figure is negative (cash leaving the company) or
            positive (cash entering).

    Returns:
        A signed float representing the total cash amount for the requested
        direction.  Outflows are **negative**; inflows are **positive**.
    """
    return get_cash_total_for_event_direction(event_id, direction=direction)


# ---------------------------------------------------------------------------
#  Supplementary / distracting tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_tool
def list_event_ids_for_year_tool(year: int) -> List[int]:
    """Return *all* event IDs recorded in the specified year (any category).

    Args:
        year: Calendar year whose events are to be listed.

    Returns:
        A list of integer IDs for **every** event stored in the database for
        that year.
    """
    return list_event_ids_for_year(year)


@_tool
def fetch_operational_event_ids_tool(year: int) -> List[int]:
    """Return event IDs whose category is ``'operation'`` in a given year.

    Args:
        year: Calendar year to query.

    Returns:
        A list of integer event IDs flagged as *operational* events.
    """
    return fetch_operational_event_ids(year)


@_tool
def get_sum_cash_outflows_for_year_tool(year: int) -> float:
    """Return aggregate cash outflow across **all** events for a year.

    Args:
        year: Calendar year to query (e.g., 2012).

    Returns:
        The signed sum (negative) of cash outflows for the specified year.
    """
    return get_sum_cash_outflows_for_year(year)


###############################################################################
#  Helper for constructing the ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_list: List[Tool] = [
        fetch_shareholder_return_event_ids_tool,
        get_event_subcategory_tool,
        get_cash_total_for_event_direction_tool,
        list_event_ids_for_year_tool,
        fetch_operational_event_ids_tool,
        get_sum_cash_outflows_for_year_tool,
    ]

    agent = ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=10,
        return_full_result=True,  # keep reasoning trace for debugging
    )
    return agent


###############################################################################
#  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the LLM agent on the equity-statement question."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name recognised by the backend")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Override the base URL for the model API (if needed)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results – concise answer and verbose reasoning
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "answer": agent_result.output,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
