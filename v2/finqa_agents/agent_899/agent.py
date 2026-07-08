import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party: smolagents                                                     
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment supplies it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented finance toolset)                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_metric_ids_by_keyword,
    get_metric_name,
    get_year_id,
    get_rate_for_metric_year,
    compute_percentage_point_difference,
    list_all_metrics,
    get_rates_for_metric,
)

###############################################################################
# TOOL WRAPPERS – exposed to the LLM agent                                   #
###############################################################################

@_tool
def find_metric_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Search metric names that contain **keyword** (case-insensitive).

    Args:
        keyword: Sub-string to search for (e.g. "gaap").
    Returns:
        A list of matching metric IDs.  The list may be empty if no match is
        found.
    """
    return find_metric_ids_by_keyword(keyword)


@_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Retrieve the full metric name for **metric_id**.

    Args:
        metric_id: Identifier previously returned by a search tool.
    Returns:
        Human-readable metric name corresponding to *metric_id*.
    """
    return get_metric_name(metric_id)


@_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar **year** (e.g. 2017) into the internal surrogate key.

    Args:
        year: Calendar year to convert.
    Returns:
        Integer surrogate identifier used in the database for the given year.
    """
    return get_year_id(year)


@_tool
def get_rate_for_metric_year_tool(metric_id: int, year_id: int) -> float:
    """Fetch the numeric percentage for the (**metric_id**, **year_id**) tuple.

    Args:
        metric_id: Metric identifier.
        year_id:  Surrogate year identifier (obtain via *get_year_id_tool*).
    Returns:
        Numeric tax-rate value (e.g. 40.1 for 40.1%).
    """
    return get_rate_for_metric_year(metric_id, year_id)


@_tool
def compute_percentage_point_difference_tool(a: float, b: float, decimals: int = 1) -> str:
    """Compute and format *(a − b)* as a percentage-point difference.

    Args:
        a: Minuend (first numeric value).
        b: Subtrahend (second numeric value).
        decimals: Number of decimal places in the formatted result (default 1).
    Returns:
        String representing the difference with a trailing percent sign, e.g.
        "9.3%".
    """
    return compute_percentage_point_difference(a, b, decimals)


# ---------------------------- supplementary tools -------------------------- #

@_tool
def list_all_metrics_tool() -> List[Tuple[int, str]]:
    """Return *all* (metric_id, metric_name) pairs available in the database.

    Returns:
        List containing a tuple for every metric in the database.  Primarily a
        distraction – not needed for the optimal solution path.
    """
    return list_all_metrics()


@_tool
def get_rates_for_metric_tool(metric_id: int) -> List[Tuple[int, float]]:
    """Return every (year, rate) pair for **metric_id**.

    Args:
        metric_id: Identifier of the metric of interest.
    Returns:
        List of tuples where each tuple is *(year, rate)*.
    """
    return get_rates_for_metric(metric_id)


###############################################################################
# Helper: construct ToolCallingAgent                                         #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the above wrappers.

    Args:
        model_name: Name/ID of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (if required).
        api_base:   Optional custom base URL for the model provider.
    Returns:
        Configured *ToolCallingAgent* ready to run.
    """

    tools = [
        find_metric_ids_by_keyword_tool,
        get_metric_name_tool,
        get_year_id_tool,
        get_rate_for_metric_year_tool,
        compute_percentage_point_difference_tool,
        list_all_metrics_tool,
        get_rates_for_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning in verbose output
        return_full_result=True,
    )

###############################################################################
# CLI ENTRY-POINT                                                            #
###############################################################################


def main() -> None:  # noqa: D401 – imperative runner
    """Execute the LLM agent and persist its outputs (answer + verbose JSON)."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full agent result")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ---------------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
    }

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    with Path(args.output_verbose).open("w", encoding="utf-8") as fp:
        json.dump(verbose_payload, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()