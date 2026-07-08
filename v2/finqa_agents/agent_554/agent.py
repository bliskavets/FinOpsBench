import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra should have it
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it via  `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_company_events,
    get_event_id_by_date,
    get_dividend_component,
    convert_amount,
    compute_share_count_millions,
    list_company_tickers,
    latest_dividend_per_share,
)

###############################################################################
# Tool wrappers – every callable **must** have a full Google-style docstring  #
###############################################################################


@_make_tool
def get_company_id_tool(name: str) -> Optional[int]:
    """Return the internal *company_id* for a given company name.

    Args:
        name: The exact human-readable company name (e.g. ``"Humana"``).

    Returns:
        The integer ``company_id`` if the company exists, otherwise ``None``.
    """

    return get_company_id(name)


@_make_tool
def list_company_events_tool(company_id: int, event_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """List corporate events for a company.

    Args:
        company_id: Numeric identifier obtained via :pyfunc:`get_company_id_tool`.
        event_type: Optional filter such as ``"DIVIDEND_DECLARATION"``.

    Returns:
        A chronologically-sorted list where each element is a dict with keys
        ``id, event_type, event_date``.
    """

    return list_company_events(company_id, event_type)


@_make_tool
def get_event_id_by_date_tool(
    company_id: int,
    event_date: str,
    event_type: str = "DIVIDEND_DECLARATION",
) -> Optional[int]:
    """Retrieve the *event_id* that matches company, date and type.

    Args:
        company_id: Numeric company identifier.
        event_date: ISO-formatted date string (``YYYY-MM-DD``).
        event_type: Event type to match; defaults to ``"DIVIDEND_DECLARATION"``.

    Returns:
        The integer ``event_id`` or ``None`` if no event satisfies the criteria.
    """

    return get_event_id_by_date(company_id, event_date, event_type)


@_make_tool
def get_dividend_component_tool(event_id: int, component_type: str) -> Optional[Tuple[float, str]]:
    """Fetch a dividend component.

    Args:
        event_id: Identifier of the dividend declaration event.
        component_type: Either ``"PER_SHARE"`` or ``"TOTAL"``.

    Returns:
        A tuple ``(amount, unit)`` where *amount* is numeric and *unit* is a
        string such as ``"USD"`` or ``"USD_MILLIONS"``.  Returns ``None`` if
        the component is absent.
    """

    return get_dividend_component(event_id, component_type)


@_make_tool
def convert_amount_tool(amount: float, unit: str, target_unit: str = "USD") -> float:
    """Convert a monetary figure between supported units.

    Args:
        amount: Numeric monetary amount.
        unit: Current denomination (e.g. ``"USD_MILLIONS"``).
        target_unit: Desired denomination; defaults to plain ``"USD"``.

    Returns:
        The *amount* converted into *target_unit*.
    """

    return convert_amount(amount, unit, target_unit)


@_make_tool
def compute_share_count_millions_tool(total_usd: float, per_share_usd: float) -> float:
    """Compute the number of outstanding shares (in millions).

    Args:
        total_usd: Aggregate dividend amount expressed in USD.
        per_share_usd: Dividend amount per single share in USD.

    Returns:
        The implied count of shares outstanding, expressed **in millions**.
    """

    return compute_share_count_millions(total_usd, per_share_usd)

# ---------------------------------------------------------------------------
# Distractor / exploratory tools (not essential for the optimal chain)       
# ---------------------------------------------------------------------------


@_make_tool
def list_company_tickers_tool() -> List[Tuple[int, str, str]]:
    """Return a mapping of every company id to its ticker symbol.

    Returns:
        A list of tuples ``(company_id, company_name, ticker)``.
    """

    return list_company_tickers()


@_make_tool
def latest_dividend_per_share_tool(company_id: int) -> Optional[float]:
    """Fetch the most recent dividend *per-share* amount for a company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        The latest per-share dividend in USD, or ``None`` if the company has
        never declared a dividend.
    """

    return latest_dividend_per_share(company_id)

###############################################################################
# Helper to build the smolagents ToolCallingAgent                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a :class:`smolagents.ToolCallingAgent` wired to our tools.

    Args:
        model_name: Identifier of the chat-completion model to use.
        api_key: API key for the model provider (OpenAI / Azure etc.).
        api_base: Optional custom base URL for the model provider.

    Returns:
        An initialised :class:`ToolCallingAgent` ready for ``.run()``.
    """

    tool_objects = [
        get_company_id_tool,
        list_company_events_tool,
        get_event_id_by_date_tool,
        get_dividend_component_tool,
        convert_amount_tool,
        compute_share_count_millions_tool,
        # – distractors –
        list_company_tickers_tool,
        latest_dividend_per_share_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI / HF")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the LLM provider")
    args = parser.parse_args()

    # 1️⃣ Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣ Persist results -------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": run_result.messages,  # sequence of all chat / tool messages
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()