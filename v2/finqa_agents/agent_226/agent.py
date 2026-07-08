import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (import from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_types,
    get_all_period_labels,
    get_earliest_future_period_label,
    get_obligation_amount_for_period,
    get_total_obligation_amount,
    sample_random_period_label,
    get_average_obligation_amount,
)

###############################################################################
# 🛠️  smolagents TOOL WRAPPERS
###############################################################################

@_tool
def list_obligation_types_tool() -> List[str]:
    """Return all obligation types available in the database."""
    return list_obligation_types()


@_tool
def get_all_period_labels_tool() -> List[str]:
    """Return fiscal period labels in chronological order."""
    return get_all_period_labels()


@_tool
def get_earliest_future_period_label_tool() -> str:
    """Return the label of the earliest (upcoming) fiscal period."""
    return get_earliest_future_period_label()


@_tool
def get_obligation_amount_for_period_tool(period_label: str, obligation_type: str = "minimum") -> int:
    """Return the obligation amount for a given period and obligation type.

    Args:
        period_label: The fiscal period label to look up (e.g., "2017").
        obligation_type: The obligation type to query (default is "minimum").

    Returns:
        Amount (in thousands of USD) for the specified period / type.
    """
    return get_obligation_amount_for_period(period_label, obligation_type)


@_tool
def get_total_obligation_amount_tool(obligation_type: str = "minimum") -> int:
    """Return the total obligation amount across all periods for a given type.

    Args:
        obligation_type: The obligation type to aggregate (default "minimum").

    Returns:
        Total amount (in thousands of USD) for the specified obligation type.
    """
    return get_total_obligation_amount(obligation_type)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for optimal plan)
# ---------------------------------------------------------------------------

@_tool
def sample_random_period_label_tool() -> str:
    """Return a random fiscal period label (distractor utility)."""
    return sample_random_period_label()


@_tool
def get_average_obligation_amount_tool(obligation_type: str) -> float:
    """Return the average obligation amount for a given type across periods.

    Args:
        obligation_type: The obligation type to average.

    Returns:
        Average amount (in thousands of USD) for the specified type.
    """
    return get_average_obligation_amount(obligation_type)

###############################################################################
# 🚀  AGENT BUILDER
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up with all exposed tools."""

    tool_objects = [
        list_obligation_types_tool,
        get_all_period_labels_tool,
        get_earliest_future_period_label_tool,
        get_obligation_amount_for_period_tool,
        get_total_obligation_amount_tool,
        # distractors
        sample_random_period_label_tool,
        get_average_obligation_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 🏃‍♂️  CLI ENTRY-POINT
###############################################################################

def main() -> None:
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent that can call tools.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, str] = {
        "output": final_answer,
        "messages": str(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
