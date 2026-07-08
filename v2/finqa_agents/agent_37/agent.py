import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – required in the eval harness
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented tool-kit
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    get_company_id,
    list_all_line_item_codes,
    find_line_item_codes_by_keywords,
    get_financial_amount,
    calculate_percentage_change,
    format_as_whole_percent,
    get_total_assets,
    random_financial_trivia,
)

###############################################################################
# Tool wrappers – every function is exposed to the LLM via the @tool decorator
# The smolagents helper expects **every argument** mentioned in the signature
# to have a description in the docstring.  We therefore follow the Google-style
# docstring convention (Args / Returns) to satisfy the schema generator.
###############################################################################


@_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names that contain the given keyword.

    Args:
        keyword: Case-insensitive substring to look for inside company names.

    Returns:
        A list of company names that contain *keyword* (may be empty if none
        match).
    """
    return search_companies(keyword)


@_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name to its internal surrogate ID.

    Args:
        company_name: The exact, human-readable company name obtained from the
            database (e.g., "Fidelity National Information Services, Inc.").

    Returns:
        The internal integer identifier for that company, or ``None`` if the
        name is not found.
    """
    return get_company_id(company_name)


@_tool
def list_all_line_item_codes_tool() -> List[str]:
    """List every machine-readable line-item code stored in the database.

    Returns:
        A list of snake_case strings such as ``total_trade_receivables_net``.
    """
    return list_all_line_item_codes()


@_tool
def find_line_item_codes_by_keywords_tool(keywords: List[str]) -> List[str]:
    """Find line-item codes whose description or code contains **all** keywords.

    Args:
        keywords: A list of case-insensitive keywords.  Underscores in codes are
            treated as spaces for matching purposes.

    Returns:
        All codes (possibly empty) matching the criteria.
    """
    return find_line_item_codes_by_keywords(keywords)


@_tool
def get_financial_amount_tool(company_id: int, line_item_code: str, year: int) -> Optional[float]:
    """Retrieve a numeric amount (USD millions) for a specific fact.

    Args:
        company_id: The surrogate ID of the company (obtained via
            ``get_company_id_tool``).
        line_item_code: The machine-readable line-item code (e.g.,
            ``total_trade_receivables_net``).
        year: Fiscal year of interest (e.g., 2016).

    Returns:
        The amount expressed in *millions* of USD, or ``None`` if the triple
        (company, line-item, year) is missing.
    """
    return get_financial_amount(company_id, line_item_code, year)


@_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The value for the later period.
        old_value: The value for the earlier period.  Must be non-zero.

    Returns:
        The signed percentage change: positive for an increase, negative for a
        decrease.  For example, -5.0 represents a 5 % decline.
    """
    return calculate_percentage_change(new_value, old_value)


@_tool
def format_as_whole_percent_tool(value: float) -> str:
    """Format a floating-point percentage as a whole-number string.

    Args:
        value: A percentage expressed as a float (e.g., -5.3123).

    Returns:
        The value rounded to the nearest whole percent followed by a '%', e.g.,
        ``"-5%"``.
    """
    return format_as_whole_percent(value)


@_tool
def get_total_assets_tool(company_name: str, year: int) -> Optional[float]:
    """Distractor tool – fetch Total Assets (might be irrelevant).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Total assets in millions of USD, or ``None`` if not available.
    """
    return get_total_assets(company_name, year)


@_tool
def random_financial_trivia_tool() -> str:
    """Return a random, utterly useless piece of trivia (for fun!).

    Returns:
        A whimsical string that has no bearing on the actual task.
    """
    return random_financial_trivia()


# List of all exposed tools – order is irrelevant but kept stable.
TOOLS: List[Tool] = [
    search_companies_tool,
    get_company_id_tool,
    list_all_line_item_codes_tool,
    find_line_item_codes_by_keywords_tool,
    get_financial_amount_tool,
    calculate_percentage_change_tool,
    format_as_whole_percent_tool,
    get_total_assets_tool,
    random_financial_trivia_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the specified OpenAI model.

    Args:
        model_name: OpenAI chat-model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:   OpenAI API key (can be ``None`` if set via environment).
        api_base:  Optional alternate base URL for on-premise deployments.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous safety margin
        verbosity_level=1,     # 0 = silent, 1 = light logging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent for the synthetic finance task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning/tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via env var)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the concise final answer
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose JSON with messages & tool calls for debugging
    verbose_payload = {
        "output": agent_result.output,
        "messages": [str(m) for m in getattr(agent_result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
