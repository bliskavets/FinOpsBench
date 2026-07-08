import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (expected to be present in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_ticker,
    find_quarter_ids_for_company,
    get_price_value,
    get_average_open_close,
    get_quarter_label,
)

###############################################################################
# 🔌  Wrap raw Python helpers as *smolagents* tools
###############################################################################

@_tool
def get_company_id_by_ticker_tool(ticker: str) -> Optional[int]:
    """Return the internal *company_id* for a stock-ticker.

    Args:
        ticker: Stock symbol such as "CE".

    Returns:
        The integer ``companies.id`` corresponding to *ticker*, or ``None``
        if the symbol does not exist in the database.
    """
    return get_company_id_by_ticker(ticker)


@_tool
def find_quarter_ids_for_company_tool(
    company_id: int,
    month_keyword: Optional[str] = None,
    year: Optional[int] = None,
) -> List[int]:
    """List *quarter* record IDs for the given company.

    Args:
        company_id: Internal identifier retrieved from
            ``get_company_id_by_ticker_tool``.
        month_keyword: Case-insensitive substring that must appear in the
            textual quarter label (e.g. "September").  If omitted, no
            month filter is applied.
        year: Four-digit calendar year that must appear in the label.  If
            ``None``, the year filter is skipped.

    Returns:
        A list of ``quarters.id`` integers satisfying the filters.  The list
        may be empty if no quarters match.
    """
    return find_quarter_ids_for_company(company_id, month_keyword=month_keyword, year=year)


@_tool
def get_price_value_tool(quarter_id: int, price_type: str) -> Optional[float]:
    """Fetch a numeric share-price for a quarter.

    Args:
        quarter_id: Identifier produced by
            ``find_quarter_ids_for_company_tool``.
        price_type: One of ``"high"``, ``"low"``, ``"open"`` or ``"close"``.

    Returns:
        The requested price as a float, or ``None`` if the combination of
        ``quarter_id`` and ``price_type`` is absent in the DB.
    """
    return get_price_value(quarter_id, price_type)


# ------------------------ optional / distractor tools -----------------------

@_tool
def get_average_open_close_tool(quarter_id: int) -> Optional[float]:
    """Compute the arithmetic mean of *open* and *close* prices.

    Args:
        quarter_id: Identifier for the quarter.

    Returns:
        The average value rounded to four decimals, or ``None`` if either the
        *open* or *close* price is missing.
    """
    return get_average_open_close(quarter_id)


@_tool
def get_quarter_label_tool(quarter_id: int) -> Optional[str]:
    """Retrieve the human-readable label for a quarter.

    Args:
        quarter_id: Identifier for the quarter.

    Returns:
        The label string stored in ``quarters.label`` or ``None`` if the ID is
        invalid.
    """
    return get_quarter_label(quarter_id)


###############################################################################
# 🛠️  Helper to construct the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the *smolagents* ``ToolCallingAgent``.

    Args:
        model_name: Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (may be ``None`` if the
            environment variable or other auth mechanism is used).
        api_base: Optional alternate API base-URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` wired to the finance tools.
    """

    tools = [
        get_company_id_by_ticker_tool,
        find_quarter_ids_for_company_tool,
        get_price_value_tool,
        get_average_open_close_tool,  # distractor
        get_quarter_label_tool,       # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # more than enough for this task
        verbosity_level=10,    # include reasoning traces
        return_full_result=True,
    )


###############################################################################
# 📌  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider.")
    parser.add_argument("--api_base", default=None, help="Alternate API base-URL, if any.")
    parser.add_argument("--output", required=True, help="File where the final numeric answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call trace.",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialize messages – fall back to str() if Pydantic model_dump unavailable
    def _serialise_msg(msg: Any) -> Any:
        return msg.model_dump() if hasattr(msg, "model_dump") else str(msg)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [_serialise_msg(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
