import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3-rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic implemented in our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_dim_id as _get_year_dim_id,
    get_metric_dim_id as _get_metric_dim_id,
    get_metric_amount as _get_metric_amount,
    get_metric_unit as _get_metric_unit,
    fetch_metric_amount_by_year as _fetch_metric_amount_by_year,
    subtract as _subtract,
    divide as _divide,
    multiply as _multiply,
    list_all_metric_names as _list_all_metric_names,
    get_goodwill_impairment_amount as _get_goodwill_impairment_amount,
)

###############################################################################
#                             Tool wrappers                                   #
# Every argument **must** be documented in Google style so that smolagents     #
# can build an OpenAI-compatible JSON schema.                                  #
###############################################################################


@_make_tool
def get_year_dim_id(fiscal_year: int) -> int:
    """Return the surrogate key for the supplied fiscal year.

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g. 2009).

    Returns:
        int: Primary-key value from ``dim_year.year_id``.
    """
    return _get_year_dim_id(fiscal_year)


@_make_tool
def get_metric_dim_id(metric_name: str) -> int:
    """Return the surrogate key for a metric name.

    Args:
        metric_name (str): Exact value from ``dim_metric.metric_name``.

    Returns:
        int: Primary-key value from ``dim_metric.metric_id``.
    """
    return _get_metric_dim_id(metric_name)


@_make_tool
def get_metric_amount(year_id: int, metric_id: int) -> float:
    """Fetch the numeric amount stored for a (year_id, metric_id) pair.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.

    Returns:
        float: Value from ``fact_metric_value.amount``.
    """
    return _get_metric_amount(year_id, metric_id)


@_make_tool
def get_metric_unit(year_id: int, metric_id: int) -> str:
    """Return the unit string associated with a stored metric value.

    Args:
        year_id (int): Surrogate key of the fiscal year.
        metric_id (int): Surrogate key of the metric.

    Returns:
        str: Unit string such as ``"USD_MILLION"`` or ``"USD_THOUSAND"``.
    """
    return _get_metric_unit(year_id, metric_id)


@_make_tool
def fetch_metric_amount_by_year(metric_name: str, fiscal_year: int) -> float:
    """Convenience wrapper that combines the year & metric look-ups.

    Args:
        metric_name (str): Canonical metric identifier.
        fiscal_year (int): Four-digit fiscal year.

    Returns:
        float: Numeric amount for *metric_name* in *fiscal_year*.
    """
    return _fetch_metric_amount_by_year(metric_name, fiscal_year)


@_make_tool
def subtract(minuend: float, subtrahend: float) -> float:
    """Return *minuend − subtrahend*.

    Args:
        minuend (float): Value to subtract *subtrahend* from.
        subtrahend (float): Value to be subtracted.

    Returns:
        float: Difference between *minuend* and *subtrahend*.
    """
    return _subtract(minuend, subtrahend)


@_make_tool
def divide(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator*.

    Args:
        numerator (float): Dividend.
        denominator (float): Divisor (must be non-zero).

    Returns:
        float: Quotient of the division.
    """
    return _divide(numerator, denominator)


@_make_tool
def multiply(value: float, factor: float) -> float:
    """Multiply *value* by *factor*.

    Args:
        value (float): The base number.
        factor (float): Scaling factor.

    Returns:
        float: Product of the multiplication.
    """
    return _multiply(value, factor)


# ---------------------------------------------------------------------------
#                       Supplementary / decoy tools                          #
# ---------------------------------------------------------------------------

@_make_tool
def list_all_metric_names() -> List[str]:
    """Return all metric names stored in the system.

    Returns:
        List[str]: Alphabetically-sorted list of ``dim_metric.metric_name`` values.
    """
    return _list_all_metric_names()


@_make_tool
def get_goodwill_impairment_amount(fiscal_year: int) -> float:
    """Return goodwill-impairment amount (decoy information).

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g. 2009).

    Returns:
        float: Amount expressed in *thousands* of USD.
    """
    return _get_goodwill_impairment_amount(fiscal_year)

###############################################################################
#                            Agent factory                                    #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the finance-specific toolset.

    Args:
        model_name (str): Chat model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (str, optional): Provider API key.
        api_base (str, optional): Custom base URL for the API endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to run on the supplied prompt.
    """

    tools = [
        get_year_dim_id,
        get_metric_dim_id,
        get_metric_amount,
        get_metric_unit,
        fetch_metric_amount_by_year,
        subtract,
        divide,
        multiply,
        list_all_metric_names,
        get_goodwill_impairment_amount,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # generous exploration budget
        verbosity_level=20,  # capture chain-of-thought & tool calls
        return_full_result=True,
    )
    return agent

###############################################################################
#                        Serialisation helpers                                #
###############################################################################

def _serialise_message(msg: Any) -> Dict[str, Any]:
    """Convert a ChatMessage-like object to JSON-serialisable dict."""
    if hasattr(msg, "role") and hasattr(msg, "content"):
        return {"role": msg.role, "content": msg.content}
    return {"repr": str(msg)}


def _serialise_messages(msgs: Optional[List[Any]]) -> Optional[List[Dict[str, Any]]]:
    if msgs is None:
        return None
    return [_serialise_message(m) for m in msgs]

###############################################################################
#                                CLI                                          #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist answer plus verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="Model provider API key (if applicable).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # Extract answer & messages
    final_answer: str = getattr(run_result, "output", str(run_result)).strip()
    messages_serialised = _serialise_messages(getattr(run_result, "messages", None))

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
