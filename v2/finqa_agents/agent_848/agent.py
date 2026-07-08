import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our *augmented* toolset        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_categories,
    get_metrics_by_category,
    get_years_for_metric,
    fetch_metric_amount,
    describe_metric,
    get_quarterly_total,
)

###############################################################################
# Wrap helpers in smolagents Tool objects (**docstrings must describe args**) #
###############################################################################

@_make_tool
def list_metric_categories_tool() -> List[str]:
    """Return every metric *category* stored in the database.

    Returns:
        List[str]: Alphabetically-sorted category names.  Example –
        `["capital", "liquidity", "securitization"]`.
    """

    return list_metric_categories()


@_make_tool
def get_metrics_by_category_tool(category_name: str) -> List[str]:
    """List all metrics that belong to a given category.

    Args:
        category_name (str): Name of the category.  Matching is case-insensitive –
            e.g. "Securitization" and "securitization" both work.

    Returns:
        List[str]: Metric names that reside in the requested category, sorted
        alphabetically.
    """

    return get_metrics_by_category(category_name)


@_make_tool
def get_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years that contain data points for **metric_name**.

    Args:
        metric_name (str): Exact metric label (case-insensitive) – for example
            "proceeds from new securitizations".

    Returns:
        List[int]: Sorted list of years, e.g. `[2006, 2007, 2008]`.
    """

    return get_years_for_metric(metric_name)


@_make_tool
def fetch_metric_amount_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value (in **billions of USD**) for a metric & year.

    Args:
        metric_name (str): Metric whose value is requested.
        year (int): Fiscal year – e.g. `2008`.

    Returns:
        float: Monetary amount *in billions* of US-dollars.  Raises a
        `ValueError` inside the underlying helper if the pair does not exist.
    """

    return fetch_metric_amount(metric_name, year)


# ---------------------------------------------------------------------------
# The next two tools are *not required* for the optimal answer – they inflate
# the public API surface to make the environment more challenging.
# ---------------------------------------------------------------------------

@_make_tool
def describe_metric_tool(metric_name: str) -> str:
    """Provide a short textual description of **metric_name**.

    Args:
        metric_name (str): Metric whose description is requested.

    Returns:
        str: Human-readable sentence; may be generic if no specific blurb is
        available.
    """

    return describe_metric(metric_name)


@_make_tool
def get_quarterly_total_tool(metric_name: str, year: int) -> float:
    """Return the *sum* of four quarters for the specified metric & year.

    Args:
        metric_name (str): Target metric.
        year (int): Fiscal year (e.g. 2009).

    Returns:
        float: Aggregate of Q1-Q4 amounts (billions of USD).  This is a
        distraction helper – not necessary for the main task.
    """

    return get_quarterly_total(metric_name, year)

###############################################################################
# Factory that builds the ToolCallingAgent                                   #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up with our finance tools.

    Args:
        model_name (str): OpenAI model name (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Optional custom API endpoint.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_objects = [
        list_metric_categories_tool,
        get_metrics_by_category_tool,
        get_years_for_metric_tool,
        fetch_metric_amount_tool,
        describe_metric_tool,
        get_quarterly_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file containing the agent's reasoning and tool call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt supplied by the environment
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (plain & verbose)
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
