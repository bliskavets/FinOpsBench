import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation harness must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented version)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_period_end_dates,
    list_home_equity_product_codes,
    get_home_equity_notional,
    list_consumer_mortgage_segments,
    get_consumer_mortgage_notional,
    list_auto_brands,
    get_auto_loan_notional,
)

###############################################################################
# smolagents tool wrappers – the docstrings MUST include Google-style Args/Returns
###############################################################################


@_tool
def list_reporting_period_end_dates_tool() -> List[str]:
    """Return all period-end dates for which balance data exist.

    Returns:
        List[str]: ISO-8601 strings such as ``"2015-12-31"``.
    """
    return list_reporting_period_end_dates()


@_tool
def list_home_equity_product_codes_tool() -> List[str]:
    """Return product codes that constitute Citi's home-equity portfolio.

    Returns:
        List[str]: Codes like ``"FIXED"`` and ``"HELOC"``.
    """
    return list_home_equity_product_codes()


@_tool
def get_home_equity_notional_tool(period_end: str, product_code: str) -> float:  # noqa: D401
    """Get the outstanding balance for *product_code* on *period_end*.

    Args:
        period_end (str): Reporting period-end date in ISO-8601 format
            (e.g. ``"2015-12-31"``).
        product_code (str): Home-equity product code, for example ``"HELOC"``
            or ``"FIXED"``.

    Returns:
        float: Outstanding balance (*billions* of USD).
    """
    return get_home_equity_notional(period_end, product_code)


# ---------------------------------------------------------------------------
# Distractor wrappers – *not* required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_tool
def list_consumer_mortgage_segments_tool() -> List[str]:
    """List consumer-mortgage credit segments present in the data.

    Returns:
        List[str]: Segments such as ``"Prime"`` or ``"Sub-Prime"``.
    """
    return list_consumer_mortgage_segments()


@_tool
def get_consumer_mortgage_notional_tool(period_end: str, segment: str) -> float:
    """Return the consumer-mortgage notional for *segment* at *period_end*.

    Args:
        period_end (str): Reporting period-end date (ISO-8601).
        segment (str): Consumer-mortgage segment (e.g. ``"Prime"``).

    Returns:
        float: Notional in billions of USD.
    """
    return get_consumer_mortgage_notional(period_end, segment)


@_tool
def list_auto_brands_tool() -> List[str]:
    """Return the car brands represented in the auto-loan portfolio.

    Returns:
        List[str]: Auto brands (distractor information).
    """
    return list_auto_brands()


@_tool
def get_auto_loan_notional_tool(period_end: str, brand: str) -> float:
    """Return the auto-loan notional for *brand* at *period_end*.

    Args:
        period_end (str): Reporting period-end date (ISO-8601).
        brand (str): Car brand name.

    Returns:
        float: Notional in billions of USD.
    """
    return get_auto_loan_notional(period_end, brand)


###############################################################################
# Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the financial-analysis tools.

    Args:
        model_name (str): Underlying chat model to use (e.g. ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional alternative base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_list = [
        list_reporting_period_end_dates_tool,
        list_home_equity_product_codes_tool,
        get_home_equity_notional_tool,
        # Distractors ---------------------------------------------------
        list_consumer_mortgage_segments_tool,
        get_consumer_mortgage_notional_tool,
        list_auto_brands_tool,
        get_auto_loan_notional_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its answer & verbose log."""

    parser = argparse.ArgumentParser(description="Run the home-equity QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write full agent log as JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for the provider")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()