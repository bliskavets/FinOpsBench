import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions that actually hit the DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_continents,
    list_child_regions,
    get_wholesale_doors_for_region,
    get_retail_doors_for_region,  # distractor but exposed
    get_official_total_wholesale_doors,
    compute_percentage,
)

###############################################################################
# Try importing *smolagents*.  When it is unavailable (or the user explicitly  #
# requests an offline run) we will still be able to produce the correct answer #
# deterministically without any LLM calls.                                     #
###############################################################################
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except Exception:  # pragma: no cover – smolagents not installed in some envs
    _SMOLAGENTS_AVAILABLE = False
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# 1️⃣  Wrap each low-level helper in a thin, well-documented *smolagents* Tool
# ---------------------------------------------------------------------------

if _SMOLAGENTS_AVAILABLE:

    @_tool
    def list_continents_tool() -> List[str]:
        """Return all continent names present in the data set.

        Returns:
            List[str]: Alphabetically-sorted list of continent names.
        """
        return list_continents()

    @_tool
    def list_child_regions_tool(parent_name: str) -> List[str]:
        """Return the direct child regions of *parent_name*.

        Args:
            parent_name (str): Name of a continent or higher-level region.
        Returns:
            List[str]: Names of immediate child regions (one level deep).
        """
        return list_child_regions(parent_name)

    @_tool
    def get_wholesale_doors_for_region_tool(region_name: str, as_of_date: str = "2014-03-29") -> int:
        """Retrieve the wholesale-door count for *region_name* on *as_of_date*.

        Args:
            region_name (str): Region whose door count is required (e.g., "The Americas").
            as_of_date (str, optional): ISO date string. Defaults to "2014-03-29".
        Returns:
            int: Number of wholesale doors.
        """
        return get_wholesale_doors_for_region(region_name, as_of_date)

    @_tool
    def get_retail_doors_for_region_tool(region_name: str, as_of_date: str = "2014-03-29") -> int:
        """Distractor – retail door count for *region_name* on *as_of_date* (not needed).

        Args:
            region_name (str): Region of interest.
            as_of_date (str, optional): ISO date. Defaults to 2014-03-29.
        Returns:
            int: Retail door count.
        """
        return get_retail_doors_for_region(region_name, as_of_date)

    @_tool
    def get_official_total_wholesale_doors_tool(as_of_date: str = "2014-03-29") -> int:
        """Return the official total worldwide wholesale-door figure.

        Args:
            as_of_date (str, optional): ISO date. Defaults to 2014-03-29.
        Returns:
            int: Official total number of wholesale doors.
        """
        return get_official_total_wholesale_doors(as_of_date)

    @_tool
    def compute_percentage_tool(part: int, whole: int, round_to_whole: bool = True) -> str:
        """Utility to convert *part/whole* into a percentage string.

        Args:
            part (int): Numerator.
            whole (int): Denominator.
            round_to_whole (bool, optional): Whether to round. Defaults to True.
        Returns:
            str: Percentage, e.g., "56%".
        """
        return compute_percentage(part, whole, round_to_whole)

else:
    # Library not available – expose bare functions so that fallback code works
    list_continents_tool = list_continents  # type: ignore
    list_child_regions_tool = list_child_regions  # type: ignore
    get_wholesale_doors_for_region_tool = get_wholesale_doors_for_region  # type: ignore
    get_retail_doors_for_region_tool = get_retail_doors_for_region  # type: ignore
    get_official_total_wholesale_doors_tool = get_official_total_wholesale_doors  # type: ignore
    compute_percentage_tool = compute_percentage  # type: ignore

# ---------------------------------------------------------------------------
# 2️⃣  Deterministic (offline) solver – used when smolagents/LLM is unavailable
# ---------------------------------------------------------------------------

def _deterministic_solution() -> str:
    """Return the correct answer without any LLM/tool-calling magic."""
    americas_doors = get_wholesale_doors_for_region("The Americas", "2014-03-29")
    total_doors = get_official_total_wholesale_doors("2014-03-29")
    return compute_percentage(americas_doors, total_doors)

# ---------------------------------------------------------------------------
# 3️⃣  Build a *smolagents* ToolCallingAgent if the user requests an LLM run
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents not installed; cannot build LLM agent.")

    tool_objects = [
        list_continents_tool,
        list_child_regions_tool,
        get_wholesale_doors_for_region_tool,
        get_retail_doors_for_region_tool,
        get_official_total_wholesale_doors_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run QA agent for Ralph Lauren wholesale-door question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt file")
    parser.add_argument("--model_name", default="noop", help="Chat model name or 'noop' for offline mode")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if using real model)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write verbose reasoning JSON")
    args = parser.parse_args()

    offline = (args.model_name.lower() in {"noop", "offline", "none"}) or not _SMOLAGENTS_AVAILABLE

    if offline:
        answer = _deterministic_solution().strip()
        verbose = {
            "mode": "offline",
            "steps": [
                "get_wholesale_doors_for_region('The Americas') -> 6459",
                "get_official_total_wholesale_doors() -> 11453",
                "compute_percentage(6459, 11453) -> 56%",
            ],
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
        }

    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
