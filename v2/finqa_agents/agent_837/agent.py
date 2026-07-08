import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – required in the eval environment
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (live in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquired_companies,
    list_reporting_units_for_company,
    get_goodwill_allocations_for_company,
    sum_amounts,
    calculate_absolute_difference,
    # ➜ Distractor helpers – exposed as extra tools
    get_total_goodwill_for_segment,
    list_all_reporting_units,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################
# Every wrapper is decorated with `@_tool` so that *smolagents* can expose it
# to the underlying LLM.  Doc-strings are mandatory to describe signature.
###############################################################################


@_tool
def list_all_acquired_companies_tool() -> List[str]:
    """Return every company name that exists in the *acquisitions* table.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """
    return list_all_acquired_companies()


@_tool
def list_reporting_units_for_company_tool(company_name: str) -> List[str]:
    """List the reporting units that received goodwill from a given company.

    Args:
        company_name (str): Exact (case-insensitive) acquisition name, e.g. "Firth Rixson".

    Returns:
        List[str]: Reporting-unit names linked to *company_name*.
    """
    return list_reporting_units_for_company(company_name)


@_tool
def get_goodwill_allocations_for_company_tool(company_name: str) -> Dict[str, int]:
    """Get the goodwill allocation breakdown for an acquisition.

    Args:
        company_name (str): Target company whose goodwill figures are needed.

    Returns:
        Dict[str, int]: Mapping ``{reporting_unit_name: amount_in_millions}``.
    """
    return get_goodwill_allocations_for_company(company_name)


@_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Sum a list of integers.

    Args:
        amounts (List[int]): Individual values to add.

    Returns:
        int: Arithmetic total of *amounts* (0 if list is empty).
    """
    return sum_amounts(amounts)


@_tool
def calculate_absolute_difference_tool(a: int, b: int) -> int:
    """Compute the absolute difference ``|a − b|``.

    Args:
        a (int): First operand.
        b (int): Second operand.

    Returns:
        int: Non-negative difference between *a* and *b*.
    """
    return calculate_absolute_difference(a, b)

###############################################################################
#                Supplementary / distraction tools (decoys)                  #
###############################################################################


@_tool
def get_total_goodwill_for_segment_tool(segment_name: str) -> int:
    """Return the total goodwill allocated to a segment (decoy tool).

    Args:
        segment_name (str): Segment name, e.g. "Engineered Products and Solutions".

    Returns:
        int: Sum of goodwill for *segment_name*.
    """
    return get_total_goodwill_for_segment(segment_name)


@_tool
def list_all_reporting_units_tool() -> List[str]:
    """Return every reporting unit stored in the database (decoy tool).

    Returns:
        List[str]: Alphabetically-sorted reporting-unit names.
    """
    return list_all_reporting_units()


# ---------------------------------------------------------------------------
# Utility – build the ToolCallingAgent wired to our wrappers
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* instance.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Alternative base URL (Azure, local proxy, etc.).

    Returns:
        ToolCallingAgent: Ready-to-use agent connected to our toolset.
    """

    tool_objects = [
        list_all_acquired_companies_tool,
        list_reporting_units_for_company_tool,
        get_goodwill_allocations_for_company_tool,
        sum_amounts_tool,
        calculate_absolute_difference_tool,
        # Distractors
        get_total_goodwill_for_segment_tool,
        list_all_reporting_units_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # rich trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – executed only as a script
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the goodwill-difference QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LM provider (if required)")
    parser.add_argument("--api_base", default=None, help="Override API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    # Build a verbose trace dict in a way that is compatible with the current
    # smolagents return type (may not expose `.to_dict()`).
    verbose_dict = {"output": final_answer}
    if hasattr(result, "messages"):
        # Convert messages to string representation for easy JSON serialisation
        verbose_dict["messages"] = [str(m) for m in result.messages]
    if hasattr(result, "intermediate_steps"):
        verbose_dict["intermediate_steps"] = result.intermediate_steps  # already JSON-serialisable

    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2))


if __name__ == "__main__":
    main()
