import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents – lightweight agent framework for
#                     function-calling LLMs
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation container will have it
    raise ImportError(
        "The `smolagents` package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    find_acquisitions_by_keyword,
    get_acquisition_id,
    get_metric_for_acquisition,
    calculate_ratio,
    round_to_one_decimal,
    get_market_indicator,
)

###############################################################################
# Tool wrappers – each function is decorated with @tool so that the agent can
# invoke it through the OpenAI function-calling interface.  The docstrings are
# written in **Google style**, which the `smolagents` JSON-schema generator can
# parse without issues.
###############################################################################


@_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return all acquisition names stored in the finance database.

    Returns:
        List[str]: A list containing every acquisition's human-readable name.
    """

    return list_all_acquisitions()


@_tool
def find_acquisitions_by_keyword_tool(keyword: str) -> List[str]:
    """Find acquisitions whose name or description contains a keyword.

    Args:
        keyword (str): Case-insensitive substring to search for (e.g. ``"winkler"``).

    Returns:
        List[str]: A list of acquisition names that match the supplied keyword. The
            list can be empty if no matches are found.
    """

    return find_acquisitions_by_keyword(keyword)


@_tool
def get_acquisition_id_tool(acquisition_name: str) -> int:
    """Translate an acquisition name into its internal numeric identifier.

    Args:
        acquisition_name (str): The exact human-readable name of an acquisition as
            returned by :pyfunc:`list_all_acquisitions_tool`.

    Returns:
        int: The primary-key ID for the acquisition in the database.
    """

    return get_acquisition_id(acquisition_name)


@_tool
def get_metric_for_acquisition_tool(acquisition_name: str, metric_name: str) -> float:
    """Fetch a numeric metric for a specific acquisition.

    Args:
        acquisition_name (str): Human-readable name of the acquisition (e.g. "Mark Winkler Portfolio").
        metric_name (str): Metric to retrieve (e.g. "total real estate investments").

    Returns:
        float: The metric value associated with the acquisition.
    """

    return get_metric_for_acquisition(acquisition_name, metric_name)


@_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``(numerator / denominator * 100)`` without rounding.

    Args:
        numerator (float): The numerator of the ratio.
        denominator (float): The denominator of the ratio. Must be non-zero.

    Returns:
        float: The unrounded percentage value.
    """

    return calculate_ratio(numerator, denominator)


@_tool
def round_to_one_decimal_tool(value: float) -> float:
    """Round a floating-point value to one decimal place.

    Args:
        value (float): Number to round.

    Returns:
        float: Value rounded to a single decimal place.
    """

    return round_to_one_decimal(value)


# ––– Distraction tool –––––––––––––––––––––––––––––––––––––––––––––––––––––––
@_tool
def get_market_indicator_tool(indicator: str, year: int) -> float:
    """Return a macro-economic indicator (not required for the main task).

    Args:
        indicator (str): Name of the indicator (e.g. ``"CPI Inflation"``).
        year (int): Calendar year of interest (e.g. ``2006``).

    Returns:
        float: Indicator value for the requested year.
    """

    return get_market_indicator(indicator, year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a `ToolCallingAgent` wired to our finance-domain tools.

    Args:
        model_name (str, optional): Name of the OpenAI chat model to use. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): OpenAI API key. If *None*, the
            environment variable ``OPENAI_API_KEY`` is used. Defaults to *None*.
        api_base (Optional[str], optional): Alternative base URL for compatible
            API endpoints. Defaults to *None*.

    Returns:
        ToolCallingAgent: A ready-to-run agent instance.
    """

    tool_registry = [
        list_all_acquisitions_tool,
        find_acquisitions_by_keyword_tool,
        get_acquisition_id_tool,
        get_metric_for_acquisition_tool,
        calculate_ratio_tool,
        round_to_one_decimal_tool,
        get_market_indicator_tool,  # deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,  # ample room for reasoning & calls
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM-driven agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="Location where the agent's FINAL answer is saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name to use")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Optional OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Ensure the verbose payload is JSON-serialisable
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
