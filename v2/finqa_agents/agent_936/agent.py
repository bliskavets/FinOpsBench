import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Any

# ---------------------------------------------------------------------------
# External dependency : smolagents LLM + tool-calling framework
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluated env is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_segments_under_business_group,
    get_reported_revenue,
    get_bulk_reported_revenue,
    get_adjustments,
    sum_amounts,
    subtract,
    get_currency_effects,
)

###############################################################################
#                            TOOL WRAPPER DEFINITIONS                         #
###############################################################################
# `smolagents` inspects the docstring to build JSON schemas.  We therefore use
# Google-style *Args* / *Returns* sections for guaranteed compatibility.
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every revenue-generating segment contained in the database.

    Returns:
        List[str]: Ordered list of segment names, e.g. `["Treasury Services", "Investor Services", …]`.
    """
    return list_all_segments()


@_make_tool
def get_segments_under_business_group_tool(group_name: str) -> List[str]:
    """Get all segments that roll-up to a higher-level business group.

    Args:
        group_name (str): Name of the business group (case-insensitive). Example: "Total Treasury & Securities Services".

    Returns:
        List[str]: Constituent segment names. Returns an empty list if the mapping is not defined.
    """
    return get_segments_under_business_group(group_name)


@_make_tool
def get_reported_revenue_tool(year: int, segment_name: str) -> Optional[int]:
    """Fetch the officially reported revenue for a single segment and year.

    Args:
        year (int): Fiscal year (e.g. `2003`).
        segment_name (str): Segment whose revenue is requested.

    Returns:
        Optional[int]: Reported amount in millions of USD, or **None** if no value exists.
    """
    return get_reported_revenue(year, segment_name)


@_make_tool
def get_bulk_reported_revenue_tool(year: int, segment_list: List[str]) -> List[Tuple[str, int]]:
    """Fetch reported revenue for multiple segments in one step.

    Args:
        year (int): Fiscal year (e.g. `2003`).
        segment_list (List[str]): Collection of segment names.

    Returns:
        List[Tuple[str, int]]: Tuples of `(segment_name, reported_amount)` for every segment found.
    """
    return get_bulk_reported_revenue(year, segment_list)


@_make_tool
def get_adjustments_tool(year: int, adjustment_type: Optional[str] = None) -> List[Tuple[Optional[str], str, int]]:
    """Retrieve revenue adjustments (e.g., special gains) for a given year.

    Args:
        year (int): Fiscal year (e.g. `2003`).
        adjustment_type (Optional[str], optional): If provided (e.g. `"special_gain"`), filters the results to that type. Defaults to `None`.

    Returns:
        List[Tuple[Optional[str], str, int]]: Each tuple is `(segment_name_or_None, description, amount_millions)`.
    """
    return get_adjustments(year, adjustment_type)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        amounts (List[int]): Numbers to be added.

    Returns:
        int: Sum of the supplied values.
    """
    return sum_amounts(amounts)


@_make_tool
def subtract_tool(minuend: int, subtrahend: int) -> int:
    """Subtract one integer from another.

    Args:
        minuend (int): The number from which *subtrahend* will be subtracted.
        subtrahend (int): The number to subtract.

    Returns:
        int: Result of `minuend – subtrahend`.
    """
    return subtract(minuend, subtrahend)


@_make_tool
def get_currency_effects_tool(year: int) -> List[int]:
    """Return currency translation gains/losses for the specified year.

    Args:
        year (int): Fiscal year (e.g. `2003`).

    Returns:
        List[int]: Currency effect amounts (positive or negative).
    """
    return get_currency_effects(year)


###############################################################################
#                                AGENT FACTORY                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the ToolCallingAgent wired to every financial tool defined above.

    Args:
        model_name (str): Name of the OpenAI-compatible chat model (e.g. `"gpt-3.5-turbo-0613"`).
        api_key (Optional[str]): API key for authentication; `None` if provided via environment.
        api_base (Optional[str]): Base URL for the OpenAI-compatible endpoint, if any.

    Returns:
        ToolCallingAgent: Configured agent ready to execute the task.
    """
    tool_objects = [
        list_all_segments_tool,
        get_segments_under_business_group_tool,
        get_reported_revenue_tool,
        get_bulk_reported_revenue_tool,
        get_adjustments_tool,
        sum_amounts_tool,
        subtract_tool,
        get_currency_effects_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                   MAIN CLI                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer (plaintext)")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning transcripts")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL if using self-hosted service")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the tool-calling agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist artifacts
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()