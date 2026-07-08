import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation VM is expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_rating_categories,
    list_available_metrics,
    get_exposure_for_rating,
    get_all_metric_exposures_for_rating,
    get_net_exposures_for_year,
    compute_rounded_ratio,
)

###############################################################################
#                       ─── LLM-visible tool wrappers ───                    #
###############################################################################
# The @tool decorator bundled with *smolagents* inspects type hints.  Every
# public tool MUST therefore declare its return type explicitly.
###############################################################################


@_make_tool
def list_rating_categories_tool() -> List[str]:
    """Return every counter-party rating bucket stored in the dataset.

    Returns:
        List[str]:
            A list of rating-bucket names (case preserved). Example element is
            "aaa/aaa to aa-/aa3".
    """
    return list_rating_categories()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all exposure-metric identifiers recorded in the database.

    Returns:
        List[str]: Identifiers such as "net_exposure", "avg", "peak" or "dre".
    """
    return list_available_metrics()


@_make_tool
def get_exposure_for_rating_tool(
    rating_category: str, year: int, metric_name: str
) -> float:
    """Fetch a single exposure figure for a rating bucket / year / metric.

    Args:
        rating_category (str): Exact name of the rating bucket.
        year (int): Calendar year (e.g. 2014).
        metric_name (str): Exposure metric name – e.g. "net_exposure".

    Returns:
        float: Exposure amount (in *millions* of USD).
    """
    return get_exposure_for_rating(rating_category, year, metric_name)


@_make_tool
def get_all_metric_exposures_for_rating_tool(
    rating_category: str, year: int
) -> Dict[str, float]:
    """Return *every* exposure metric for one rating bucket in a given year.

    Args:
        rating_category (str): Rating bucket for which metrics are requested.
        year (int): Calendar year (e.g. 2014).

    Returns:
        Dict[str, float]: Mapping {metric_name: exposure_mn}.
    """
    return get_all_metric_exposures_for_rating(rating_category, year)


@_make_tool
def get_net_exposures_for_year_tool(year: int) -> List[Tuple[str, float]]:
    """Return all rating buckets with their *net_exposure* for the specified year.

    Args:
        year (int): Calendar year, e.g. 2014.

    Returns:
        List[Tuple[str, float]]: Each tuple is (rating_category, exposure_mn).
    """
    return get_net_exposures_for_year(year)


@_make_tool
def compute_rounded_ratio_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> str:
    """Divide ``numerator`` by ``denominator`` and round the result.

    Args:
        numerator (float): Dividend.
        denominator (float): Divisor.  Raises ``ZeroDivisionError`` if zero.
        decimals (int, optional): Decimal places to round to. Defaults to 1.

    Returns:
        str: Rounded ratio (e.g., "1.4").
    """
    return compute_rounded_ratio(numerator, denominator, decimals)

###############################################################################
#                           ─── Agent factory ───                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our wrappers."""

    tools = [
        list_rating_categories_tool,
        list_available_metrics_tool,
        get_exposure_for_rating_tool,
        get_all_metric_exposures_for_rating_tool,
        get_net_exposures_for_year_tool,
        compute_rounded_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include tool-call traces in verbose output
        return_full_result=True,
    )

###############################################################################
#                               ─── CLI ───                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent on the synthetic finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()