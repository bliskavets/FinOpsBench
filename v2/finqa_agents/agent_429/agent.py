import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities,
    get_entity_id,
    get_entity_category,
    list_years,
    get_year_id,
    get_return_series_value,
    compute_percentage_change,
    get_noise_metric,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – each helper is exposed to *smolagents* with a docstring in
#  **Google** style so that JSON-schema generation succeeds.
# ---------------------------------------------------------------------------


@_make_tool
def list_entities_tool() -> List[str]:
    """Return every entity name stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list with the names of all entities.
    """

    return list_entities()


@_make_tool
def get_entity_id_tool(entity_name: str) -> Optional[int]:
    """Translate an entity *name* into its internal primary-key identifier.

    Args:
        entity_name (str): Exact human-readable name of the entity, e.g.
            "peer group" or "s&p 500".

    Returns:
        Optional[int]: Integer ID of the entity if it exists, otherwise *None*.
    """

    return get_entity_id(entity_name)


@_make_tool
def get_entity_category_tool(entity_name: str) -> Optional[str]:
    """Fetch the category (e.g. "index", "company") associated with an entity.

    Args:
        entity_name (str): Human-readable entity name.

    Returns:
        Optional[str]: Category string if the entity exists, else *None*.
    """

    return get_entity_category(entity_name)


@_make_tool
def list_years_tool() -> List[int]:
    """Return the calendar years available in the database.

    Returns:
        List[int]: Sorted list of years (e.g. ``[2008, 2009, …, 2020]``).
    """

    return list_years()


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Convert a calendar year into its surrogate database key.

    Args:
        year (int): Calendar year, for example ``2011``.

    Returns:
        Optional[int]: Primary-key ID for the supplied year, or *None* if the
        year is not present.
    """

    return get_year_id(year)


@_make_tool
def get_return_series_value_tool(entity_id: int, year_id: int, series_type: str) -> Optional[float]:
    """Retrieve a numeric datapoint from the *return_series* table.

    Args:
        entity_id (int): Primary-key ID of the entity.
        year_id (int): Primary-key ID of the calendar year.
        series_type (str): Which series to fetch – examples include
            "cumulative", "price" or "dividend_yield".

    Returns:
        Optional[float]: The requested value, or *None* if it does not exist.
    """

    return get_return_series_value(entity_id, year_id, series_type)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change between two numbers.

    Args:
        start_value (float): Baseline value.
        end_value (float): Value to compare against *start_value*.

    Returns:
        float: Percentage change (rounded to one decimal place).
    """

    return compute_percentage_change(start_value, end_value)


@_make_tool
def get_noise_metric_tool(entity_id: int, metric_name: str) -> Optional[float]:
    """Retrieve an arbitrary financial metric – **not needed** for the task.

    Args:
        entity_id (int): Primary-key ID of the entity.
        metric_name (str): Name of the metric to retrieve (e.g. "ebit_margin").

    Returns:
        Optional[float]: Metric value if present, otherwise *None*.
    """

    return get_noise_metric(entity_id, metric_name)


# ---------------------------------------------------------------------------
#  Helper – assemble a ToolCallingAgent wired to all wrapped tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent instance.

    Args:
        model_name (str): OpenAI chat-model identifier.
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Custom base URL for the API.

    Returns:
        ToolCallingAgent: Ready-to-use agent with our finance tools attached.
    """

    tool_objects = [
        list_entities_tool,
        get_entity_id_tool,
        get_entity_category_tool,
        list_years_tool,
        get_year_id_tool,
        get_return_series_value_tool,
        compute_percentage_change_tool,
        get_noise_metric_tool,  # deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,       # generous reasoning budget
        verbosity_level=20, # include tool-call trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#  CLI – run the agent on the supplied system prompt
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  System prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer_str: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str)

    verbose_payload = {
        "output": answer_str,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
