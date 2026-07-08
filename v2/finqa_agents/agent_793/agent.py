import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval environment provides this
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`. "
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_preferred_stock_series,
    list_redemption_events_for_security,
    get_event_metric_value,
    multiply_numbers,
)

# ---------------------------------------------------------------------------
# Wrap helper functions into smolagents.Tool objects
# Each wrapped function MUST contain *full* type hints so that smolagents can
# auto-generate a JSON schema.
# ---------------------------------------------------------------------------

@make_tool
def list_preferred_stock_series_tool() -> List[str]:
    """Return the names of every preferred-stock series issued by the company.

    Returns:
        List[str]: Each item is the exact security name (e.g. "Series M Preferred Stock").
    """
    return list_preferred_stock_series()


@make_tool
def list_redemption_events_for_security_tool(security_name: str) -> List[Tuple[str, str]]:  # type: ignore[override]
    """List all redemption events for a specific security.

    Args:
        security_name (str): Exact name of the security (for example
            "Series M Preferred Stock").

    Returns:
        List[Tuple[str, str]]: A list of (action_date, description) pairs sorted
        by date ascending where:
            * action_date – ISO-8601 date string (YYYY-MM-DD)
            * description – Short free-text description of the event.
    """
    return list_redemption_events_for_security(security_name)


@make_tool
def get_event_metric_value_tool(security_name: str, action_date: str, metric_name: str) -> Optional[int]:  # type: ignore[override]
    """Return an integer metric associated with a redemption event.

    Args:
        security_name (str): Exact security name.
        action_date (str): ISO date string of the event (YYYY-MM-DD).
        metric_name (str): Metric name (e.g., "shares" or "price_per_share").

    Returns:
        Optional[int]: Metric value if present, otherwise ``None``.
    """
    return get_event_metric_value(security_name, action_date, metric_name)


@make_tool
def multiply_numbers_tool(a: int, b: int) -> int:  # type: ignore[override]
    """Multiply two integers.

    Args:
        a (int): First factor.
        b (int): Second factor.

    Returns:
        int: The product ``a * b``.
    """
    return multiply_numbers(a, b)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to our domain tools."""

    tools = [
        list_preferred_stock_series_tool,
        list_redemption_events_for_security_tool,
        get_event_metric_value_tool,
        multiply_numbers_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=1,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple script
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent for the PNC redemption task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write full JSON reasoning + tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent -----------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
