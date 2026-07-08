import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool  # decorator to wrap funcs as Tools

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_award_types,
    list_years_for_award_type,
    get_intrinsic_value_bln,
    get_intrinsic_value_mln,
    list_years_for_stock_options,
    sum_intrinsic_values_bln,
)

###############################################################################
# 1.  Wrap every domain function with the @tool decorator so smolagents can
#     expose them to the LLM.  Each wrapper contains a *rich* docstring so that
#     a JSON schema for the arguments/return-value can be derived automatically.
###############################################################################

@_tool
def list_award_types_tool() -> List[str]:
    """Return every equity-compensation *award type* recognised by the database.

    Args:
        None
    Returns:
        A list of award-type names sorted alphabetically.
    """

    return list_award_types()


@_tool
def list_years_for_award_type_tool(award_type_name: str) -> List[int]:
    """List the fiscal years that have intrinsic-value disclosures for an award type.

    Args:
        award_type_name: The exact name of the award type to query (case-insensitive).
    Returns:
        A list of years (descending order) for which intrinsic-value data exists.
    """

    return list_years_for_award_type(award_type_name)


@_tool
def get_intrinsic_value_bln_tool(award_type_name: str, year: int) -> float:
    """Fetch the intrinsic value (in **billions of USD**) for a given award type & year.

    Args:
        award_type_name: The award-type name (case-insensitive).
        year: Calendar year whose vested intrinsic value is requested (e.g., 2016).
    Returns:
        Intrinsic value expressed in *billions* of USD.
    """

    return get_intrinsic_value_bln(award_type_name, year)


@_tool
def get_intrinsic_value_mln_tool(award_type_name: str, year: int) -> float:
    """Fetch the intrinsic value but converted to **millions of USD** (distractor).

    Args:
        award_type_name: The award-type name (case-insensitive).
        year: Calendar year (e.g., 2016).
    Returns:
        Intrinsic value expressed in *millions* of USD.
    """

    return get_intrinsic_value_mln(award_type_name, year)


@_tool
def list_years_for_stock_options_tool() -> List[int]:
    """Convenience helper that returns years available for *stock_options* (distractor).

    Args:
        None
    Returns:
        A list of years for which intrinsic-value figures exist for stock options.
    """

    return list_years_for_stock_options()


@_tool
def sum_intrinsic_values_bln_tool(award_type_name: str, years: List[int]) -> float:
    """Sum intrinsic values (billions) across multiple years for a given award type.

    Args:
        award_type_name: Award-type name (case-insensitive).
        years: A list of calendar years whose intrinsic values will be aggregated.
    Returns:
        The total intrinsic value, in *billions* of USD, for the provided years.
    """

    return sum_intrinsic_values_bln(award_type_name, years)


# All Tool objects to expose to the agent
TOOLS: List[Tool] = [
    list_award_types_tool,
    list_years_for_award_type_tool,
    get_intrinsic_value_bln_tool,
    get_intrinsic_value_mln_tool,
    list_years_for_stock_options_tool,
    sum_intrinsic_values_bln_tool,
]

###############################################################################
# 2.  Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up to the tool list above.

    Args:
        model_name: Name/ID of the chat model.
        api_key:    Provider API key (if required).
        api_base:   Optional custom base URL for the API.
        max_steps:  Maximum number of thought/tool-use iterations allowed.
    Returns:
        An initialised ToolCallingAgent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # high verbosity so reasoning chain is captured
        return_full_result=True,
    )

###############################################################################
# 3.  Utility: JSON-serialise `result.messages` (they contain ChatMessage objects
#     which are *not* natively serialisable by `json.dumps`).  We degrade to a
#     simple string representation for each message which is perfectly adequate
#     for debugging / grading.
###############################################################################

def _serialise_messages(raw_msgs: Any) -> List[str]:  # noqa: ANN401
    """Convert an arbitrary *messages* payload into a list of strings safe for JSON."""

    try:
        # If it's already a list of dicts/str, make sure each element is a str
        return [json.dumps(m) if isinstance(m, dict) else str(m) for m in raw_msgs]  # type: ignore[arg-type]
    except Exception:  # pragma: no cover – ultra-defensive fallback
        return [str(raw_msgs)]

###############################################################################
# 4.  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the synthetic finance task and store outputs."""

    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Run the agent – result has `.output` & `.messages`
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 4️⃣  Persist outputs (answer and verbose JSON)
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
