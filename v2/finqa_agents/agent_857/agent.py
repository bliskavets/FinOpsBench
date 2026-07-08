import argparse
import json
from pathlib import Path
from typing import Optional, List

# -----------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit) ----------
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    list_available_metrics,
    get_region_financial_metric,
    get_region_gross_margin_million,
    get_region_margin_percent,
    compute_revenue_from_margin,
    get_region_revenue_million_if_available,
    get_random_news_headline,
)

###############################################################################
# Wrap EACH Python callable with the @tool decorator so the agent can          #
# reference it by name.  IMPORTANT: smolagents derives the JSON schema from   #
# the docstring, therefore every argument **must** be documented.             #
###############################################################################

@make_tool
def list_available_regions_tool() -> List[str]:
    """Return a list of all geographic region names stored in the database.

    Returns:
        List[str]: Alphabetically-sorted region names (e.g. ["asia", "north america", ...]).
    """
    return list_available_regions()


@make_tool
def list_available_metrics_tool() -> List[str]:
    """Fetch the list of metric identifiers that can be queried.

    Returns:
        List[str]: Metric names such as ``gross_margin_million`` or ``margin_percent``.
    """
    return list_available_metrics()


@make_tool
def get_region_financial_metric_tool(region: str, year: int, metric_name: str) -> float:
    """Generic lookup for a numeric metric value.

    Args:
        region (str): Human-readable region name (case-insensitive, e.g. "north america").
        year (int): Fiscal year to query (e.g. 2001).
        metric_name (str): Name of the metric, such as ``gross_margin_million``.

    Returns:
        float: Numeric value stored for the given tuple (region, year, metric).
    """
    return get_region_financial_metric(region, year, metric_name)


@make_tool
def get_region_gross_margin_million_tool(region: str, year: int) -> float:
    """Return the gross-margin amount for the specified region and year.

    Args:
        region (str): Region name (e.g. "north america").
        year (int): Fiscal year (e.g. 2001).

    Returns:
        float: Gross margin expressed in millions of U.S. dollars.
    """
    return get_region_gross_margin_million(region, year)


@make_tool
def get_region_margin_percent_tool(region: str, year: int) -> float:
    """Return the gross-margin percentage of revenue for a region and year.

    Args:
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        float: Gross-margin percentage (e.g. 25.0 means 25 %).
    """
    return get_region_margin_percent(region, year)


@make_tool
def compute_revenue_from_margin_tool(gross_margin_million: float, margin_percent: float) -> float:
    """Compute revenue in millions given gross-margin and its percentage share.

    Args:
        gross_margin_million (float): Gross-margin expressed in millions USD.
        margin_percent (float): Gross-margin percentage of revenue (0–100).

    Returns:
        float: Revenue in millions USD.
    """
    return compute_revenue_from_margin(gross_margin_million, margin_percent)


@make_tool
def get_region_revenue_million_if_available_tool(region: str, year: int) -> float:
    """Attempt to retrieve revenue directly if the metric is stored.

    Args:
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        float: Revenue in millions if available; raises otherwise.
    """
    return get_region_revenue_million_if_available(region, year)


@make_tool
def get_random_news_headline_tool(region: str) -> str:
    """Return a (possibly irrelevant) recent news headline for the region.

    Args:
        region (str): Region name.

    Returns:
        str: The most recent headline string, or a fallback message.
    """
    return get_random_news_headline(region)


# All wrapped tools that will be exposed to the agent
TOOLS = [
    list_available_regions_tool,
    list_available_metrics_tool,
    get_region_financial_metric_tool,
    get_region_gross_margin_million_tool,
    get_region_margin_percent_tool,
    compute_revenue_from_margin_tool,
    get_region_revenue_million_if_available_tool,
    get_random_news_headline_tool,
]

# -----------------------------------------------------------------------------
# Helper to build the agent ----------------------------------------------------
# -----------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the financial-analysis toolkit.

    Args:
        model_name (str): Identifier of the OpenAI chat model (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key; can be ``None`` when provided via env var.
        api_base (Optional[str]): Custom base URL for the OpenAI-compatible endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to execute.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous but finite
        return_full_result=True,
        verbosity_level=0,     # keep stdout clean; full trace stored separately
    )
    return agent


# -----------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the text file containing the system prompt")
    parser.add_argument("--output", required=True, help="File path where the agent's plain answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set in env)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and run
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    plain_answer = str(result.output).strip()

    verbose_payload = {
        "answer": plain_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(plain_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
