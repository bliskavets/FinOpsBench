import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

try:
    # smolagents must be installed in the execution environment
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "This script requires the `smolagents` package. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import domain-specific helpers implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – deferred import is intentional
    get_reported_net_income_millions,
    compute_net_income_change,
    list_events_for_year,
    get_event_id_by_exact_name,
    list_impacts_for_event,
    get_single_impact_amount,
)

###############################################################################
# 🔧  Wrap each helper with the @tool decorator so the LLM can invoke it       #
###############################################################################

@_tool
def get_reported_net_income_millions_tool(year: int) -> Optional[float]:
    """Return reported *net-income* for a single fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        The company’s reported net-income figure **in millions of USD** for
        the requested year, or *None* if the data is unavailable.
    """
    return get_reported_net_income_millions(year)


@_tool
def compute_net_income_change_tool(from_year: int, to_year: int) -> Optional[float]:
    """Compute the change in net income between two years.

    Args:
        from_year: Base year (earlier).
        to_year:   Comparative year (later).

    Returns:
        ``to_year − from_year`` expressed in **millions of USD**, or *None* if
        either yearly figure is missing.
    """
    return compute_net_income_change(from_year, to_year)


@_tool
def list_events_for_year_tool(year: int) -> List[Dict[str, Any]]:
    """List corporate events that occurred in a given year.

    Args:
        year: Fiscal year to query.

    Returns:
        A list of dicts where each dict has keys ``event_id``, ``name``, and
        ``category``.
    """
    return list_events_for_year(year)


@_tool
def get_event_id_by_exact_name_tool(name: str) -> Optional[int]:
    """Look up an event by *exact* name (case-insensitive).

    Args:
        name: Full, exact event name to search for.

    Returns:
        The unique ``event_id`` if found, otherwise *None*.
    """
    return get_event_id_by_exact_name(name)


@_tool
def list_impacts_for_event_tool(event_id: int) -> List[Dict[str, Any]]:
    """Retrieve **all** recorded financial impacts for a specific event.

    Args:
        event_id: Identifier obtained from one of the event-lookup tools.

    Returns:
        A list of dicts where each dict has keys ``impact_type`` and ``amount``
        (millions of USD).
    """
    return list_impacts_for_event(event_id)


@_tool
def get_single_impact_amount_tool(event_id: int, impact_type: str) -> Optional[float]:
    """Return the amount associated with one *impact_type* for an event.

    Args:
        event_id: Identifier of the event of interest.
        impact_type: Specific impact label (e.g. ``"income_tax_benefit"``).

    Returns:
        The monetary impact in **millions of USD**, or *None* if the combination
        does not exist.
    """
    return get_single_impact_amount(event_id, impact_type)


###############################################################################
# 🧠  Assemble the agent                                                      #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired with our finance tools.

    Args:
        model_name:  Identifier of the chat model (e.g. ``"gpt-3.5-turbo"``).
        api_key:     API key for the model provider (if required).
        api_base:    Optional custom base URL for self-hosted endpoints.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for ``run()``.
    """

    tools = [
        get_reported_net_income_millions_tool,
        compute_net_income_change_tool,
        list_events_for_year_tool,
        get_event_id_by_exact_name_tool,
        list_impacts_for_event_tool,
        get_single_impact_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,         # ample allowance for exploration
        verbosity_level=20,   # expose tool-call details in verbose log
        return_full_result=True,
    )


###############################################################################
# 🚀  CLI entry-point                                                         #
###############################################################################

def main():  # noqa: D401 – simple script entry-point
    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the API (optional)")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning and tool-call trace will be saved",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1⃣  Load the system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2⃣  Build and invoke the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            msg.__dict__ if hasattr(msg, "__dict__") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
