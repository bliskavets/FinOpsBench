import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation container
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic comes from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_position_type_id,
    get_classification_stage_id,
    get_position_value_by_id,
    compute_average,
    get_unallocated_reclassified_loss,  # purely a distractor
)

###############################################################################
#                              TOOL WRAPPERS                                  #
###############################################################################


@make_tool
def list_fiscal_years_tool(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive ascending list of fiscal year labels.

    Args:
        start_year: The first fiscal year in the range (e.g., 2017).
        end_year:   The last fiscal year in the range (e.g., 2019).

    Returns:
        A list of integers representing fiscal years from *start_year* to *end_year*, inclusive.
    """
    return list_fiscal_years(start_year, end_year)


@make_tool
def get_position_type_id_tool(position_type_name: str) -> int:
    """Translate a position type name into its internal identifier.

    Args:
        position_type_name: Human-readable name, e.g. ``"net_loss_reclassified"``.

    Returns:
        Integer identifier used in the database schema.
    """
    return get_position_type_id(position_type_name)


@make_tool
def get_classification_stage_id_tool(stage_name: str) -> int:
    """Translate a classification stage name into its internal identifier.

    Args:
        stage_name: Human-readable stage label, e.g. ``"segment_operating_profit"``.

    Returns:
        Integer identifier used in the database schema.
    """
    return get_classification_stage_id(stage_name)


@make_tool
def get_position_value_by_id_tool(
    year_label: int, position_type_id: int, classification_stage_id: int
) -> float:
    """Look up the value (in millions of USD) for the specified dimensions.

    Args:
        year_label: Fiscal year of interest (e.g., 2018).
        position_type_id: Identifier from ``position_type`` table.
        classification_stage_id: Identifier from ``classification_stage`` table.

    Returns:
        Monetary amount in millions of dollars.
    """
    return get_position_value_by_id(year_label, position_type_id, classification_stage_id)


@make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a non-empty list of floats.

    Args:
        numbers: List of numeric values.

    Returns:
        Arithmetic mean of the supplied list.
    """
    return compute_average(numbers)


###############################################################################
# Distractor – not needed for optimal plan                                   #
###############################################################################


@make_tool
def get_unallocated_reclassified_loss_tool(year_label: int) -> float:
    """Return the net loss while still recorded in unallocated corporate items.

    Args:
        year_label: Fiscal year label (e.g., 2019).

    Returns:
        Loss amount (millions of USD). Note: *Not* the metric requested in the task.
    """
    return get_unallocated_reclassified_loss(year_label)


###############################################################################
#                               AGENT BUILDER                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the financial toolbox."""

    tool_objects = [
        list_fiscal_years_tool,
        get_position_type_id_tool,
        get_classification_stage_id_tool,
        get_position_value_by_id_tool,
        compute_average_tool,
        get_unallocated_reclassified_loss_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include reasoning trace in verbose output
        return_full_result=True,
    )


###############################################################################
#                              CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": agent_result.messages}, indent=2, default=str)
    )


if __name__ == "__main__":
    main()
