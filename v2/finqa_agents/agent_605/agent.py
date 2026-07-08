import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment should have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_names,
    list_regions,
    list_regions_by_metric,
    list_metric_years,
    get_metric_value,
    get_metric_unit,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each function **must** have a complete docstring including
# argument descriptions so that *smolagents* can derive a JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_metric_names_tool() -> List[str]:
    """Return every distinct metric name recorded in the finance database."""

    return list_metric_names()


@_tool
def list_regions_tool() -> List[str]:
    """Return the canonical names of all regions / countries present in the database."""

    return list_regions()


@_tool
def list_regions_by_metric_tool(metric_name: str) -> List[str]:
    """Return regions that contain at least one entry for the supplied metric name.

    Args:
        metric_name: The exact metric name (string) to search for – e.g.
            "combined experience loss".
    Returns:
        A list of region names that report *metric_name* for at least one year.
    """

    return list_regions_by_metric(metric_name)


@_tool
def list_metric_years_tool(region: str, metric_name: str) -> List[int]:
    """Return fiscal years for which *region* reports *metric_name*.

    Args:
        region: Canonical region / country name (e.g. "u.k.").
        metric_name: Metric whose available fiscal years we want to enumerate.
    Returns:
        A sorted list of integer fiscal years.
    """

    return list_metric_years(region, metric_name)


@_tool
def get_metric_value_tool(region: str, metric_name: str, year: int) -> float:
    """Return the numeric value for the specified (region, metric, year).

    Args:
        region: Region / country name.
        metric_name: Name of the metric (e.g. "combined experience loss").
        year: Fiscal year (e.g. 2013).
    Returns:
        The numeric value of the metric (float).
    """

    return get_metric_value(region, metric_name, year)


@_tool
def get_metric_unit_tool(region: str, metric_name: str, year: int) -> str:
    """Return the unit of measure associated with the metric value.

    Args:
        region: Region / country name.
        metric_name: Metric name.
        year: Fiscal year corresponding to the metric entry.
    Returns:
        The unit of measure (string), e.g. "millions of USD".
    """

    return get_metric_unit(region, metric_name, year)


# ---------------------------------------------------------------------------
# Helper for constructing the agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objects = [
        list_metric_names_tool,
        list_regions_tool,
        list_regions_by_metric_tool,
        list_metric_years_tool,
        get_metric_value_tool,
        get_metric_unit_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous limit; optimal plan needs far fewer
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the pension-loss QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()