import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# -----------------------------------------------------------------------------
# External dependency: `smolagents`
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided in evaluation image
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# -----------------------------------------------------------------------------
from tools_augmented import (
    get_financial_items_for_category,
    extract_metric,
    calculate_percentage_change,
    round_to_half_percent,
    format_percentage,
    # Distraction helpers (not required for the optimal plan)
    list_transactions_above,
    get_policy_exposure,
)

###############################################################################
#                            TOOL WRAPPER HELPERS                             #
###############################################################################
# Each function is wrapped with `@tool` from *smolagents*.  The decorator
# introspects its signature, therefore **every argument *and* the return value**
# must be type-annotated.
###############################################################################


@_tool
def get_financial_items_for_category_tool(year: int, category: str) -> Dict[str, float]:
    """Return **all** financial line-items for *year* and *category*.

    Args:
        year: Calendar year (e.g. 2012).
        category: Business category such as ``"A&E"`` or ``"Life"``.

    Returns:
        A dictionary mapping line-item names to their values (in millions USD).
    """
    return get_financial_items_for_category(year, category)


@_tool
def extract_metric_tool(line_items: Dict[str, float], metric_name: str) -> float:
    """Extract a single *metric_name* from ``line_items``.

    Args:
        line_items: Dict produced by ``get_financial_items_for_category``.
        metric_name: Key to retrieve (e.g. ``"net_reserves"``).

    Returns:
        Numeric value associated with *metric_name*.
    """
    return extract_metric(line_items, metric_name)


@_tool
def calculate_percentage_change_tool(current: float, previous: float) -> float:
    """Compute raw percentage change ``((current - previous) / previous) * 100``.

    Args:
        current: Current-period numeric value.
        previous: Previous-period numeric value.

    Returns:
        Percentage change (float).
    """
    return calculate_percentage_change(current, previous)


@_tool
def round_to_half_percent_tool(value: float) -> float:
    """Round *value* to the nearest 0.5 percentage point.

    Args:
        value: Numeric percentage (can be positive or negative).

    Returns:
        Value rounded to nearest 0.5, one decimal kept.
    """
    return round_to_half_percent(value)


@_tool
def format_percentage_tool(value: float) -> str:
    """Format *value* as a percentage string with one decimal place.

    Args:
        value: Numeric percentage.

    Returns:
        Formatted string, e.g. ``"-11.5%"``.
    """
    return format_percentage(value)

# ---------------------------------------------------------------------------
#  Distractor / auxiliary tools (not needed for the optimal plan)            
# ---------------------------------------------------------------------------


@_tool
def list_transactions_above_tool(amount_threshold: float) -> List[Dict[str, Any]]:
    """List random transactions whose absolute amount exceeds *amount_threshold*.

    Args:
        amount_threshold: Threshold in USD; rows with |amount| greater than
            this are returned (max 25 rows).

    Returns:
        List of transaction dictionaries.
    """
    return list_transactions_above(amount_threshold)


@_tool
def get_policy_exposure_tool(policy_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve exposure information for the specified *policy_id*.

    Args:
        policy_id: Primary-key identifier of the policy.

    Returns:
        Policy dict or ``None`` if not found.
    """
    return get_policy_exposure(policy_id)


# ---------------------------------------------------------------------------
#                        AGENT FACTORY FUNCTION                               
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        get_financial_items_for_category_tool,
        extract_metric_tool,
        calculate_percentage_change_tool,
        round_to_half_percent_tool,
        format_percentage_tool,
        # Distractors
        list_transactions_above_tool,
        get_policy_exposure_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=1,  # keep stdout concise
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#                             CLI ENTRY-POINT                                
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key (if needed).")
    parser.add_argument("--api_base", default=None, help="OpenAI-compatible base URL (if using a proxy).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize messages – fallback to str() for non-serializable objects
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": result.messages,  # `smolagents` already returns primitive dicts
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())