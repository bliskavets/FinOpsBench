import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_event_types,
    get_event_type_id,
    list_years_for_event_type,
    get_events_for_year_and_type,
    calculate_annual_loss_for_type,
    get_pre_tax_annual_loss,
    accumulate_losses_for_year_range,
)

###############################################################################
# Tool wrappers – every function must have GOOGLE-STYLE docstrings so that
# *smolagents* can parse the argument metadata and build a JSON schema.
###############################################################################

@make_tool
def list_event_types_tool() -> List[str]:
    """Return all event-type names in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted list of event-type names.
    """
    return list_event_types()


@make_tool
def get_event_type_id_tool(type_name: str) -> int:
    """Return the numeric primary-key ID for an event type.

    Args:
        type_name (str): Exact name of the event type (for example
            ``"Natural Catastrophe"``).

    Returns:
        int: Primary-key identifier for *type_name*.
    """
    return get_event_type_id(type_name)


@make_tool
def list_years_for_event_type_tool(type_name: str) -> List[int]:
    """List calendar years that contain at least one event of *type_name*.

    Args:
        type_name (str): Event-type name (for example
            ``"Natural Catastrophe"``).

    Returns:
        List[int]: Sorted list of calendar years.
    """
    return list_years_for_event_type(type_name)


@make_tool
def get_events_for_year_and_type_tool(year: int, type_name: str) -> List[Tuple[str, float]]:  # noqa: E501
    """Return individual events and gross losses for *year* & *type_name*.

    Args:
        year (int): Calendar year (for example ``2011``).
        type_name (str): Event type (for example ``"Natural Catastrophe"``).

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(event_name,
        gross_loss_millions)``.
    """
    return get_events_for_year_and_type(year, type_name)


@make_tool
def calculate_annual_loss_for_type_tool(year: int, type_name: str) -> float:
    """Sum gross losses (USD millions) for events of *type_name* in *year*.

    Args:
        year (int): Calendar year of interest.
        type_name (str): Event-type name.

    Returns:
        float: Total gross loss in millions of USD.
    """
    return calculate_annual_loss_for_type(year, type_name)


@make_tool
def get_pre_tax_annual_loss_tool(year: int) -> float:
    """Fetch the pre-tax catastrophe loss for *year* (USD millions).

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Pre-tax catastrophe loss in millions of USD.
    """
    return get_pre_tax_annual_loss(year)


@make_tool
def accumulate_losses_for_year_range_tool(
    start_year: int,
    end_year: int,
    use_pre_tax_table: bool = True,
) -> float:
    """Accumulate catastrophe losses between *start_year* and *end_year*.

    Args:
        start_year (int): First year in range (inclusive).
        end_year (int): Last year in range (inclusive).
        use_pre_tax_table (bool, optional): If ``True`` (default) pull figures
            directly from the *annual_losses* table.  If ``False``, recompute
            yearly totals from individual events.

    Returns:
        float: Accumulated losses in millions of USD for the inclusive period.
    """
    return accumulate_losses_for_year_range(start_year, end_year, use_pre_tax_table=use_pre_tax_table)

###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name (str): Name of the OpenAI chat model.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Custom API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent instance ready for use.
    """

    tool_objects = [
        list_event_types_tool,
        get_event_type_id_tool,
        list_years_for_event_type_tool,
        get_events_for_year_and_type_tool,
        calculate_annual_loss_for_type_tool,
        get_pre_tax_annual_loss_tool,
        accumulate_losses_for_year_range_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the catastrophe-loss QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
