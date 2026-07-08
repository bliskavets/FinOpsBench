import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the execution environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required for running the agent. "
        "Make sure it is installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_securities,
    find_security_id,
    get_reporting_period_id,
    get_quarter_metric,
    get_daily_close,
    compute_percentage_change,
)

###############################################################################
#                               TOOL WRAPPERS                                #
# Every public function is wrapped with @make_tool so that the LLM can invoke #
# it.  *smolagents* requires ALL parameters *and* the return value to be type #
# hinted, otherwise a TypeHintParsingException is raised.                    #
###############################################################################

@make_tool
def list_securities_tool() -> List[Tuple[int, str, str, str]]:
    """Return the list of all securities stored in the database.

    Returns:
        list[tuple]:
            Each tuple contains ``(id, ticker, share_class, name)``.
    """
    return list_securities()


@make_tool
def find_security_id_tool(*, ticker: Optional[str] = None, share_class: Optional[str] = None) -> Optional[int]:
    """Resolve the internal ``security_id`` for a security.

    Exactly one of *ticker* **or** *share_class* must be supplied.

    Args:
        ticker: Stock-ticker symbol (e.g. ``"CLASSA"``).
        share_class: Share-class designator (e.g. ``"A"``). Ignored when *ticker* is provided.

    Returns:
        The ``security_id`` or ``None`` if no match is found.
    """
    return find_security_id(ticker=ticker, share_class=share_class)


@make_tool
def get_reporting_period_id_tool(security_id: int, year: int, quarter: str) -> Optional[int]:
    """Retrieve the identifier of a reporting period.

    Args:
        security_id: Identifier returned by :pyfunc:`find_security_id_tool`.
        year: Fiscal year (e.g. 2007).
        quarter: Quarter designator – one of ``"Q1"``‥``"Q4"``.

    Returns:
        ``period_id`` or ``None`` when not found.
    """
    return get_reporting_period_id(security_id, year=year, quarter=quarter)


@make_tool
def get_quarter_metric_tool(period_id: int, metric: str = "high") -> Optional[float]:
    """Return a quarterly share-price *metric*.

    Args:
        period_id: Identifier from :pyfunc:`get_reporting_period_id_tool`.
        metric: Either ``"high"`` or ``"low"`` (default ``"high"``).

    Returns:
        The requested price or ``None`` when unavailable.
    """
    return get_quarter_metric(period_id, metric=metric)


@make_tool
def get_daily_close_tool(security_id: int, trade_date: str) -> Optional[float]:
    """Return the daily closing price for a security on a specific date.

    Args:
        security_id: Identifier of the security.
        trade_date: Calendar date in ISO format ``YYYY-MM-DD``.

    Returns:
        Closing price or ``None`` if the date is missing.
    """
    return get_daily_close(security_id, trade_date)


@make_tool
def compute_percentage_change_tool(start_price: float, end_price: float, dec_places: int = 1) -> str:
    """Compute the percentage change between two prices.

    Args:
        start_price: Initial price (denominator).
        end_price: Final price (numerator).
        dec_places: Number of decimal places (default 1).

    Returns:
        Percentage string, e.g. ``"-17.4%"``.
    """
    return compute_percentage_change(start_price, end_price, dec_places=dec_places)


###############################################################################
#                              AGENT BUILDER                                  #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired with our toolset."""

    toolset: List[Tool] = [
        list_securities_tool,
        find_security_id_tool,
        get_reporting_period_id_tool,
        get_quarter_metric_tool,
        get_daily_close_tool,
        compute_percentage_change_tool,
    ]

    llm_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=llm_model,
        tools=toolset,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
#                                 CLI                                         #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the share-price growth-rate agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will store the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
