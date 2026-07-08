import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Third-party dependency (provided in evaluation environment): smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – will be present in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_region_id_by_name,
    get_facility_type_id_by_name,
    get_square_feet_millions,
    convert_ratio_to_percentage,
    list_region_groups,
    get_years_with_metrics,
)

###############################################################################
# Tool wrappers – every function from *tools_augmented* is wrapped so that the
# agent can invoke it via the OpenAI tool-calling interface.  Each wrapper’s
# docstring contains explicit *Args* / *Returns* sections because *smolagents*
# parses the docstring to build a JSON schema; omission of parameter
# descriptions will raise a DocstringParsingException (which is what caused the
# previous run to fail).
###############################################################################


@_tool
def get_region_id_by_name_tool(region_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a geographic *region*.

    Args:
        region_name: Human-readable region name (case-insensitive), e.g.
            "United States" or "Germany".
    Returns:
        Integer primary-key of the matching region in the database.
    """

    return get_region_id_by_name(region_name)


@_tool
def get_facility_type_id_by_name_tool(type_name: str) -> int:  # noqa: D401,E501
    """Return the internal identifier for a *facility type*.

    Args:
        type_name: Facility-type label such as "owned", "leased", or "total"
            (case-insensitive).
    Returns:
        Integer primary-key of the matching facility-type record.
    """

    return get_facility_type_id_by_name(type_name)


@_tool
def get_square_feet_millions_tool(
    region_id: int, facility_type_id: int, year: int
) -> float:  # noqa: D401,E501
    """Retrieve facility floor-space (in *millions* of sq ft).

    Args:
        region_id: Primary-key of the geographic region.
        facility_type_id: Primary-key of the facility-type (owned / leased / total).
        year: Fiscal year of interest (e.g., 2016).
    Returns:
        Floating-point number representing square feet in *millions*.
    """

    return get_square_feet_millions(region_id, facility_type_id, year)


@_tool
def convert_ratio_to_percentage_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> str:  # noqa: D401,E501
    """Convert a ratio into a percentage string.

    Args:
        numerator: The numerator of the ratio.
        denominator: The denominator of the ratio.
        decimals: Number of decimal places to include in the formatted result
            (default = 1).
    Returns:
        Percentage string, e.g., "92.6%".
    """

    return convert_ratio_to_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tool wrappers (not needed for the optimal plan)
# ---------------------------------------------------------------------------


@_tool
def list_region_groups_tool() -> Dict[str, List[str]]:  # noqa: D401
    """List region groups and their member regions.

    Returns:
        Mapping where each key is a *region_group* label (e.g., "Europe") and
        each value is the list of region names that belong to that group.
    """

    return list_region_groups()


@_tool
def get_years_with_metrics_tool(region_id: int) -> List[int]:  # noqa: D401,E501
    """Return years for which metrics exist for the supplied region.

    Args:
        region_id: Primary-key of the geographic region.
    Returns:
        Sorted list of fiscal years (integers) for which the database contains
        metrics for *region_id*.
    """

    return get_years_with_metrics(region_id)


###############################################################################
# Agent construction helper
###############################################################################

def build_agent(
    model_name: str, api_key: Optional[str], api_base: Optional[str]
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key: OpenAI API key (if required in the execution environment).
        api_base: Optional custom base URL for the OpenAI-compatible endpoint.
    Returns:
        Configured ToolCallingAgent ready to process the system prompt.
    """

    tool_objects = [
        get_region_id_by_name_tool,
        get_facility_type_id_by_name_tool,
        get_square_feet_millions_tool,
        convert_ratio_to_percentage_tool,
        list_region_groups_tool,
        get_years_with_metrics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – invoked by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and write outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the facilities-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer (trim whitespace)
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose reasoning & message history for debugging
    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
