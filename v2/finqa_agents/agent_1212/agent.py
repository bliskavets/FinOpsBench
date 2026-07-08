import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – must be present in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent                          # type: ignore
    from smolagents.models import OpenAIModel                         # type: ignore
    from smolagents.tools import tool as _tool                        # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions – implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_segment_id,
    get_segment_children,
    get_financial_amount,
    get_amount_for_segment,
    list_all_segments,
    get_random_year_revenue,
    calculate_percentage,
)

###############################################################################
# Tool wrappers – every wrapper **must** have a return-type annotation so that
# *smolagents* can auto-generate the JSON schema expected by the OpenAI API.
###############################################################################


@_tool
def lookup_segment_id_tool(name: str) -> int:
    """Return the numeric **segment_id** for a segment name.

    Args:
        name: Human-readable segment name (e.g., "Merchant Services").

    Returns:
        The integer *segment_id* associated with *name*.
    """
    return lookup_segment_id(name)


@_tool
def get_segment_children_tool(parent_name: str) -> List[str]:
    """List the direct child segments that roll up to *parent_name*.

    Args:
        parent_name: Name of the parent segment (e.g., "Merchant Services").

    Returns:
        A list of child-segment names ordered alphabetically.
    """
    return get_segment_children(parent_name)


@_tool
def get_financial_amount_tool(year: int, segment_id: int) -> int:
    """Fetch the revenue amount (in thousands USD) for a segment in a year.

    Args:
        year: Fiscal year (e.g., 2006).
        segment_id: Numeric segment identifier obtained via *lookup_segment_id*.

    Returns:
        Revenue for *(year, segment_id)* expressed in thousands of USD.
    """
    return get_financial_amount(year, segment_id)


@_tool
def get_amount_for_segment_tool(year: int, segment_name: str) -> int:
    """Convenience wrapper that retrieves revenue by *name* instead of *id*.

    Args:
        year: Fiscal year (e.g., 2006).
        segment_name: Human-readable segment name.

    Returns:
        Revenue for *(year, segment_name)* expressed in thousands of USD.
    """
    return get_amount_for_segment(year, segment_name)


@_tool
def list_all_segments_tool() -> List[str]:
    """Return every segment name defined in the catalogue (mostly noise).

    Returns:
        Alphabetically-sorted list of all segment names.
    """
    return list_all_segments()


@_tool
def get_random_year_revenue_tool(segment_name: str) -> Tuple[int, int]:
    """Return a random ``(year, revenue)`` pair for *segment_name* (decoy).

    Args:
        segment_name: Human-readable segment name.

    Returns:
        A tuple *(year, amount_thousands)* chosen at random from the history.
    """
    return get_random_year_revenue(segment_name)


@_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to_whole: bool = True) -> str:
    """Convert two numbers into a percentage string (e.g., "87%").

    Args:
        numerator: The part value.
        denominator: The whole value.
        round_to_whole: If *True*, round to the nearest whole percent.

    Returns:
        Percentage formatted as a string, such as "87%".
    """
    return calculate_percentage(numerator, denominator, round_to_whole=round_to_whole)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our finance-domain tools."""

    tools = [
        lookup_segment_id_tool,
        get_segment_children_tool,
        get_financial_amount_tool,
        get_amount_for_segment_tool,
        list_all_segments_tool,
        get_random_year_revenue_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM agent and persist both answer and verbose transcript."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key, if required")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "output": final_answer,
        "messages": str(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
