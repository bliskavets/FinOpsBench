import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents – expected to exist in the evaluation env
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – evaluation infra supplies it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific low-level functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – after smolagents import
    get_fiscal_year_id,
    get_net_revenue,
    year_over_year_net_revenue_change,
    get_driver_id,
    driver_base_impact,
    driver_adjustments_total,
    list_operating_segments,
    segment_net_revenue,
)

# ---------------------------------------------------------------------------
# Wrap each primitive with @tool so the LLM can invoke them.  IMPORTANT: each
# docstring **must** document every argument, otherwise smolagents raises.
# ---------------------------------------------------------------------------

@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal surrogate key for a fiscal year.

    Args:
        year: Calendar year, e.g. 2004.

    Returns:
        The *fy_id* integer used as a primary key in the database tables.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_net_revenue_tool(year: int) -> float:
    """Company-wide net revenue for a given year.

    Args:
        year: Calendar year (e.g. 2003).

    Returns:
        Net revenue in **millions of USD** for that year.
    """
    return get_net_revenue(year)


@_make_tool
def year_over_year_net_revenue_change_tool(year: int) -> float:
    """Year-over-year change in net revenue (current − prior).

    Args:
        year: The *current* calendar year; the function will subtract the
              previous year's net revenue automatically.

    Returns:
        Change in net revenue expressed in millions of dollars.
    """
    return year_over_year_net_revenue_change(year)


@_make_tool
def get_driver_id_tool(driver_name: str) -> int:
    """Get the unique identifier for a change driver.

    Args:
        driver_name: Driver label as text, e.g. "volume_weather".

    Returns:
        Integer *driver_id* primary key for that driver in the catalog.
    """
    return get_driver_id(driver_name)


@_make_tool
def driver_base_impact_tool(year: int, driver_name: str) -> float:
    """Base contribution of a driver to the YoY change.

    Args:
        year: Calendar year whose YoY change is analysed (e.g. 2004).
        driver_name: Name of the driver (e.g. "base_rates").

    Returns:
        The base (pre-adjustment) impact in millions of dollars.
    """
    return driver_base_impact(year, driver_name)


@_make_tool
def driver_adjustments_total_tool(year: int, driver_name: str) -> float:
    """Sum of all adjustments recorded for a driver in a given year.

    Args:
        year: Calendar year (e.g. 2004).
        driver_name: Driver label (e.g. "volume_weather").

    Returns:
        Aggregate adjustment amount in millions of dollars. 0.0 if none.
    """
    return driver_adjustments_total(year, driver_name)


# ----------------------------  Optional / decoys  -------------------------

@_make_tool
def list_operating_segments_tool() -> List[str]:
    """List the company’s operating segments (informational / decoy)."""
    return list_operating_segments()


@_make_tool
def segment_net_revenue_tool(year: int, segment_name: str) -> float:
    """Net revenue for a specific segment & year (decoy).

    Args:
        year: Calendar year.
        segment_name: Name of the operating segment.

    Returns:
        Net revenue for that segment in millions of USD.
    """
    return segment_net_revenue(year, segment_name)


# ---------------------------------------------------------------------------
# Helper to instantiate a ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a smolagents ToolCallingAgent instance."""

    tools = [
        get_fiscal_year_id_tool,
        get_net_revenue_tool,
        year_over_year_net_revenue_change_tool,
        get_driver_id_tool,
        driver_base_impact_tool,
        driver_adjustments_total_tool,
        list_operating_segments_tool,  # decoy
        segment_net_revenue_tool,      # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,           # more than enough
        verbosity_level=20,     # increase if debugging is needed
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with a system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent’s reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # Safely obtain the final answer
    final_answer = getattr(result, "output", str(result)).strip()

    # 3️⃣  Persist the final answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose JSON with messages
    raw_messages = getattr(result, "messages", [])
    serialisable_messages = [str(m) for m in raw_messages]
    verbose_payload = {
        "output": final_answer,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
