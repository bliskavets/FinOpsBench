import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must be available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "This script requires the 'smolagents' package. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_metrics,
    get_metric_value,
    get_treasury_shares,
    calculate_percentage_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Tool wrappers – exposed to the LLM through smolagents
# ---------------------------------------------------------------------------


@make_tool
def list_companies_tool() -> List[Tuple[str, str]]:  # noqa: D401
    """List all companies stored in the synthetic finance database.

    Returns:
        List[Tuple[str, str]]: A list where each element is ``(ticker, company_name)``.
    """

    return list_companies()


@make_tool
def list_metrics_tool() -> List[Tuple[str, str]]:  # noqa: D401
    """List every financial metric tracked in the database.

    Returns:
        List[Tuple[str, str]]: Each entry is ``(metric_code, description)``.
    """

    return list_metrics()


@make_tool
def get_metric_value_tool(ticker: str, metric_code: str, year: int) -> float:  # noqa: D401
    """Fetch a numeric value for a *(ticker, metric_code, year)* triplet.

    Args:
        ticker: Stock‐market symbol, e.g. ``"LMCO"``.
        metric_code: Internal metric identifier, e.g. ``"basic_shares"``.
        year: Fiscal year of interest, e.g. ``2016``.

    Returns:
        float: The requested metric value.
    """

    return get_metric_value(ticker, metric_code, year)


@make_tool
def get_treasury_shares_tool(ticker: str, year: int) -> float:  # noqa: D401
    """Return the number of treasury shares (distractor metric).

    Args:
        ticker: Company ticker symbol.
        year: Fiscal year.

    Returns:
        float: Treasury shares held (in millions).
    """

    return get_treasury_shares(ticker, year)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent data point.
        old_value: The historical data point to compare against.

    Returns:
        float: Percentage change expressed as a signed float (e.g., ``-3.5``).
    """

    return calculate_percentage_change(new_value, old_value)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage to format.
        decimals: Number of decimal places to display (default ``1``).

    Returns:
        str: Formatted percentage string, e.g., ``"-3.5%"``.
    """

    return format_percentage(value, decimals)


TOOLS = [
    list_companies_tool,
    list_metrics_tool,
    get_metric_value_tool,
    get_treasury_shares_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Utility for safe JSON serialisation of ChatMessage objects
# ---------------------------------------------------------------------------

def _serialise_messages(raw_messages):
    """Convert smolagents' ChatMessage objects to JSON-serialisable dicts."""
    try:
        from smolagents.schema import ChatMessage  # type: ignore
    except ImportError:
        ChatMessage = None  # pragma: no cover

    serialised = []
    if raw_messages is None:
        return serialised

    for m in raw_messages:
        if ChatMessage is not None and isinstance(m, ChatMessage):
            serialised.append({"role": m.role, "content": m.content})
        else:
            serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent for the EPS task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning trace will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the LLM provider.")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult

    final_answer: str = getattr(result, "output", str(result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise messages for debugging
    messages_serialised = _serialise_messages(getattr(result, "messages", None))
    verbose_payload = {"output": final_answer, "messages": messages_serialised}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
