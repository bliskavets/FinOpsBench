import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper layer (augmented tools that talk to SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_index_base_date,
    get_year_end_index_value,
    calculate_percentage_change,
    # Distractors
    get_sector,
    list_companies_by_sector,
    get_monthly_average_close,
)

###############################################################################
# 1.  Wrap helper functions in smolagents *tools*                             #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal database id for *company_name*.

    Args:
        company_name: The exact company name (case-insensitive) whose primary-
            key id you would like to retrieve, e.g. "LKQ Corporation".

    Returns:
        The integer primary-key id corresponding to *company_name*.
    """
    return get_company_id(company_name)


@_make_tool
def get_index_base_date_tool(company_id: int) -> str:
    """Return the **base date** that normalises a company’s return series.

    Args:
        company_id: The integer id previously obtained via
            ``get_company_id_tool``.

    Returns:
        A date string in ISO format (YYYY-MM-DD) representing the base date.
    """
    return get_index_base_date(company_id)


@_make_tool
def get_year_end_index_value_tool(company_id: int, year: int) -> float:
    """Return the year-end cumulative-return index value.

    Args:
        company_id: Integer id of the company.
        year: Four-digit calendar year (e.g. 2012).  The function always looks
            up the value on the 31-Dec of this year.

    Returns:
        The numeric index value for 31-Dec-*year*.
    """
    return get_year_end_index_value(company_id, year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Calculate percentage change from *start_value* → *end_value*.

    Args:
        start_value: The value at the beginning of the period.
        end_value:   The value at the end of the period.

    Returns:
        The percentage change, expressed as a float (e.g. 101.0 for 101%).
    """
    return calculate_percentage_change(start_value, end_value)


# ----------------------------- Distractor tools ---------------------------- #


@_make_tool
def get_sector_tool(company_name: str) -> str:
    """Return the GICS-style sector for *company_name* (distractor).

    Args:
        company_name: The company whose sector you want to know.

    Returns:
        The sector name as stored in the database (e.g. "Industrials").
    """
    return get_sector(company_name)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """List companies that belong to a given *sector* (distractor).

    Args:
        sector: The sector to filter by (case-insensitive).

    Returns:
        A list of company names that are classified under *sector*.
    """
    return list_companies_by_sector(sector)


@_make_tool
def get_monthly_average_close_tool(company_name: str, year: int, month: int) -> float:
    """Average daily close price for *company_name* in the specified month (distractor).

    Args:
        company_name: The company of interest.
        year: Four-digit year, e.g. 2012.
        month: Month number 1–12.

    Returns:
        The arithmetic mean of closing prices for the month (float).
    """
    return get_monthly_average_close(company_name, year, month)


###############################################################################
# 2.  Helper to build the ToolCallingAgent                                    #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent pre-wired to all defined tools."""

    tools = [
        # Essential
        get_company_id_tool,
        get_index_base_date_tool,
        get_year_end_index_value_tool,
        calculate_percentage_change_tool,
        # Distractors
        get_sector_tool,
        list_companies_by_sector_tool,
        get_monthly_average_close_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# 3.  CLI                                                                    #
###############################################################################

def _serialise_messages(raw_msgs):
    """Convert ChatMessage objects (or similar) into serialisable dicts."""
    serialised = []
    for m in raw_msgs or []:
        if hasattr(m, "role") and hasattr(m, "content"):
            entry = {"role": m.role, "content": m.content}
            for extra in ("name", "function_call", "tool", "tool_call_id"):
                if hasattr(m, extra):
                    entry[extra] = getattr(m, extra)
            serialised.append(entry)
        else:
            serialised.append({"repr": repr(m)})
    return serialised


def main() -> None:  # noqa: D401
    """Run the LLM agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="LLM provider API key.")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the LLM API.")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool-call history.",
    )

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
