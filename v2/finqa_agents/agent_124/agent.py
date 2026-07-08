import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency:  smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    get_company_id,
    list_statement_years,
    get_statement_id,
    list_line_items,
    get_line_item_amount,
    get_amount_for_company_year,
)

###############################################################################
# 1.  Wrap every low-level Python function so that the LLM can invoke it.      #
###############################################################################

@make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Search company names that contain a given *keyword*.

    Args:
        keyword: Case-insensitive substring to look for inside company names.

    Returns:
        A list of matching company names sorted alphabetically.
    """
    return search_companies(keyword)


@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: The full legal name of the company as stored in the DB.

    Returns:
        The integer primary-key (company_id) for that company.
    """
    return get_company_id(company_name)


@make_tool
def list_statement_years_tool(company_id: int, statement_type: str = "income_statement") -> List[int]:
    """List fiscal years for which a particular statement exists.

    Args:
        company_id: Numeric identifier obtained via *get_company_id_tool*.
        statement_type: Type of statement, e.g. ``"income_statement"`` (default).

    Returns:
        A sorted list of fiscal years (integers).
    """
    return list_statement_years(company_id, statement_type)


@make_tool
def get_statement_id_tool(company_id: int, year: int, statement_type: str = "income_statement") -> int:
    """Obtain the DB identifier of a specific financial statement.

    Args:
        company_id: Numeric company identifier.
        year: Fiscal year for which the statement is requested.
        statement_type: Type of statement (defaults to ``"income_statement"``).

    Returns:
        The integer primary-key (statement_id).
    """
    return get_statement_id(company_id, year, statement_type)


@make_tool
def list_line_items_tool(statement_id: int) -> List[str]:
    """List all line-item names contained in a statement.

    Args:
        statement_id: Identifier of the financial statement.

    Returns:
        A list of line-item names (strings) sorted alphabetically.
    """
    return list_line_items(statement_id)


@make_tool
def get_line_item_amount_tool(statement_id: int, line_item: str) -> float:
    """Retrieve the monetary amount for a chosen line-item.

    Args:
        statement_id: Identifier of the financial statement.
        line_item: Name of the desired line-item (e.g., ``"net_revenue"``).

    Returns:
        The amount in *millions* of USD for that line-item.
    """
    return get_line_item_amount(statement_id, line_item)


@make_tool
def get_amount_for_company_year_tool(
    company_name: str,
    year: int,
    line_item: str,
    statement_type: str = "income_statement",
) -> float:
    """Convenience helper that returns one financial metric.

    Args:
        company_name: Full company name.
        year: Fiscal year of interest.
        line_item: Financial metric to fetch (e.g., ``"net_revenue"``).
        statement_type: Statement type; defaults to ``"income_statement"``.

    Returns:
        The requested amount (in millions of USD).
    """
    return get_amount_for_company_year(company_name, year, line_item, statement_type)

###############################################################################
# 2. Build the ToolCallingAgent                                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools.

    Args:
        model_name: HuggingFace/OpenAI chat-model identifier.
        api_key: Optional API key (needed for OpenAI provider).
        api_base: Optional custom API base URL.

    Returns:
        A configured *ToolCallingAgent* instance ready for use.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        search_companies_tool,
        get_company_id_tool,
        list_statement_years_tool,
        get_statement_id_tool,
        list_line_items_tool,
        get_line_item_amount_tool,
        get_amount_for_company_year_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3. Utility to convert the RunResult into a JSON-serialisable dict            #
###############################################################################

def _result_to_dict(result: Any) -> dict:
    """Best-effort conversion of a *smolagents* RunResult to a dict."""

    if hasattr(result, "to_dict"):
        return result.to_dict()  # type: ignore[arg-type]

    return {
        "output": getattr(result, "output", None),
        "messages": [str(m) for m in getattr(result, "messages", [])],
        "tool_calls": [str(tc) for tc in getattr(result, "tool_calls", [])],
    }

###############################################################################
# 4. CLI entry-point                                                           #
###############################################################################

def main() -> None:
    """Run the agent on the given system-prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File path for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing full agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    with open(args.output_verbose, "w", encoding="utf-8") as f_json:
        json.dump(_result_to_dict(result), f_json, indent=2)


if __name__ == "__main__":
    main()