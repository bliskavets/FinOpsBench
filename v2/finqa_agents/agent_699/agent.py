import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import DOMAIN-SPECIFIC helper functions from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names as _list_all_metric_names,
    get_metric_id as _get_metric_id,
    list_available_years as _list_available_years,
    get_metric_value_raw as _get_metric_value_raw,
    convert_unit_to_million as _convert_unit_to_million,
    convert_currency_to_usd as _convert_currency_to_usd,
    get_metric_value_in_millions_usd as _get_metric_value_in_millions_usd,
)

###############################################################################
#  Tool wrappers – each with Google-style docstrings (required by smolagents) #
###############################################################################

@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return an alphabetically-sorted list of every metric label stored.

    Returns:
        A list containing all metric names present in the finance database.
    """
    return _list_all_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric ID corresponding to *metric_name*.

    Args:
        metric_name: The plain-text label of the metric (e.g., "rental_expense_net").

    Returns:
        The primary-key identifier used for this metric inside the database.
    """
    return _get_metric_id(metric_name)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """List all fiscal years for which *metric_name* has stored data.

    Args:
        metric_name: The metric whose available years you wish to inspect.

    Returns:
        A sorted list of 4-digit fiscal years.
    """
    return _list_available_years(metric_name)


@_make_tool
def get_metric_value_raw_tool(metric_name: str, year: int) -> Dict[str, Any]:
    """Retrieve the raw value/unit/currency triple for a metric & year.

    Args:
        metric_name: Target metric label.
        year: Fiscal year of interest (e.g., 2005).

    Returns:
        A dict with keys ``value`` (float), ``unit`` (str) and ``currency`` (str).
    """
    return _get_metric_value_raw(metric_name, year)


@_make_tool
def convert_unit_to_million_tool(value: float, unit: str) -> float:
    """Convert *value* expressed in *unit* to **millions** (no FX conversion).

    Args:
        value: The numeric amount to convert.
        unit: Original measurement unit – one of ``"thousand"``, ``"million"`` or ``"billion"``.

    Returns:
        The equivalent amount expressed in *millions* of the reporting currency.
    """
    return _convert_unit_to_million(value, unit)


@_make_tool
def convert_currency_to_usd_tool(value: float, currency: str, year: int) -> float:
    """Convert *value* (in millions) from *currency* to USD.

    Args:
        value: Amount expressed in millions of the *input* currency.
        currency: ISO-4217 currency code (e.g., "EUR").
        year: Fiscal year whose average FX rate should be used.

    Returns:
        Equivalent amount expressed in millions of USD.
    """
    return _convert_currency_to_usd(value, currency, year)


@_make_tool
def get_metric_value_in_millions_usd_tool(metric_name: str, year: int) -> float:
    """Return the metric value in *millions of USD* (unit & FX adjusted).

    Args:
        metric_name: Metric label to retrieve.
        year: Fiscal year of interest.

    Returns:
        The finalized value expressed in millions of USD.
    """
    return _get_metric_value_in_millions_usd(metric_name, year)


########################
# Agent construction   #
########################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the finance tools."""

    tools = [
        list_all_metric_names_tool,
        get_metric_id_tool,
        list_available_years_tool,
        get_metric_value_raw_tool,
        convert_unit_to_million_tool,
        convert_currency_to_usd_tool,
        get_metric_value_in_millions_usd_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


########################
# Command-line interface
########################

def main() -> None:  # noqa: D401
    """Run the LLM-driven agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
