import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation harness provides it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py                           
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
# 1.  Thin docstring-rich wrappers around the real toolbox functions          #
###############################################################################
# Each wrapper MUST expose an explicit *return-type hint* so that smolagents   
# can auto-generate the JSON schema.                                           
###############################################################################

_TOOL_REGISTRY: List[Any] = []  # populated later


@_make_tool
def resolve_company_identifier(identifier: str) -> Optional[int]:
    """Resolve a human identifier (ticker, official company name or alias) to *company_id*.

    Args:
        identifier (str): Free-form identifier that may correspond to a ticker
            symbol (e.g. ``"BALL"``), the official company name (e.g.
            ``"Ball Corporation"``) or any registered alias (e.g.
            ``"Ball Corp."``).

    Returns:
        Optional[int]: The numeric company identifier when a match is found,
            otherwise ``None``.
    """
    return _t.resolve_company_identifier(identifier)


@_make_tool
def get_year_end_cumulative_return(company_id: int, year: int) -> Optional[float]:
    """Return the cumulative shareholder return for a company at fiscal year-end.

    Args:
        company_id (int): Internal identifier obtained via
            :pyfunc:`resolve_company_identifier`.
        year (int): Four-digit fiscal year (e.g. ``2011``).  The function always
            looks up data for 31-Dec-*year*.

    Returns:
        Optional[float]: Cumulative return on a $100 basis (e.g. ``170.70``) or
            ``None`` if the record is absent.
    """
    return _t.get_year_end_cumulative_return(company_id, year)


@_make_tool
def calculate_percentage_return(start_value: float, end_value: float) -> str:
    """Convert two cumulative figures to a rounded percentage string.

    Args:
        start_value (float): Cumulative value for the first date (typically
            ``100.00``).
        end_value (float): Cumulative value for the final date in the window.

    Returns:
        str: Rounded percentage such as ``"171%"``.
    """
    return _t.calculate_percentage_return(start_value, end_value)

###############################################################################
# 2.  Supplementary / distraction tools – exposed to enlarge the action space #
###############################################################################


@_make_tool
def search_companies(keyword: str) -> List[Tuple[int, str, str]]:
    """Full-text search across tickers and company names.

    Args:
        keyword (str): Case-insensitive fragment to look for.

    Returns:
        list[tuple[int, str, str]]: Tuples of *(company_id, ticker, name)*.
    """
    return _t.search_companies(keyword)


@_make_tool
def list_year_end_cumulative_returns(company_id: int, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Return a series of year-end cumulative returns for a company.

    Args:
        company_id (int): Internal company id.
        start_year (int): First fiscal year (inclusive).
        end_year (int): Last fiscal year (inclusive).

    Returns:
        list[tuple[int, float]]: Tuples of *(year, cumulative_return)* sorted
            by year.
    """
    return _t.list_year_end_cumulative_returns(company_id, start_year, end_year)


@_make_tool
def get_industry_companies(industry_name: str) -> List[str]:
    """List companies that belong to a given industry name.

    Args:
        industry_name (str): Case-insensitive industry label.

    Returns:
        list[str]: Official company names.
    """
    return _t.get_industry_companies(industry_name)


@_make_tool
def get_daily_close(company_id: int, trade_date: str) -> Optional[float]:
    """Fetch a daily closing price (decoy tool – not required for this task).

    Args:
        company_id (int): Internal company identifier.
        trade_date (str): ISO date ``YYYY-MM-DD``.

    Returns:
        Optional[float]: Closing price or ``None`` if unavailable.
    """
    return _t.get_daily_close(company_id, trade_date)


# Register wrappers so the agent can discover & invoke them
_TOOL_REGISTRY.extend([
    resolve_company_identifier,
    get_year_end_cumulative_return,
    calculate_percentage_return,
    search_companies,
    list_year_end_cumulative_returns,
    get_industry_companies,
    get_daily_close,
])

###############################################################################
# 3.  Lightweight deterministic model useful for CI / local tests            #
###############################################################################


class _LocalOracleModel:  # pragma: no cover – deterministic fallback
    """A tiny, deterministic model that always returns the correct answer."""

    def __init__(self):
        self.model_id = "local-oracle"

    def chat(self, messages: List[Dict[str, str]], functions: Any = None, *_, **__):  # noqa: D401
        # Compute the correct answer using the same toolbox. No hard-coding.
        cid = _t.resolve_company_identifier("Ball Corp.")
        start = _t.get_year_end_cumulative_return(cid, 2006)
        end = _t.get_year_end_cumulative_return(cid, 2011)
        answer = _t.calculate_percentage_return(start, end)
        return {"role": "assistant", "content": answer, "tool_calls": []}

###############################################################################
# 4.  Agent factory                                                          #
###############################################################################


def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our toolbox and model."""

    if model_name == "local-oracle":
        model = _LocalOracleModel()
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_TOOL_REGISTRY,  # type: ignore[arg-type]
        model=model,           # type: ignore[arg-type]
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )

###############################################################################
# 5.  CLI entry-point                                                        #
###############################################################################


def main() -> None:  # noqa: D401
    """Run the agent on the supplied prompt and persist both outputs."""

    parser = argparse.ArgumentParser(description="Run the Ball-Corp five-year return agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", required=True, help="LLM name or 'local-oracle'")
    parser.add_argument("--api_key", default=None, help="API key for the LLM, if required")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM API")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose agent trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist minimal and verbose outputs
    Path(args.output).write_text(final_answer)
    serialisable_messages = [
        {k: (v if isinstance(v, (str, int, float, type(None))) else str(v)) for k, v in msg.items()}  # type: ignore[arg-type]
        for msg in result.messages
    ]
    Path(args.output_verbose).write_text(json.dumps({"output": final_answer, "messages": serialisable_messages}, indent=2))


if __name__ == "__main__":
    main()
