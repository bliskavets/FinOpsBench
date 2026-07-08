import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment is expected to provide smolagents
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_available_dividend_forecast_periods,
    get_forecast_id_by_description,
    get_metric_value_for_forecast,
    get_announcement_id_from_forecast,
    get_dividend_details,
    convert_periodic_to_annual,
    get_remaining_share_repurchase_authorization,
)

###############################################################################
# Wrap the domain functions with the smolagents `tool` decorator
###############################################################################


@_make_tool
def get_available_dividend_forecast_periods_tool() -> List[str]:
    """Return all dividend-forecast period descriptions.

    Returns:
        List[str]: A list of textual descriptions such as
        ``["next twelve months", "fiscal 2018", ...]``.
    """

    return get_available_dividend_forecast_periods()


@_make_tool
def get_forecast_id_by_description_tool(period_description: str) -> int:
    """Resolve a dividend-forecast period description to its internal ID.

    Args:
        period_description (str): The human-readable period label, e.g.
            ``"next twelve months"``.

    Returns:
        int: The integer ID for the requested forecast period.
    """

    return get_forecast_id_by_description(period_description)


@_make_tool
def get_metric_value_for_forecast_tool(forecast_id: int, metric: str) -> float:
    """Fetch a numeric metric value for a specific dividend forecast.

    Args:
        forecast_id (int): The internal ID of the dividend forecast.
        metric (str): The metric name to retrieve (for this task we need
            ``"total_dividends"``).

    Returns:
        float: The metric value in **millions of USD**.
    """

    return get_metric_value_for_forecast(forecast_id, metric)


@_make_tool
def get_announcement_id_from_forecast_tool(forecast_id: int) -> int:
    """Return the dividend-announcement ID associated with a forecast.

    Args:
        forecast_id (int): Internal ID of the dividend forecast.

    Returns:
        int: The corresponding dividend-announcement ID.
    """

    return get_announcement_id_from_forecast(forecast_id)


@_make_tool
def get_dividend_details_tool(announcement_id: int) -> Tuple[str, float, str]:
    """Retrieve details of a dividend announcement.

    Args:
        announcement_id (int): Internal ID of the dividend announcement.

    Returns:
        Tuple[str, float, str]: ``(announcement_date, dividend_per_share, frequency)``.
    """

    return get_dividend_details(announcement_id)


@_make_tool
def convert_periodic_to_annual_tool(dividend_per_share: float, frequency: str) -> float:
    """Convert a per-period dividend into an annualised per-share amount.

    Args:
        dividend_per_share (float): Amount paid per share each period (USD).
        frequency (str): Payment frequency – "quarterly", "semi-annual", or "annual".

    Returns:
        float: Annualised dividend per share in USD.
    """

    return convert_periodic_to_annual(dividend_per_share, frequency)


@_make_tool
def get_remaining_share_repurchase_authorization_tool(as_of_date: str) -> float:
    """Return the remaining share-repurchase authorisation on a given date.

    This tool is *not* needed to answer the current question but is provided
    as part of the available tool-set.

    Args:
        as_of_date (str): ISO-formatted date (yyyy-mm-dd) for which the
            remaining authorisation should be fetched.

    Returns:
        float: Remaining authorisation in millions of USD.
    """

    return get_remaining_share_repurchase_authorization(as_of_date)


TOOLS = [
    get_available_dividend_forecast_periods_tool,
    get_forecast_id_by_description_tool,
    get_metric_value_for_forecast_tool,
    get_announcement_id_from_forecast_tool,
    get_dividend_details_tool,
    convert_periodic_to_annual_tool,
    get_remaining_share_repurchase_authorization_tool,  # distractor
]


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools.

    Args:
        model_name (str): The chat-model identifier for the OpenAI backend.
        api_key (Optional[str]): OpenAI API key (if required in the environment).
        api_base (Optional[str]): Alternative API base URL for self-hosted models.

    Returns:
        ToolCallingAgent: A fully initialised agent ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,  # More than enough for this task
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system-prompt text file used to prime the agent",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the agent's *final* answer (string) will be written",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's conversation & reasoning trace",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="OpenAI chat-model name (default: gpt-3.5-turbo-0613)",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
