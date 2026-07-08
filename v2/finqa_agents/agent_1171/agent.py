import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents                                          
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The smolagents package is required to run this agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_property_types,
    search_property_types,
    count_included_properties,
    total_included_properties,
    count_all_properties_for_type,
    acquisition_year_histogram,
)

################################################################################
#                              TOOL WRAPPERS                                   #
################################################################################
# NOTE:  Each tool **must** have a full return-type annotation so that         #
#        smolagents can create the JSON schema required for function calling. #
################################################################################


@_make_tool
def list_property_types_tool() -> List[str]:
    """Return every property-type name stored in the database."""
    return list_property_types()


@_make_tool
def search_property_types_tool(keyword: str) -> List[str]:
    """Search for property types that contain the given keyword (case-insensitive).

    Args:
        keyword: Substring to search for (e.g., "outpatient").

    Returns:
        Alphabetically-sorted list of matching property-type names.
    """
    return search_property_types(keyword)


@_make_tool
def count_included_properties_tool(property_type: str, year: int = 2016) -> int:
    """Count *included* properties for a given type and fiscal year.

    Args:
        property_type: Canonical property-type label (e.g., "outpatient medical").
        year: Fiscal year. Defaults to 2016.

    Returns:
        Number of properties that belong to *property_type* **and** are
        flagged as *included* for the requested year.
    """
    return count_included_properties(property_type, year)


@_make_tool
def total_included_properties_tool(year: int = 2016) -> int:
    """Return the total number of *included* properties across all types for *year*.

    Args:
        year: Fiscal year. Defaults to 2016.

    Returns:
        Consolidated property count for the specified year.
    """
    return total_included_properties(year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def count_all_properties_for_type_tool(property_type: str) -> int:
    """Count *all* properties of a given type, ignoring inclusion flags & years.

    Args:
        property_type: Canonical property-type label.

    Returns:
        Raw number of rows in the *properties* table for the specified type.
    """
    return count_all_properties_for_type(property_type)


@_make_tool
def acquisition_year_histogram_tool(property_type: str) -> List[Tuple[int, int]]:
    """Return a histogram of acquisition years for the given property type.

    Args:
        property_type: Canonical property-type label.

    Returns:
        List of tuples ``(acquisition_year, count)`` sorted ascending by year.
    """
    return acquisition_year_histogram(property_type)


################################################################################
#                           AGENT CONSTRUCTION                                 #
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all domain tools."""

    tools: List[Tool] = [
        list_property_types_tool,
        search_property_types_tool,
        count_included_properties_tool,
        total_included_properties_tool,
        count_all_properties_for_type_tool,
        acquisition_year_histogram_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


################################################################################
#                              CLI ENTRY-POINT                                 #
################################################################################

def main() -> None:  # noqa: D401 – imperative style ok
    """Run the agent on the provided system prompt and save both answer & trace."""

    parser = argparse.ArgumentParser(description="Run the property-portion QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system-prompt text file",
    )
    parser.add_argument("--output", required=True, help="Where to write the agent's FINAL answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to the JSON file capturing the reasoning / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Fire up the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Ensure messages are JSON-serialisable; fall back to str() if needed
    try:
        json.dumps(result.messages)
        messages_payload = result.messages
    except (TypeError, OverflowError):
        messages_payload = [str(m) for m in result.messages]

    verbose_payload = {
        "output": final_answer,
        "messages": messages_payload,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()