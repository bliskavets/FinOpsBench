import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env must have it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (import from our tool library)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_all_entities,
    search_entities,
    get_metrics_for_entity,
    get_metric_description,
    get_years_available,
    get_value,
    subtract_values,
    get_latest_value,
    compute_percentage_change,
)

###############################################################################
# 1️⃣  Wrap helper functions as LLM-callable tools                           #
###############################################################################

@_make_tool
def get_all_entities_tool() -> List[str]:
    """Return every entity name stored in the database.

    Returns:
        List[str]: Alphabetically-sorted entity names.
    """
    return get_all_entities()


@_make_tool
def search_entities_tool(keyword: str) -> List[str]:
    """Find entity names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to look for inside entity names.

    Returns:
        List[str]: Matching entity names sorted alphabetically.
    """
    return search_entities(keyword)


@_make_tool
def get_metrics_for_entity_tool(entity_name: str) -> List[str]:
    """List metric names that have data for *entity_name*.

    Args:
        entity_name (str): Exact name of the entity whose metrics we want.

    Returns:
        List[str]: Metric names available for the specified entity.
    """
    return get_metrics_for_entity(entity_name)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the description (text) associated with *metric_name*.

    Args:
        metric_name (str): Name of the metric (e.g., ``risk_weighted_assets``).

    Returns:
        str: Free-text description of the metric.
    """
    return get_metric_description(metric_name)


@_make_tool
def get_years_available_tool(entity_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years for which measurements exist.

    Args:
        entity_name (str): Entity to query (e.g., ``Group Inc.``).
        metric_name (str): Metric to query (e.g., ``risk_weighted_assets``).

    Returns:
        List[int]: Sorted list of years with data.
    """
    return get_years_available(entity_name, metric_name)


@_make_tool
def get_value_tool(entity_name: str, metric_name: str, year: int) -> int:
    """Fetch the numeric value for a specific (entity, metric, year) triple.

    Args:
        entity_name (str): Entity to query.
        metric_name (str): Metric to query.
        year (int): Four-digit fiscal year.

    Returns:
        int: Value in *millions* of USD.
    """
    return get_value(entity_name, metric_name, year)


@_make_tool
def subtract_values_tool(later_year_value: int, earlier_year_value: int) -> int:
    """Arithmetic helper that subtracts *earlier* from *later*.

    Args:
        later_year_value (int): The numeric value for the later year.
        earlier_year_value (int): The numeric value for the earlier year.

    Returns:
        int: ``later_year_value − earlier_year_value``.
    """
    return subtract_values(later_year_value, earlier_year_value)

# ---------------------------------------------------------------------------
#  Distractor tools – included to make the agent’s search space larger.
# ---------------------------------------------------------------------------

@_make_tool
def get_latest_value_tool(entity_name: str, metric_name: str) -> int:
    """Return the most recent value available for a given metric.

    Args:
        entity_name (str): Entity of interest.
        metric_name (str): Metric to query.

    Returns:
        int: Latest available value (millions of USD).
    """
    return get_latest_value(entity_name, metric_name)


@_make_tool
def compute_percentage_change_tool(later: int, earlier: int) -> float:
    """Compute the % change from *earlier* to *later*.

    Args:
        later (int): Later-year value (numerator).
        earlier (int): Earlier-year value (denominator).

    Returns:
        float: Percentage change rounded to 2 decimal places.
    """
    return compute_percentage_change(later, earlier)

###############################################################################
# 2️⃣  Helper to build a ToolCallingAgent                                    #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return the *smolagents* ToolCallingAgent.

    Args:
        model_name (str): OpenAI chat model to use.
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Alternative base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tools = [
        get_all_entities_tool,
        search_entities_tool,
        get_metrics_for_entity_tool,
        get_metric_description_tool,
        get_years_available_tool,
        get_value_tool,
        subtract_values_tool,
        get_latest_value_tool,          # noise
        compute_percentage_change_tool, # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit reasoning + tool calls for verbose log
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Command-line entry-point                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied prompt and save outputs to files."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's full reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1. Read the system prompt provided by the evaluation harness
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2. Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    answer_str = str(agent_result.output).strip()

    # 3. Persist results
    Path(args.output).write_text(answer_str)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
