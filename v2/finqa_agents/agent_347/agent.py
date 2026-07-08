import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents (expected to be available in the eval env)
# ---------------------------------------------------------------------------
try:
    from smolagents import tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n"
        "   pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_region_names,
    list_aliases_for_region,
    get_region_canonical_name,
    get_latest_metric_value,
    get_metric_history,
    compute_percentage,
)

################################################################################
# Tool wrappers – expose helper functions to the LLM via decorators            #
################################################################################


@tool
def list_all_region_names_tool() -> List[str]:
    """Return every canonical geographic region name stored in the database.

    Args:
        None
    Returns:
        A list of canonical region names (strings).
    """

    return list_all_region_names()


@tool
def list_aliases_for_region_tool(region_name: str) -> List[str]:
    """Return all aliases that refer to *region_name*.

    Args:
        region_name: The canonical geographic region name whose aliases should
            be retrieved.

    Returns:
        A list of alias strings for the supplied region.
    """

    return list_aliases_for_region(region_name)


@tool
def get_region_canonical_name_tool(possible_name: str) -> str:
    """Resolve *possible_name* (canonical name **or** alias) to the canonical name.

    Args:
        possible_name: Either a canonical region name or one of its aliases.

    Returns:
        The canonical region name that *possible_name* maps to.
    """

    return get_region_canonical_name(possible_name)


@tool
def get_latest_metric_value_tool(region_name: str, metric_name: str) -> float:
    """Return the most recent value of *metric_name* for *region_name*.

    Args:
        region_name: Canonical region name (e.g. "United States and Canada").
        metric_name: Name of the metric, such as "door_count".

    Returns:
        The latest numeric metric value recorded for the given region.
    """

    return get_latest_metric_value(region_name, metric_name)


@tool
def get_metric_history_tool(region_name: str, metric_name: str) -> List[Tuple[str, float]]:  # noqa: E501
    """Return the full (date, value) history of *metric_name* for *region_name*.

    Args:
        region_name: Canonical region name.
        metric_name: Metric to query (e.g. "door_count").

    Returns:
        A list of tuples ``(as_of_date, value)``, ordered newest-first.
    """

    return get_metric_history(region_name, metric_name)


@tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Compute *part* / *whole* as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to include (default **0** for whole-number percent).

    Returns:
        Percentage formatted as a string with a trailing "%".
    """

    return compute_percentage(part, whole, decimals)


################################################################################
# Helper to build the ToolCallingAgent                                         #
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to the wrapped tools above."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=[
            list_all_region_names_tool,
            list_aliases_for_region_tool,
            get_region_canonical_name_tool,
            get_latest_metric_value_tool,
            get_metric_history_tool,
            compute_percentage_tool,
        ],
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,  # include chain-of-thought & tool calls in verbose output
    )
    return agent


################################################################################
# CLI entry-point                                                              #
################################################################################

def main() -> None:  # noqa: D401 – imperative mood clearer for CLI
    """Run the financial analysis agent on a given system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose artefacts (messages & tool calls)
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
