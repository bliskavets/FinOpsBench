import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents (the evaluation environment is expected to have this installed)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – handled by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    get_metric_id,
    get_period_id,
    get_metric_value_by_ids,
    calculate_percentage_change,
    format_percentage,
    list_all_metric_names,
    get_random_competitor_values,
)

################################################################################
#                         Tool-wrapper definitions                             #
################################################################################

@make_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the internal numeric identifier for the specified *entity*.

    Args:
        entity_name: Human-readable entity name, e.g. "Citi".
    Returns:
        Integer primary-key corresponding to the entity.
    """
    return get_entity_id(entity_name)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for the specified *metric*.

    Args:
        metric_name: Canonical metric name, e.g. "hqla_excess_net_outflows".
    Returns:
        Integer primary-key for the metric.
    """
    return get_metric_id(metric_name)


@make_tool
def get_period_id_tool(year: int, quarter: int = 4) -> int:
    """Return the internal numeric identifier for the requested (year, quarter).

    Args:
        year: Calendar year (e.g. 2017).
        quarter: Fiscal quarter (1-4). Default 4 represents year-end (Dec-31).
    Returns:
        Integer primary-key for the reporting period.
    """
    return get_period_id(year, quarter=quarter)


@make_tool
def get_metric_value_by_ids_tool(entity_id: int, metric_id: int, period_id: int) -> float:
    """Fetch the value (in billions of USD) for *(entity, metric, period)*.

    Args:
        entity_id: Internal ID for the entity.
        metric_id: Internal ID for the metric.
        period_id: Internal ID for the reporting period.
    Returns:
        Numeric metric value expressed in billions of USD.
    """
    return get_metric_value_by_ids(entity_id, metric_id, period_id)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: Updated / current value.
        old_value: Baseline / prior value.
        decimals: Number of decimal places to round to (default 1).
    Returns:
        Percentage change rounded to the requested precision.
    """
    return calculate_percentage_change(new_value, old_value, decimals=decimals)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage (e.g. 15.1).
        decimals: Decimal places to include (default 1).
    Returns:
        String representation with trailing % sign, e.g. "15.1%".
    """
    return format_percentage(value, decimals=decimals)

################################################################################
# Distraction / exploratory tools (not required for optimal solution)         #
################################################################################

@make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return the names of all metrics present in the database (noise)."""
    return list_all_metric_names()


@make_tool
def get_random_competitor_values_tool(metric_name: str) -> List[Tuple[str, float]]:
    """Return (competitor_name, value) tuples for the requested *metric*.

    This helper is a deliberate distraction and **not** needed for the correct
    computation.

    Args:
        metric_name: Metric of interest, e.g. "hqla_excess_net_outflows".
    Returns:
        A list of tuples *(competitor_name, metric_value)*.
    """
    return get_random_competitor_values(metric_name)

################################################################################
#                           Agent construction                                 #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a ToolCallingAgent with the complete toolset."""

    tools = [
        get_entity_id_tool,
        get_metric_id_tool,
        get_period_id_tool,
        get_metric_value_by_ids_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        # Optional / distraction tools
        list_all_metric_names_tool,
        get_random_competitor_values_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent

################################################################################
#                               CLI entry-point                                #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the liquidity-metrics QA agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed reasoning and tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for self-hosted endpoints).")

    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent -------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Convert messages for JSON serialisation
    def _msg_to_dict(m):
        return m.dict() if hasattr(m, "dict") else str(m)

    verbose_payload = {
        "answer": final_answer,
        "messages": [_msg_to_dict(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
