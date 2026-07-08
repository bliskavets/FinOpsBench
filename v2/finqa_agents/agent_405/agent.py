import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must exist in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_fiscal_years,
    list_business_segments,
    get_leased_floor_space_by_segment,
    get_total_floor_space_by_segment,
    aggregate_sum,
    compute_percentage,
    # Decoys – keep them to enlarge search-space, but they are not required
    get_owned_floor_space_by_segment,
    get_government_owned_space_by_segment,
)

###############################################################################
# Tool wrappers – every function MUST have a docstring that documents params  #
# in an "Args:" section so that smolagents can build a JSON schema.           #
###############################################################################

@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years present in the database."""
    return list_fiscal_years()


@_tool
def list_business_segments_tool() -> List[str]:
    """Return all business segments that contain data (excludes empty ones)."""
    return list_business_segments()


@_tool
def get_leased_by_segment_tool(year: int) -> Dict[str, float]:
    """Retrieve leased square-footage for each segment during *year*.

    Args:
        year: Fiscal year of interest, e.g. ``2010``.

    Returns:
        A mapping ``{segment_name: leased_sq_ft}`` where the values are floats
        representing **millions of square feet**.
    """
    return get_leased_floor_space_by_segment(year)


@_tool
def get_total_by_segment_tool(year: int) -> Dict[str, float]:
    """Retrieve total square-footage for each segment during *year*.

    Args:
        year: Fiscal year of interest, e.g. ``2010``.

    Returns:
        A mapping ``{segment_name: total_sq_ft}`` (floats, millions of sq-ft).
    """
    return get_total_floor_space_by_segment(year)


@_tool
def aggregate_sum_tool(values: List[float]) -> float:
    """Calculate the arithmetic sum of *values*.

    Args:
        values: A list of numeric values (floats).

    Returns:
        Sum of the supplied numbers as ``float``.
    """
    return aggregate_sum(values)


@_tool
def compute_percentage_tool(numerator: float, denominator: float, rounded: bool = True) -> float:
    """Compute ``(numerator / denominator) * 100``.

    Args:
        numerator: The dividend.
        denominator: The divisor (must not be zero).
        rounded: Whether to round the result to the nearest whole percent. Defaults to ``True``.

    Returns:
        Percentage value as ``float``. When ``rounded`` is ``True`` the result
        will be rounded to the nearest whole number.
    """
    return compute_percentage(numerator, denominator, rounded)

# ---------------------------------------------------------------------------
# Decoy tools – *not* necessary for the optimal chain-of-thought, but they    
# increase branching factor so that evaluation is more challenging.          
# ---------------------------------------------------------------------------

@_tool
def get_owned_by_segment_tool(year: int) -> Dict[str, float]:
    """Return owned square-footage per segment for *year* (decoy).

    Args:
        year: Fiscal year.

    Returns:
        Mapping ``{segment_name: owned_sq_ft}``.
    """
    return get_owned_floor_space_by_segment(year)


@_tool
def get_gov_owned_by_segment_tool(year: int) -> Dict[str, float]:
    """Return government-owned square-footage per segment for *year* (decoy).

    Args:
        year: Fiscal year.

    Returns:
        Mapping ``{segment_name: gov_owned_sq_ft}``.
    """
    return get_government_owned_space_by_segment(year)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the defined tools.

    Args:
        model_name: Identifier for the chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key: API key (if required by the provider).
        api_base: Optional custom base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_fiscal_years_tool,
        list_business_segments_tool,
        get_leased_by_segment_tool,
        get_total_by_segment_tool,
        aggregate_sum_tool,
        compute_percentage_tool,
        # decoys
        get_owned_by_segment_tool,
        get_gov_owned_by_segment_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI                                                                        #
###############################################################################

def _serialise_chat_objects(objs: List[Any]) -> List[Any]:
    """Convert chat objects to JSON-serialisable representations."""
    serialised = []
    for item in objs:
        if hasattr(item, "dict"):
            try:
                serialised.append(item.dict())
                continue
            except Exception:  # pragma: no cover – fallback to str
                pass
        serialised.append(str(item))
    return serialised


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the floor-space question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Serialise verbose payload for debugging
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_chat_objects(run_result.messages),
        "tool_calls": _serialise_chat_objects(getattr(run_result, "tool_calls", [])),
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
