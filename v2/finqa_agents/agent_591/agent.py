import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required.  Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Import domain-specific tool functions (defined in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_events_for_year as _list_events_for_year,
    get_projects_by_event as _get_projects_by_event,
    get_projects_acquired_or_commenced as _get_projects_acquired_or_commenced,
    get_project_capacity as _get_project_capacity,
    get_project_country as _get_project_country,
    get_total_capacity as _get_total_capacity,
)

# ---------------------------------------------------------------------------
# Tool wrappers – add explicit *return-type* annotations required by smolagents
# ---------------------------------------------------------------------------


@tool
def list_events_for_year(year: int) -> List[Tuple[str, str]]:
    """Return every project event that occurred in *year*.

    Args:
        year: Calendar year of interest (e.g., ``2010``).

    Returns:
        A list of ``(project_name, event_type)`` tuples for that year.
    """
    return _list_events_for_year(year)


@tool
def get_projects_by_event(event_type: str, year: int) -> List[str]:
    """List projects that had a specific ``event_type`` in ``year``.

    Args:
        event_type: Type of event to search for (e.g., ``"acquired"``).
        year: Calendar year to filter on.

    Returns:
        A list of project names that match the criteria.
    """
    return _get_projects_by_event(event_type, year)


@tool
def get_projects_acquired_or_commenced(year: int) -> List[str]:
    """Return projects **either acquired or commenced operations** in *year*.

    Args:
        year: Calendar year (e.g., 2010).

    Returns:
        A list of project names meeting the criteria.
    """
    return _get_projects_acquired_or_commenced(year)


@tool
def get_project_capacity(project_name: str, record_year: Optional[int] = None) -> int:
    """Gross capacity (MW) for a single project.

    Args:
        project_name: Name of the project (case-insensitive).
        record_year: Optional year for the capacity record.  If *None*, the most
            recent historical value is used.

    Returns:
        Capacity in megawatts as an integer.
    """
    return _get_project_capacity(project_name, record_year)


@tool
def get_project_country(project_name: str) -> str:
    """Country where *project_name* is located.

    Args:
        project_name: Name of the project.

    Returns:
        Country string (e.g., ``"united kingdom"``).
    """
    return _get_project_country(project_name)


@tool
def get_total_capacity(project_names: List[str], record_year: Optional[int] = None) -> int:
    """Sum capacities of multiple projects.

    Args:
        project_names: List of project names.
        record_year: Optional year filter for the capacity records.

    Returns:
        Integer total capacity (MW) of the supplied projects.
    """
    return _get_total_capacity(project_names, record_year)


# Bundle all tool objects for easy registration with the agent ----------------
TOOLS = [
    list_events_for_year,
    get_projects_by_event,
    get_projects_acquired_or_commenced,
    get_project_capacity,
    get_project_country,
    get_total_capacity,
]


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ``ToolCallingAgent`` wired to our domain tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous budget for reasoning hops
        verbosity_level=10,    # capture intermediate steps in verbose log
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry point
    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent on the finance QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning + tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="Optional API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
