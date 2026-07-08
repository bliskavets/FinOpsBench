import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#  External dependency – `smolagents` MUST be available in the execution env
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  Finance-domain helper functions coming from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_company_segments,
    list_years_for_company_segment,
    list_available_metrics,
    get_segment_metric_amount,
    describe_metric,
    get_company_wide_metric_amount,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################
# NOTE:  smolagents inspects function *signatures* **and** *docstrings* to   #
# build a JSON schema for tool calling.  Each argument must be documented in  #
# a Google-style "Args:" block, or the package will raise a                     #
# `DocstringParsingException`.                                                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of company names present in the synthetic database."""

    return list_companies()


@_make_tool
def list_company_segments_tool(company: str) -> List[str]:
    """List the *segment names* that belong to a company.

    Args:
        company: Company name (case-insensitive match accepted).

    Returns:
        A list of segment names for the specified company, alphabetically
        sorted.
    """

    return list_company_segments(company)


@_make_tool
def list_years_for_company_segment_tool(company: str, segment: str) -> List[int]:
    """Return fiscal years that contain data for a (company, segment) pair.

    Args:
        company: Company name.
        segment: Segment name that belongs to the given company.

    Returns:
        Sorted list of fiscal years available for the requested key.
    """

    return list_years_for_company_segment(company, segment)


@_make_tool
def list_available_metrics_tool(company: str, segment: str, year: int) -> List[str]:
    """List metric names recorded for *company / segment / year*.

    Args:
        company: Company name.
        segment: Segment name.
        year: Fiscal year of interest.

    Returns:
        Alphabetically-sorted metric names.
    """

    return list_available_metrics(company, segment, year)


@_make_tool
def get_segment_metric_amount_tool(company: str, segment: str, year: int, metric: str) -> float:
    """Fetch the numeric amount (in millions USD) for a metric.

    Args:
        company: Company name.
        segment: Segment name.
        year: Fiscal year.
        metric: Metric whose value you want to retrieve.

    Returns:
        Amount expressed in *millions* of USD.
    """

    return get_segment_metric_amount(company, segment, year, metric)


@_make_tool
def describe_metric_tool(metric: str) -> str:
    """Return a short textual description of *metric* (no numbers).

    Args:
        metric: Name of the metric to describe.

    Returns:
        Human-readable description of the requested metric.
    """

    return describe_metric(metric)


@_make_tool
def get_company_wide_metric_amount_tool(company: str, year: int, metric: str) -> float:
    """Return *metric* summed across **all segments** for *company* in *year*.

    Args:
        company: Company name.
        year: Fiscal year.
        metric: Metric whose company-wide value you want.

    Returns:
        Aggregated amount (in millions USD).
    """

    return get_company_wide_metric_amount(company, year, metric)


###############################################################################
#                       Agent construction helper                             #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to all finance tools."""

    tools = [
        list_companies_tool,
        list_company_segments_tool,
        list_years_for_company_segment_tool,
        list_available_metrics_tool,
        get_segment_metric_amount_tool,
        describe_metric_tool,
        get_company_wide_metric_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,       # generous cap
        verbosity_level=20, # include reasoning & tool calls
        return_full_result=True,
    )


###############################################################################
#                             CLI entry-point                                 #
###############################################################################

def main() -> None:
    """Run the LLM agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file storing the full agent result incl. reasoning / tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent ---------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    final_answer: str = (getattr(agent_result, "output", "")).strip()
    reasoning_trace = {
        "output": getattr(agent_result, "output", None),
        "messages": str(getattr(agent_result, "messages", "")),
    }

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(reasoning_trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()