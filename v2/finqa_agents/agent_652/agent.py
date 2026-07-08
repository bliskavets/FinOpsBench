import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n        `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific, **augmented** tool functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    year_to_internal_id,
    list_metric_types,
    metric_name_to_id,
    get_share_metric_by_ids,
    compute_change,
    get_stock_options_granted,
    get_treasury_shares_repurchased,
)

# ---------------------------------------------------------------------------
# smol-agents wrappers – every docstring **must** describe all parameters so
# that the library can derive a JSON schema without errors.
# ---------------------------------------------------------------------------

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list with all fiscal years for which *any* share-metric
    data exists.

    Returns:
        List[int]: A list of calendar years such as ``[2003, 2004, 2005, …]``.
    """
    return list_available_years()


@_make_tool
def year_to_internal_id_tool(year: int) -> int:
    """Convert a calendar year to the internal primary-key identifier.

    Args:
        year (int): The calendar year, for example ``2006``.

    Returns:
        int: The internal ``year_id`` corresponding to the supplied year.
    """
    return year_to_internal_id(year)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return the names of all share-count metrics recorded in the database.

    Returns:
        List[str]: Metric names such as ``["basic", "diluted", "dilutive_effect"]``.
    """
    return list_metric_types()


@_make_tool
def metric_name_to_id_tool(metric_name: str) -> int:
    """Translate a human-readable metric name into its internal identifier.

    Args:
        metric_name (str): The metric name of interest (e.g. ``"diluted"``).

    Returns:
        int: The internal ``metric_type_id`` for the given metric name.
    """
    return metric_name_to_id(metric_name)


@_make_tool
def get_share_metric_by_ids_tool(year_id: int, metric_type_id: int) -> float:
    """Fetch a share-count metric value addressed by composite keys.

    Args:
        year_id (int): Internal identifier for the fiscal year.
        metric_type_id (int): Internal identifier for the metric type (e.g. diluted).

    Returns:
        float: The metric value, expressed in millions of shares.
    """
    return get_share_metric_by_ids(year_id, metric_type_id)


@_make_tool
def compute_change_tool(start_value: float, end_value: float) -> float:
    """Compute *end_value − start_value*, rounded to one decimal place.

    Args:
        start_value (float): The initial numeric value.
        end_value (float): The subsequent numeric value.

    Returns:
        float: The arithmetic difference rounded to one decimal place.
    """
    return compute_change(start_value, end_value)


# ------------------------------ Distraction tools ---------------------------

@_make_tool
def get_stock_options_granted_tool(year: int) -> float:
    """Return the number of employee stock-option shares granted in a given year.
    (Included as noise – *not* required for the main question.)

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Shares granted (in millions).
    """
    return get_stock_options_granted(year)


@_make_tool
def get_treasury_shares_repurchased_tool(year: int) -> float:
    """Return the amount of treasury shares repurchased during the year.
    This is a deliberate distraction.

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Shares repurchased (in millions).
    """
    return get_treasury_shares_repurchased(year)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ``ToolCallingAgent`` wired to the
    domain-specific tools.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the LLM provider.
        api_base (str, optional): Alternate API base URL (for self-hosted endpoints).

    Returns:
        ToolCallingAgent: The configured agent ready for inference.
    """
    tool_objects = [
        list_available_years_tool,
        year_to_internal_id_tool,
        list_metric_types_tool,
        metric_name_to_id_tool,
        get_share_metric_by_ids_tool,
        compute_change_tool,
        # distractions
        get_stock_options_granted_tool,
        get_treasury_shares_repurchased_tool,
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
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the EPS-change question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-use history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if necessary)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The smol-agents result exposes `.output` for the final answer
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Save a verbose trace for debugging / grading
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
