import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # evaluation environment provides this
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (talk to the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    fetch_quarterly_metric,
    sum_quarters,
    fetch_single_quarter_metric,
    get_metric_friendly_name,
    list_metrics_with_friendly_names,
)

# ---------------------------------------------------------------------------
# Wrapper functions exposed as **tools** to the LLM.  The docstrings follow a
# Google-style format so that *smolagents* can auto-generate JSON schemas.
# ---------------------------------------------------------------------------


@_tool
def list_available_metrics_tool() -> List[str]:
    """Return all *metric codes* present in the database.

    Returns:
        List[str]: A list of metric codes such as ``["CAPEX", "OPEX"]``.
    """

    return list_available_metrics()


@_tool
def list_years_for_metric_tool(metric_code: str) -> List[int]:
    """List every fiscal year that contains data for *metric_code*.

    Args:
        metric_code (str): Canonical metric code, e.g. ``"CAPEX"``.

    Returns:
        List[int]: Sorted list of years that have at least one quarterly entry
        for the specified metric.
    """

    return list_years_for_metric(metric_code)


@_tool
def fetch_quarterly_metric_tool(year: int, metric_code: str) -> List[float]:
    """Retrieve the *four* quarterly values for the given metric & year.

    Args:
        year (int): Fiscal year, e.g. ``2013``.
        metric_code (str): Metric code such as ``"CAPEX"``.

    Returns:
        List[float]: A length-4 list of quarterly figures (in millions),
        ordered Q1–Q4.
    """

    return fetch_quarterly_metric(year, metric_code)


@_tool
def sum_quarters_tool(values: List[float]) -> float:
    """Return the sum of the supplied list of numbers.

    Args:
        values (List[float]): Quarterly amounts in millions.

    Returns:
        float: The total of all items in *values*.
    """

    return sum_quarters(values)


# ---------------------------------------------------------------------------
# Supplementary / distracting tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_tool
def fetch_single_quarter_metric_tool(year: int, quarter: int, metric_code: str) -> float:
    """Fetch the amount for a *single* quarter of the given metric.

    Args:
        year (int): Fiscal year, e.g. ``2012``.
        quarter (int): Quarter number (1–4).
        metric_code (str): Metric code such as ``"CAPEX"``.

    Returns:
        float: The requested quarter's value in millions.
    """

    return fetch_single_quarter_metric(year, quarter, metric_code)


@_tool
def get_metric_friendly_name_tool(metric_code: str) -> str:
    """Translate an internal metric code into a human-friendly name.

    Args:
        metric_code (str): Metric code, e.g. ``"CAPEX"``.

    Returns:
        str: Human-readable name such as ``"Capital Expenditures"``.
    """

    return get_metric_friendly_name(metric_code)


@_tool
def list_metrics_with_friendly_names_tool() -> List[Tuple[str, str]]:
    """Return every metric code together with its friendly name.

    Returns:
        List[Tuple[str, str]]: A list like ``[("CAPEX", "Capital Expenditures"), …]``.
    """

    return list_metrics_with_friendly_names()


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a ``ToolCallingAgent``.

    Args:
        model_name (str, optional): Chat-model name. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): OpenAI-compatible API key.
        api_base (Optional[str], optional): Alternate base URL (Azure, etc.).

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_objects = [
        list_available_metrics_tool,
        list_years_for_metric_tool,
        fetch_quarterly_metric_tool,
        sum_quarters_tool,
        fetch_single_quarter_metric_tool,  # distraction
        get_metric_friendly_name_tool,     # distraction
        list_metrics_with_friendly_names_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if applicable)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # smolagents returns an object whose ``output`` attr holds the answer.
    final_answer: str
    if hasattr(result, "output"):
        final_answer = str(result.output)
    else:
        final_answer = str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": str(getattr(result, "messages", "")),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
