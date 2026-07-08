import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation environment is expected to provide
# the *smolagents* package at runtime.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic coming from our augmented toolset.
# ---------------------------------------------------------------------------
import tools_augmented as ta

# ---------------------------------------------------------------------------
# Helper – wrap each public function we want to expose to the LLM with the
# @tool decorator **and** provide a fully-specified Google-style docstring so
# that *smolagents* can auto-generate a JSON schema for the function.
# ---------------------------------------------------------------------------

@_tool
def get_metric_id(metric_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a given *metric* name.

    Args:
        metric_name (str): The textual name of the metric as stored in the
            database, e.g. ``"expected_volatility"``.

    Returns:
        int: The surrogate ``metric_id`` that uniquely identifies the metric
            inside the relational schema.
    """
    return ta.get_metric_id(metric_name)


@_tool
def get_year_id(year: int) -> int:  # noqa: D401
    """Return the surrogate identifier for a fiscal *year*.

    Args:
        year (int): Calendar year, for example ``2008``.

    Returns:
        int: The ``year_id`` primary-key value in the ``fiscal_years`` table.
    """
    return ta.get_year_id(year)


@_tool
def get_option_assumption_value(year: int, metric_name: str) -> float:  # noqa: D401
    """Generic accessor that retrieves a metric value for a given year.

    Args:
        year (int): Calendar year (e.g. ``2007``).
        metric_name (str): Name of the metric (e.g. ``"expected_volatility"``).

    Returns:
        float: The numeric value stored in the database for *metric_name* in
            the specified *year*.
    """
    return ta.get_option_assumption_value(year, metric_name)


@_tool
def get_expected_volatility_ratio(year: int) -> float:  # noqa: D401
    """Return the expected stock-price volatility (ratio) for *year*.

    Args:
        year (int): Calendar year, e.g. ``2008``.

    Returns:
        float: Expected volatility expressed as a ratio (e.g. ``0.3845``).
    """
    return ta.get_expected_volatility_ratio(year)


@_tool
def compute_percentage_change(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentual change from *old_value* to *new_value*.

    Args:
        new_value (float): The value for the more recent period.
        old_value (float): The value for the prior period.

    Returns:
        float: Percentual change expressed in percent (e.g. ``4.57``).
    """
    return ta.compute_percentage_change(new_value, old_value)


@_tool
def floor_to_one_decimal(value: float) -> str:  # noqa: D401
    """Floor *value* to one decimal place and append a percent sign.

    Args:
        value (float): Percentage value that requires formatting.

    Returns:
        str: A string such as ``"4.5%"`` (always one decimal place).
    """
    return ta.floor_to_one_decimal(value)


# --------------------------  Distraction tools  ---------------------------

@_tool
def get_dividend_yield_percent(year: int) -> float:  # noqa: D401
    """Return dividend yield for *year* (noise helper).

    Args:
        year (int): Calendar year.

    Returns:
        float: Dividend yield expressed as a percentage (e.g. ``3.75`` for 3.75%).
    """
    return ta.get_dividend_yield_percent(year)


@_tool
def get_weighted_average_fair_value(year: int) -> float:  # noqa: D401
    """Return weighted-average fair value of options granted (noise helper).

    Args:
        year (int): Calendar year.

    Returns:
        float: Fair value in USD.
    """
    return ta.get_weighted_average_fair_value(year)


@_tool
def list_metrics_for_year(year: int) -> List[str]:  # noqa: D401
    """List all metric names that have recorded values for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        List[str]: Alphabetically sorted metric names.
    """
    return ta.list_metrics_for_year(year)


@_tool
def list_years_with_metric(metric_name: str) -> List[int]:  # noqa: D401
    """Return all fiscal years that contain *metric_name*.

    Args:
        metric_name (str): Name of the metric, e.g. ``"dividend_yield"``.

    Returns:
        List[int]: Sorted list of calendar years.
    """
    return ta.list_years_with_metric(metric_name)


@_tool
def get_market_closing_price(year: int) -> float:  # noqa: D401
    """Return synthetic market closing price for the company in *year* (decoy).

    Args:
        year (int): Calendar year.

    Returns:
        float: Closing price in USD.
    """
    return ta.get_market_closing_price(year)


# ---------------------------------------------------------------------------
# Factory that wires together the model and the above tool wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *ToolCallingAgent* for this task.

    Args:
        model_name (str): Identifier of the chat model (OpenAI-style name).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom API base URL, if required.

    Returns:
        ToolCallingAgent: A fully configured agent ready for `.run()`.
    """
    tool_objects = [
        get_metric_id,
        get_year_id,
        get_option_assumption_value,
        get_expected_volatility_ratio,
        compute_percentage_change,
        floor_to_one_decimal,
        get_dividend_yield_percent,
        get_weighted_average_fair_value,
        list_metrics_for_year,
        list_years_with_metric,
        get_market_closing_price,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,         # prevent infinite loops
        verbosity_level=20,   # capture intermediate reasoning for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the LLM agent with the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI style)")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt from disk
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent & execute
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    full_result = agent.run(system_prompt)
    answer_str: str = full_result.output.strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(answer_str, encoding="utf-8")
    # Serialise the full result (includes messages, tool calls, etc.)
    Path(args.output_verbose).write_text(json.dumps(full_result, default=str, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
