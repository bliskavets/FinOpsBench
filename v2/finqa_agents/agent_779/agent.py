import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – assumed to be available in the evaluation image
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_sector,
    is_index,
    get_all_quarterly_report_dates,
    get_cumulative_return,
    get_closing_price,
    get_dividend,
)

###############################################################################
# 1.  Wrap every helper into a smolagents.Tool with **fully-specified**
#     docstrings.  The smolagents JSON-schema builder is strict: each argument
#     appearing in the signature must be documented in the docstring, otherwise
#     an exception is raised (the very error we are fixing now).
###############################################################################

@_tool
def list_all_companies_tool() -> List[str]:
    """Return every company / index name stored in the synthetic database."""

    return list_all_companies()


@_tool
def get_company_sector_tool(company_name: str) -> Optional[str]:
    """Return the sector name for a given company or index.

    Args:
        company_name: Full name of the company / index (case-insensitive).

    Returns:
        The sector name (e.g. ``"Medical Equipment"``) or ``None`` if the
        entity does not exist in the database.
    """

    return get_company_sector(company_name)


@_tool
def is_index_tool(company_name: str) -> Optional[bool]:
    """Tell whether *company_name* represents a market index.

    Args:
        company_name: Full name of the entity (case-insensitive).

    Returns:
        • ``True``  – the entity **is** an index.
        • ``False`` – the entity is a regular company.
        • ``None``  – no such entity in the database.
    """

    return is_index(company_name)


@_tool
def get_all_quarterly_report_dates_tool(company_name: Optional[str] = None) -> List[str]:
    """Return the quarter-end report dates that have cumulative-return data.

    Args:
        company_name: (optional) Restrict the list to a single company / index.
            If omitted, dates for *all* entities are returned.

    Returns:
        An **unsorted** list of ISO-formatted dates (``YYYY-MM-DD``).
    """

    return get_all_quarterly_report_dates(company_name)


@_tool
def get_cumulative_return_tool(company_name: str, report_date: str) -> Optional[float]:
    """Fetch the cumulative total return for a company / index on a given date.

    Args:
        company_name: Full name of the company or index (case-insensitive).
        report_date:  ISO-formatted quarter-end date (``YYYY-MM-DD``).

    Returns:
        The cumulative total return as a float, or ``None`` if no record exists.
    """

    return get_cumulative_return(company_name, report_date)


# ---------------------------------------------------------------------------
# Two *noise* tools (exposed intentionally to enlarge the action space)
# ---------------------------------------------------------------------------

@_tool
def get_closing_price_tool(company_name: str, price_date: str) -> Optional[float]:
    """Return the *daily* closing price for a company / index.

    Args:
        company_name: Full name of the company / index (case-insensitive).
        price_date:   ISO-formatted calendar date (``YYYY-MM-DD``).

    Returns:
        Closing price as a float, or ``None`` if no price is recorded.
    """

    return get_closing_price(company_name, price_date)


@_tool
def get_dividend_tool(company_name: str, dividend_date: str) -> Optional[float]:
    """Return the cash dividend paid on *dividend_date*.

    Args:
        company_name:  Full name of the company / index (case-insensitive).
        dividend_date: ISO-formatted calendar date (``YYYY-MM-DD``).

    Returns:
        Dividend amount in USD (float) or ``None`` if no entry exists.
    """

    return get_dividend(company_name, dividend_date)


# A flat list of the Tool objects that the agent may call.
TOOLS: List[Tool] = [
    list_all_companies_tool,
    get_company_sector_tool,
    is_index_tool,
    get_all_quarterly_report_dates_tool,
    get_cumulative_return_tool,
    get_closing_price_tool,  # decoy
    get_dividend_tool,       # decoy
]

###############################################################################
# 2.  Utility: build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Underlying chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    Provider API key, if required.
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=15,         # generous yet bounded
        verbosity_level=20,   # high verbosity → easier debugging in verbose log
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point – mirrors the specification in the task description
###############################################################################


def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Underlying chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & invoke it on the prompt
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()