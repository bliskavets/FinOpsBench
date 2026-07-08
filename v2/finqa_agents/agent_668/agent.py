import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_settlement_events,
    get_available_component_types,
    list_components_of_event,
    get_principal_amount,
    sum_principal_by_jurisdiction,
    total_interest_by_year,
    total_penalty_by_year,
    get_jurisdictions,
)

###############################################################################
# Wrapper layer – convert plain Python callables into smolagents Tool objects
###############################################################################


@_make_tool
def list_settlement_events_tool(year: int) -> List[Tuple[int, str, str]]:
    """Return basic information for every settlement event in a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. 2009).

    Returns:
        A list of tuples ``(id, jurisdiction, description)`` ordered by the
        internal identifier.  Each tuple corresponds to one settlement event.
    """
    return list_settlement_events(year)


@_make_tool
def get_available_component_types_tool() -> List[str]:
    """List the different monetary component types recorded in the database.

    Returns:
        A list of component-type names such as ``["principal", "interest", "penalty"]``.
    """
    return get_available_component_types()


@_make_tool
def list_components_of_event_tool(settlement_id: int) -> List[Tuple[str, float]]:
    """Retrieve all monetary components attached to a settlement event.

    Args:
        settlement_id: Primary-key identifier of the settlement event obtained
            via ``list_settlement_events_tool``.

    Returns:
        A list of pairs ``(component_type, amount_million)`` giving the amount
        of each component for the specified settlement.
    """
    return list_components_of_event(settlement_id)


@_make_tool
def get_principal_amount_tool(settlement_id: int) -> float:
    """Return only the *principal* component amount of a settlement event.

    Args:
        settlement_id: Identifier of the settlement event.

    Returns:
        The principal amount expressed in millions of USD.
    """
    return get_principal_amount(settlement_id)


@_make_tool
def sum_principal_by_jurisdiction_tool(year: int, jurisdiction: str) -> float:
    """Aggregate principal amounts for a specific jurisdiction in a year.

    Args:
        year: Fiscal year (e.g. 2009).
        jurisdiction: Jurisdiction name, case-insensitive (e.g. ``"federal"``).

    Returns:
        The sum of principal components (in millions) for the chosen
        jurisdiction and year.  Returns *0.0* if no matching records exist.
    """
    return sum_principal_by_jurisdiction(year, jurisdiction)


# ---------------------------------------------------------------------------
# The following two tools are **distractors** – they are not required to solve
# the task, but they make the environment richer.
# ---------------------------------------------------------------------------

@_make_tool
def total_interest_by_year_tool(year: int) -> float:
    """Return the total *interest* components for a given year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Sum of interest components (in millions) for the provided year.
    """
    return total_interest_by_year(year)


@_make_tool
def total_penalty_by_year_tool(year: int) -> float:
    """Return the total *penalty* components for a given year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Sum of penalty components (in millions) for the provided year.
    """
    return total_penalty_by_year(year)


@_make_tool
def get_jurisdictions_tool() -> List[str]:
    """Return the list of jurisdiction names present in the dataset.

    Returns:
        A list of jurisdiction strings (e.g. ``["federal", "state", "local"]``).
    """
    return get_jurisdictions()


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired up with the above wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the model provider (usually OpenAI).
        api_base:   Optional non-standard API base URL.

    Returns:
        A ready-to-use ToolCallingAgent configured with our domain tools.
    """

    tools = [
        list_settlement_events_tool,
        get_available_component_types_tool,
        list_components_of_event_tool,
        get_principal_amount_tool,
        sum_principal_by_jurisdiction_tool,
        total_interest_by_year_tool,  # distractor
        total_penalty_by_year_tool,   # distractor
        get_jurisdictions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # useful for debugging & guarding against loops
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – orchestrates prompt loading, agent execution & persistence
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative docstring is fine here
    """Run the LLM agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="LLM agent that answers the unrecognised-tax-benefit question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the plain-text system prompt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Optional non-standard API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert message objects (which are Pydantic BaseModels) into plain dicts
    messages_serialisable = [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages]
    verbose_payload = {
        "output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()