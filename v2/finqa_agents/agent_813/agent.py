import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (https://pypi.org/project/smolagents/)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment is expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_components,
    list_segments_for_year,
    list_years_for_segment,
    get_component_square_footage,
    get_segment_total_square_footage,
    compute_company_total_for_year,
    compute_utilisation_index,  # deliberately irrelevant but exposed
)

###############################################################################
# Tool wrappers – each function **must** have full Google-style docstrings so 
# that *smolagents* can automatically generate a JSON schema from them.
###############################################################################


@make_tool
def list_components_tool() -> List[str]:
    """Return the canonical list of floor-space components.

    Returns:
        List[str]: A list with the three component names – ["owned", "leased", "gov_owned"].
    """
    return list_components()


@make_tool
def list_segments_for_year_tool(year: int) -> List[str]:
    """List business segments that have data for a specific fiscal year.

    Args:
        year (int): The fiscal year of interest (e.g. ``2013``).

    Returns:
        List[str]: Business-segment names that contain any floor-space data for *year*.
    """
    return list_segments_for_year(year)


@make_tool
def list_years_for_segment_tool(segment: str) -> List[int]:
    """List all fiscal years for which a segment has recorded floor-space data.

    Args:
        segment (str): Name of the business segment (case-insensitive).

    Returns:
        List[int]: Sorted list of years (e.g. ``[2012, 2013, 2014]``).
    """
    return list_years_for_segment(segment)


@make_tool
def get_component_square_footage_tool(segment: str, year: int, component: str) -> float:
    """Retrieve the square-footage (in millions) for a single sub-component.

    Args:
        segment (str): Business-segment name (e.g. "Missiles and Fire Control").
        year (int): Fiscal year (e.g. ``2013``).
        component (str): One of the canonical components – "owned", "leased" or "gov_owned".

    Returns:
        float: Square-footage in *millions* for the given tuple (segment, year, component).
    """
    return get_component_square_footage(segment, year, component)


@make_tool
def get_segment_total_square_footage_tool(segment: str, year: int) -> float:
    """Return total square-footage for *segment* in *year* (sum of sub-components).

    Args:
        segment (str): Business-segment name.
        year (int): Fiscal year.

    Returns:
        float: Total square-footage (in millions) aggregated across all components.
    """
    return get_segment_total_square_footage(segment, year)


@make_tool
def compute_company_total_for_year_tool(year: int) -> float:
    """Return the company-wide aggregate floor-space for the given year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Aggregate square-footage (in millions) across *all* segments for *year*.
    """
    return compute_company_total_for_year(year)


@make_tool
def compute_utilisation_index_tool(segment: str, year: int) -> float:
    """Return a synthetic utilisation KPI (not relevant for the main question).

    Args:
        segment (str): Business-segment name.
        year (int): Fiscal year.

    Returns:
        float: A fabricated utilisation index (dimensionless). Provided mainly as noise.
    """
    return compute_utilisation_index(segment, year)


TOOLS = [
    list_components_tool,
    list_segments_for_year_tool,
    list_years_for_segment_tool,
    get_component_square_footage_tool,
    get_segment_total_square_footage_tool,
    compute_company_total_for_year_tool,
    compute_utilisation_index_tool,  # distraction
]


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our domain tools.

    Args:
        model_name (str): Identifier of the OpenAI-compatible chat model.
        api_key (Optional[str]): API key/token for the model provider.
        api_base (Optional[str]): Alternate API base-URL (for Azure, local proxy, etc.).

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the floor-space QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key or compatible token")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / local gateways)")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write verbose JSON with reasoning")
    args = parser.parse_args()

    # 1️⃣ Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
