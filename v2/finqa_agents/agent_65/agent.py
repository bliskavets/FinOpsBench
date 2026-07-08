import argparse
import json
from pathlib import Path
from typing import Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific python helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_business_unit_id,
    get_firm_metric,
    get_annual_metric,
    calculate_percentage,
    get_random_financial_fact,
)

###############################################################################
# ❶  Wrap helpers into *smolagents* tools (with docstrings compatible with the
#    library – every argument must be documented).
###############################################################################


@_tool
def list_business_units_tool() -> list:
    """Return every business-unit name stored in the dataset.

    Returns:
        list: Alphabetically sorted names of business units.
    """

    return list_business_units()


@_tool
def get_business_unit_id_tool(name: str) -> int:
    """Translate a business-unit *name* to its internal numeric identifier.

    Args:
        name (str): Human-readable business-unit name (e.g. "CIB Markets").

    Returns:
        int: Database primary-key corresponding to *name*.
    """

    return get_business_unit_id(name)


@_tool
def get_firm_metric_tool(year: int, metric: str) -> float:
    """Fetch a firm-level metric for a given fiscal year.

    Args:
        year (int): Fiscal year (e.g. ``2016``).
        metric (str): Metric identifier (e.g. ``"net_interest_income_managed"``).

    Returns:
        float: Numeric value of *metric* for the specified *year*.
    """

    return get_firm_metric(year, metric)


@_tool
def get_annual_metric_tool(year: int, business_unit_id: int, metric: str) -> float:
    """Fetch a metric that applies to a *specific* business unit and year.

    Args:
        year (int): Fiscal year (e.g. ``2016``).
        business_unit_id (int): Internal identifier obtained from
            :pyfunc:`get_business_unit_id_tool`.
        metric (str): Metric name, such as ``"net_interest_income"``.

    Returns:
        float: Value for the requested combination of (*year*, *business_unit_id*, *metric*).
    """

    return get_annual_metric(year, business_unit_id, metric)


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio.  Must be non-zero.
        decimals (int, optional): Number of decimal places in the formatted
            percentage. Defaults to ``1``.

    Returns:
        str: Percentage string such as ``"13.4%"``.
    """

    return calculate_percentage(part, whole, decimals)


@_tool
def get_random_financial_fact_tool() -> str:
    """Return a random fun fact (mostly a distraction).

    Returns:
        str: Random JPMorgan Chase related trivia that is *not* required to
            solve the main task.
    """

    return get_random_financial_fact()

###############################################################################
# ❷  Helper that instantiates the ToolCallingAgent wired to our tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent with the full financial-analysis toolset.

    Args:
        model_name (str): OpenAI model id. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key.  If ``None`` the environment
            variable ``OPENAI_API_KEY`` is used.
        api_base (str, optional): Override the OpenAI base URL (for Azure etc.).

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    toolset = [
        list_business_units_tool,
        get_business_unit_id_tool,
        get_firm_metric_tool,
        get_annual_metric_tool,
        calculate_percentage_tool,
        get_random_financial_fact_tool,  # deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

###############################################################################
# ❸  Command-line entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the JPM CIB-share QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert message objects to strings for JSON serialisation
    verbose_dump = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dump, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
