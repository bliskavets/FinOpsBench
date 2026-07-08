import argparse
import json
from pathlib import Path
from typing import Optional, List, Union

# ---------------------------------------------------------------------------
# External deps (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – evaluation infra is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_segment_id,
    get_yearly_amount,
    get_quarterly_amount,
    compute_percentage_change,
    calculate_variation_between_percentages,
    get_total_yearly_amount,
    get_random_industry_benchmark,
)

###############################################################################
#  1️⃣  Expose wrappers around every helper function so that the LLM can call  #
#      them via the smolagents tooling layer.  Each wrapper **must** provide   #
#      a complete Google-style docstring with argument descriptions—otherwise  #
#      smolagents will refuse to create the JSON schema.                      #
###############################################################################

@_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of every operating segment currently stored in the DB.

    Returns:
        List[str]: Alphabetically-sorted list of segment names.
    """
    return list_all_segments()


@_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a human-readable segment name into its numeric identifier.

    Args:
        segment_name (str): The exact or case-insensitive name of the segment
            whose internal ID should be fetched.

    Returns:
        int: The primary-key `segment_id` corresponding to *segment_name*.
    """
    return get_segment_id(segment_name)


@_tool
def get_yearly_amount_tool(segment_identifier: Union[int, str], year: int) -> float:
    """Retrieve the yearly figure for the specified segment & fiscal year.

    Args:
        segment_identifier (Union[int, str]): Either the numeric *segment_id* or
            the segment's *name*.  The helper will resolve names to IDs under
            the hood.
        year (int): Calendar year for which the amount is requested (e.g., 2015).

    Returns:
        float: Reported amount (in **thousands** of USD) for the segment/year.
    """
    return get_yearly_amount(segment_identifier, year)


@_tool
def get_quarterly_amount_tool(segment_name: str, year: int, quarter: int) -> float:
    """Fetch a single quarterly amount (mostly a distractor for this task).

    Args:
        segment_name (str): Name of the segment (case-insensitive match).
        year (int): Fiscal year (e.g., 2014).
        quarter (int): Quarter number (1-4).

    Returns:
        float: Amount for the given quarter (thousands USD).
    """
    return get_quarterly_amount(segment_name, year, quarter)


@_tool
def compute_percentage_change_tool(start_amount: float, end_amount: float) -> float:
    """Compute the percentage change between two monetary figures.

    Args:
        start_amount (float): Baseline amount (denominator).
        end_amount (float): Comparative amount (numerator).

    Returns:
        float: Percentage change from *start_amount* to *end_amount*.
              Negative values represent decreases.
    """
    return compute_percentage_change(start_amount, end_amount)


@_tool
def calculate_variation_between_percentages_tool(pct_a: float, pct_b: float) -> float:
    """Return the absolute difference between two percentage figures.

    Args:
        pct_a (float): First percentage value (e.g., -3.5).
        pct_b (float): Second percentage value.

    Returns:
        float: |pct_a – pct_b| measured in percentage points.
    """
    return calculate_variation_between_percentages(pct_a, pct_b)


# ------------------ supplementary / potentially distracting tools -----------

@_tool
def get_total_yearly_amount_tool(year: int) -> float:
    """Return the consolidated amount across *all* segments for a given year.

    Args:
        year (int): Fiscal year of interest.

    Returns:
        float: Total across segments (thousands USD).
    """
    return get_total_yearly_amount(year)


@_tool
def get_random_industry_benchmark_tool(metric_name: str) -> float:
    """Provide a fabricated industry benchmark for the supplied metric name.

    This is a decoy utility—its output is correct but irrelevant to the
    immediate question.

    Args:
        metric_name (str): Arbitrary key used to seed the pseudo-random value.

    Returns:
        float: Deterministic pseudo-random benchmark value.
    """
    return get_random_industry_benchmark(metric_name)

###############################################################################
#  2️⃣  Factory that creates the smolagents.ToolCallingAgent wired to our tools #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure the LLM-powered agent.

    Args:
        model_name (str, optional): Identifier of the chat model to use.
        api_key (str, optional): API key for the OpenAI-compatible backend.
        api_base (str, optional): Alternative base URL for self-hosted endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_all_segments_tool,
        get_segment_id_tool,
        get_yearly_amount_tool,
        get_quarterly_amount_tool,
        compute_percentage_change_tool,
        calculate_variation_between_percentages_tool,
        get_total_yearly_amount_tool,
        get_random_industry_benchmark_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#  3️⃣  Command-line interface                                                #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent on the provided system prompt and persist the answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – may be monkey-patched in tests)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (rarely needed)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt supplied by the environment
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and invoke the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # Ensure the conversation is JSON-serialisable for debugging purposes
    verbose_payload = {
        "output": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in agent_result.messages],
    }

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs for the downstream evaluation harness
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()