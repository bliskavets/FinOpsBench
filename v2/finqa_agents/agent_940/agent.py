import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents imports (the evaluation harness provides the library)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError("The 'smolagents' package is required. Install it with `pip install smolagents`." ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py.  We import the low-level
# Python functions and expose them as *Tool* objects for the agent.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_equity_plan_categories,
    find_plan_ids_by_keyword,
    get_metrics_for_plan,
    get_metric_value,
    compute_issued_portion,
    # --- distraction tools (exposed to increase search space) --------------
    get_average_stock_price,
    list_executives,
)

###############################################################################
# Tool wrappers – each function **must** have a fully-qualified docstring with
# Args/Returns so that *smolagents* can derive a JSON schema.                 #
###############################################################################


@_make_tool
def list_equity_plan_categories_tool() -> List[str]:
    """Return the names of **all** equity-plan categories in the database.

    Args:
        None
    Returns:
        A list of equity-plan category names.
    """
    return list_equity_plan_categories()


@_make_tool
def find_plan_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Search equity-plan category names for a *keyword* and return matching IDs.

    Args:
        keyword: Sub-string (case-insensitive) to search for inside plan-category
            names.
    Returns:
        A list of internal ``plan_id`` values whose category names contain the
        supplied *keyword*.
    """
    return find_plan_ids_by_keyword(keyword)


@_make_tool
def get_metrics_for_plan_tool(plan_id: int) -> Dict[str, float]:
    """Fetch **all** metric name/value pairs for a specific equity-plan.

    Args:
        plan_id: The internal identifier of the equity-plan whose metrics are
            requested.
    Returns:
        A dict mapping metric names (e.g., ``"issued"``) to their numeric
        values.
    """
    return get_metrics_for_plan(plan_id)


@_make_tool
def get_metric_value_tool(plan_id: int, metric: str) -> Optional[float]:
    """Fetch a single metric value for the specified equity-plan.

    Args:
        plan_id: Internal equity-plan identifier.
        metric: Name of the metric to retrieve (e.g., ``"issued"`` or
            ``"remaining"``).
    Returns:
        The metric's numeric value, or ``None`` if the metric is absent.
    """
    return get_metric_value(plan_id, metric)


@_make_tool
def compute_issued_portion_tool(issued: float, remaining: float) -> str:
    """Compute the issued-portion percentage given *issued* and *remaining*.

    Args:
        issued: Number of securities already issued or to be issued upon
            exercise.
        remaining: Number of securities still available for future issuance.
    Returns:
        The percentage ``issued / (issued + remaining)`` rounded to one decimal
        place and suffixed with a percent sign, e.g. ``"29.1%"``.
    """
    return compute_issued_portion(issued, remaining)


# -------------------------- Distractor tools ------------------------------
@_make_tool
def get_average_stock_price_tool(start_date: str, end_date: str) -> float:
    """Return the average closing stock price between *start_date* and *end_date*.

    This tool accesses market-data noise that is **not required** to answer the
    equity-plan question. It is exposed to make the search space larger.

    Args:
        start_date: ISO-formatted start date (YYYY-MM-DD).
        end_date: ISO-formatted end date (YYYY-MM-DD).
    Returns:
        The average closing price over the interval, or 0.0 if no prices are
        present.
    """
    return get_average_stock_price(start_date, end_date)


@_make_tool
def list_executives_tool() -> List[tuple]:
    """List company executives and their total compensation (decoy tool).

    Args:
        None
    Returns:
        A list of tuples ``(executive_name, total_compensation)``.
    """
    return list_executives()


###############################################################################
# Agent construction helper
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the domain tools.

    Args:
        model_name: The underlying chat-model identifier.
        api_key: API key for the model provider (e.g., OpenAI).
        api_base: Optional alternate API base URL.
    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects: List[Tool] = [
        list_equity_plan_categories_tool,
        find_plan_ids_by_keyword_tool,
        get_metrics_for_plan_tool,
        get_metric_value_tool,
        compute_issued_portion_tool,
        # Distraction tools
        get_average_stock_price_tool,
        list_executives_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,   # Include reasoning traces in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line interface
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with a system prompt and save the results."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL for compatible endpoints")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # smolagents returns an object with .output / .messages; normalise.
    answer_str: str = str(getattr(result, "output", result)).strip()

    verbose_payload: Any = {
        "output": answer_str,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)
            for m in getattr(result, "messages", [])
        ],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()