import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – the evaluation harness provides it
    raise ImportError("The 'smolagents' package is required. Install via `pip install smolagents`." ) from e

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py.  We simply wrap the
# callables with the @tool decorator so that the agent can invoke them via the
# OpenAI tool-calling interface.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_grant_ids_for_year,
    list_valuation_metrics_for_grant,
    get_valuation_for_grant,
    compute_average,
    compute_percentage_decline,
    list_yearly_volatility_metrics,
    get_available_valuation_metrics,
)

###############################################################################
# Tool wrappers – each wrapper **must** provide a docstring that explicitly
# documents every parameter so that smolagents can generate a JSON schema.
###############################################################################


@_tool
def list_grant_ids_for_year_tool(year: int) -> List[int]:
    """Return all stock-option *grant IDs* recorded for a specific calendar year.

    Args:
        year: Four-digit fiscal year (e.g. **2011**).

    Returns:
        A list of integer grant IDs belonging to *year* sorted in ascending order.
    """
    return list_grant_ids_for_year(year)


@_tool
def list_valuation_metrics_for_grant_tool(grant_id: int) -> List[str]:
    """List the valuation metrics available for a single stock-option *grant*.

    Args:
        grant_id: Primary-key identifier of the grant whose metrics you want to
            inspect.

    Returns:
        A list of metric names (strings) such as
        ``["weighted_avg_estimated_fair_value", "intrinsic_value"]``.
    """
    return list_valuation_metrics_for_grant(grant_id)


@_tool
def get_valuation_for_grant_tool(grant_id: int, metric: str) -> Optional[float]:
    """Retrieve the numeric *value* of a given valuation *metric* for one grant.

    Args:
        grant_id: Identifier of the stock-option grant record.
        metric:   Name of the valuation metric you are interested in.  Use
                   ``"weighted_avg_estimated_fair_value"`` for this task.

    Returns:
        The metric's numeric value if present; otherwise **null**.
    """
    return get_valuation_for_grant(grant_id, metric)


@_tool
def compute_average_tool(numbers: List[float], decimals: int = 4) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers:  Sequence of numeric values to average.
        decimals: Number of decimal places to round the result to (default **4**).

    Returns:
        The rounded average as a float.
    """
    return compute_average(numbers, decimals)


@_tool
def compute_percentage_decline_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Calculate the percentage decline between two numbers.

    Args:
        old_value: Baseline value representing the earlier period (e.g. 2011).
        new_value: Comparative value representing the later period (e.g. 2012).
        decimals:  Number of decimal places in the formatted percentage string
                   (default **1**).

    Returns:
        A string like ``"10.8%"`` representing the decline.
    """
    return compute_percentage_decline(old_value, new_value, decimals)


# ––––––– Distraction / supplementary wrappers –––––––


@_tool
def list_yearly_volatility_metrics_tool(year: int) -> Dict[str, float]:  # type: ignore[valid-type]
    """Return volatility-related assumptions for a given *year* (not essential).

    Args:
        year: Fiscal year to query.

    Returns:
        A mapping from metric names to their numeric values.
    """
    return list_yearly_volatility_metrics(year)


@_tool
def get_available_valuation_metrics_tool() -> List[str]:
    """Return all distinct valuation-metric names present in the database.

    Returns:
        List of metric names available across all grants.
    """
    return get_available_valuation_metrics()


###############################################################################
# Helper to instantiate the ToolCallingAgent
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired up to the wrapped tools.

    Args:
        model_name: Underlying OpenAI chat-model ID (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    OpenAI API key (can be ``None`` if environment variable is set).
        api_base:   Custom OpenAI base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tools = [
        list_grant_ids_for_year_tool,
        list_valuation_metrics_for_grant_tool,
        get_valuation_for_grant_tool,
        compute_average_tool,
        compute_percentage_decline_tool,
        list_yearly_volatility_metrics_tool,  # decoy
        get_available_valuation_metrics_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent on a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env variable may also be respected)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL if using a proxy")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Verbose JSON with messages & answer
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
