import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents* (available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_symbol,
    get_period_id,
    fetch_high_price,
    fetch_dividend,
    greater_than,
    boolean_and,
    list_all_company_symbols,  # distractor – not needed for the optimal path
)

###############################################################################
# smolagents needs a JSON schema for every exposed tool.  The helper decorator
# parses the docstring, therefore **each argument must be documented**.         #
###############################################################################

@_make_tool
def find_company_id_by_symbol_tool(symbol: str) -> Optional[int]:
    """Return the internal *company_id* for a given stock-ticker symbol.

    Args:
        symbol: The stock-ticker symbol, e.g. "VNO".

    Returns:
        The numeric *company_id* if the symbol exists, otherwise ``None``.
    """

    return find_company_id_by_symbol(symbol)


@_make_tool
def get_period_id_tool(company_id: int, fiscal_year: int, quarter: str) -> Optional[int]:
    """Resolve the *period_id* for the specified company-year-quarter triple.

    Args:
        company_id: The numeric identifier returned by ``find_company_id_by_symbol``.
        fiscal_year: The fiscal year of interest, e.g. 2011.
        quarter: Quarter label – one of "1st", "2nd", "3rd", "4th".

    Returns:
        The *period_id* or ``None`` if the combination does not exist.
    """

    return get_period_id(company_id, fiscal_year, quarter)


@_make_tool
def fetch_high_price_tool(period_id: int) -> Optional[float]:
    """Fetch the *high* share-price for the specified fiscal period.

    Args:
        period_id: Identifier obtained from ``get_period_id``.

    Returns:
        The high share-price as a float, or ``None`` if unavailable.
    """

    return fetch_high_price(period_id)


@_make_tool
def fetch_dividend_tool(period_id: int) -> Optional[float]:
    """Fetch the dividend-per-share for the specified fiscal period.

    Args:
        period_id: Identifier obtained from ``get_period_id``.

    Returns:
        Dividend per share as a float, or ``None`` if unavailable.
    """

    return fetch_dividend(period_id)


@_make_tool
def greater_than_tool(value_a: float, value_b: float) -> bool:
    """Return ``True`` if *value_a* is strictly greater than *value_b*.

    Args:
        value_a: First numeric value for comparison.
        value_b: Second numeric value for comparison.

    Returns:
        ``True`` if ``value_a > value_b`` else ``False``.
    """

    return greater_than(value_a, value_b)


@_make_tool
def boolean_and_tool(cond_a: bool, cond_b: bool) -> bool:
    """Logical AND helper.

    Args:
        cond_a: First boolean value.
        cond_b: Second boolean value.

    Returns:
        ``True`` only if *both* inputs are ``True``.
    """

    return boolean_and(cond_a, cond_b)


# ---------------------------------------------------------------------------
# Distractor – not needed to solve the task but exposed intentionally.
# ---------------------------------------------------------------------------

@_make_tool
def list_all_company_symbols_tool() -> List[str]:
    """Return a list of **all** ticker symbols present in the database.

    Returns:
        A list of ticker symbols (strings).  Mostly a red-herring.
    """

    return list_all_company_symbols()


# ---------------------------------------------------------------------------
# Builder that wires tools + language model into a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ready-to-use *ToolCallingAgent*.

    Args:
        model_name: Identifier of the chat model (defaults to OpenAI's 3.5-turbo-0613).
        api_key: Optional API key string.
        api_base: Optional alternate base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects: List[Tool] = [
        find_company_id_by_symbol_tool,
        get_period_id_tool,
        fetch_high_price_tool,
        fetch_dividend_tool,
        greater_than_tool,
        boolean_and_tool,
        list_all_company_symbols_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility to serialise chat messages from smolagents so they can be dumped to
# JSON for debugging purposes.
# ---------------------------------------------------------------------------

def _serialise_messages(raw_messages: Any) -> List[str]:
    """Convert smolagents' ChatMessage objects to plain strings.

    Args:
        raw_messages: Whatever the agent returns in its ``messages`` attr.

    Returns:
        A list of message strings suitable for JSON serialisation.
    """

    try:
        return [str(m) for m in raw_messages]
    except Exception:  # pragma: no cover – best-effort fallback
        return []


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine for scripts
    """Run the tool-enabled LLM agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the LLM agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file with the agent's reasoning trace & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    agent_result: Any = agent.run(system_prompt)

    # 3️⃣  Extract the plain answer & a serialisable trace
    if isinstance(agent_result, str):  # older smolagents versions
        final_answer: str = agent_result.strip()
        verbose_payload: Dict[str, Any] = {"output": final_answer}
    else:  # newer versions return a rich object
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": _serialise_messages(getattr(agent_result, "messages", [])),
        }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":  # pragma: no cover
    main()