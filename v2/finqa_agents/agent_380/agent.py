import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_metric_id,
    get_asbestos_value_by_ids,
    get_asbestos_new_cases_filed,
    get_asbestos_total_cases,
    list_regions,
    get_region_outstanding_cases,
    get_litigation_costs,
)

# ---------------------------------------------------------------------------
# Wrap each python function with the @tool decorator so the LLM can discover
# and invoke them.  Docstrings *must* provide argument descriptions or the
# smolagents schema generator will fail.
# ---------------------------------------------------------------------------

@make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal surrogate key for a calendar year.

    Args:
        year: The calendar year of interest (e.g., 2010).

    Returns:
        The integer ``year_id`` that represents this year in the ``years``
        reference table.
    """
    return get_year_id(year)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal surrogate key for a metric stored in the database.

    Args:
        metric_name: The metric name (e.g., ``"new_cases_filed"`` or
            ``"total_cases"``).

    Returns:
        The integer ``metric_id`` corresponding to *metric_name* in the
        ``metrics`` reference table.
    """
    return get_metric_id(metric_name)


@make_tool
def get_asbestos_value_by_ids_tool(year_id: int, metric_id: int) -> int:
    """Return the asbestos statistic for a (year, metric) pair.

    Args:
        year_id: Surrogate key obtained via :pyfunc:`get_year_id_tool`.
        metric_id: Surrogate key obtained via :pyfunc:`get_metric_id_tool`.

    Returns:
        The numeric value stored in ``asbestos_stats`` for the supplied keys.
    """
    return get_asbestos_value_by_ids(year_id, metric_id)


@make_tool
def get_asbestos_new_cases_filed_tool(year: int) -> int:
    """Return the number of new asbestos cases filed in *year*.

    Args:
        year: Calendar year (e.g., 2010).

    Returns:
        The count of new asbestos cases filed during that year.
    """
    return get_asbestos_new_cases_filed(year)


@make_tool
def get_asbestos_total_cases_tool(year: int) -> int:
    """Return the total outstanding asbestos cases at year-end for *year*.

    Args:
        year: Calendar year (e.g., 2010).

    Returns:
        The number of asbestos cases outstanding as of 31 December of *year*.
    """
    return get_asbestos_total_cases(year)


@make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographical regions tracked in regional statistics.

    Returns:
        A list of region names (strings).
    """
    return list_regions()


@make_tool
def get_region_outstanding_cases_tool(region: str, year: int) -> Optional[int]:
    """Return outstanding regional asbestos cases.

    Args:
        region: Region name as returned by :pyfunc:`list_regions_tool`.
        year: Calendar year (e.g., 2010).

    Returns:
        Number of outstanding cases for *(region, year)* if present, otherwise
        ``None``.
    """
    return get_region_outstanding_cases(region, year)


@make_tool
def get_litigation_costs_tool(year: int) -> float:
    """Return litigation defence costs for *year*.

    Args:
        year: Calendar year (e.g., 2010).

    Returns:
        Litigation costs expressed in millions of USD.
    """
    return get_litigation_costs(year)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent object
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the smolagents ToolCallingAgent wired to our tools."""

    tools: List[Tool] = [
        get_year_id_tool,
        get_metric_id_tool,
        get_asbestos_value_by_ids_tool,
        get_asbestos_new_cases_filed_tool,
        get_asbestos_total_cases_tool,
        list_regions_tool,
        get_region_outstanding_cases_tool,
        get_litigation_costs_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the litigation-case QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var OPENAI_API_KEY if omitted)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # Execute the agent; capture the full result object so we can keep messages.
    result = agent.run(system_prompt)

    # Store the plain answer …
    Path(args.output).write_text(result.output.strip())

    # …and a verbose JSON dump for debugging.
    verbose_payload: Dict[str, object] = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
