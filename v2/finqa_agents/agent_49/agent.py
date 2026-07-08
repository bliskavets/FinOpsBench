import argparse
import json
from pathlib import Path
from typing import List, Dict, Union, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rollforward_categories,
    list_years_for_category,
    get_rollforward_value_dollars,
    dollars_to_millions,
    average,
    list_operating_segments,      # distraction
    get_segment_metric,           # distraction
)

###############################################################################
# Tool wrappers – every argument **must** be documented for smolagents to     #
# derive a JSON schema automatically.                                         #
###############################################################################

@_make_tool
def list_rollforward_categories_tool() -> List[str]:
    """Return every distinct roll-forward category name available in the DB.

    Returns:
        A list of category names (e.g. ["beginning_balance", "expense", ...]).
    """
    return list_rollforward_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List the calendar years that contain a value for a given category.

    Args:
        category_name: The roll-forward category (e.g. "beginning_balance").

    Returns:
        A list of fiscal years sorted in descending order (e.g. [2017, 2016]).
    """
    return list_years_for_category(category_name)


@_make_tool
def get_rollforward_value_dollars_tool(year: int, category_name: str) -> int:
    """Retrieve the roll-forward *amount* (in absolute dollars) for a row.

    Args:
        year:         The fiscal year (e.g. 2017).
        category_name: The roll-forward category (e.g. "beginning_balance").

    Returns:
        The numeric amount expressed in **dollars**.
    """
    return get_rollforward_value_dollars(year, category_name)


@_make_tool
def dollars_to_millions_tool(amount_dollars: Union[int, float]) -> float:
    """Convert a dollar figure into millions (rounded to nearest integer).

    Args:
        amount_dollars: A monetary amount expressed in dollars.

    Returns:
        The same amount expressed in millions of dollars.
    """
    return dollars_to_millions(amount_dollars)


@_make_tool
def average_tool(values: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: A list of numeric values.

    Returns:
        The arithmetic average of the supplied numbers.
    """
    return average(values)

# ---------------------------------------------------------------------------
# Distraction tools (not relevant for the optimal solution)                   
# ---------------------------------------------------------------------------

@_make_tool
def list_operating_segments_tool() -> List[str]:
    """Return the names of all operating segments (generally irrelevant).

    Returns:
        A list of segment names.
    """
    return list_operating_segments()


@_make_tool
def get_segment_metric_tool(segment: str, metric: str) -> float:
    """Fetch a KPI value for a given segment & metric (decoy helper).

    Args:
        segment: The operating segment name.
        metric:  The metric to retrieve (e.g. "NOI").

    Returns:
        The metric's numeric value.
    """
    return get_segment_metric(segment, metric)


###############################################################################
# Helper to construct the ToolCallingAgent                                    #
###############################################################################

def build_agent(model_name: str, *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ToolCallingAgent pre-wired with all domain tools.

    Args:
        model_name: Name/id of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (if required).
        api_base:   Alternative base URL for compatible model hosts.

    Returns:
        An instance of ToolCallingAgent ready to answer the user question.
    """

    toolset: List[Tool] = [
        list_rollforward_categories_tool,
        list_years_for_category_tool,
        get_rollforward_value_dollars_tool,
        dollars_to_millions_tool,
        average_tool,
        list_operating_segments_tool,   # noise
        get_segment_metric_tool,        # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the valuation-allowance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent --------------------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Invoke the agent -------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Messages may include objects that are not JSON serialisable; convert to str
    verbose_payload: Dict[str, Union[str, List[str]]] = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
