import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party: smolagents – minimalist framework for tool-calling LLMs
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation (augmented tool layer)
# ---------------------------------------------------------------------------
import tools_augmented as t  # short alias

###############################################################################
# Wrapper functions registered as LLM-callable tools                       #####
###############################################################################
# IMPORTANT:  The smolagents @tool decorator extracts the function signature
#             from the docstring.  Therefore **every parameter must be**
#             documented in an "Args:" section, otherwise JSON-schema
#             generation fails.  The wrappers below satisfy that contract.
###############################################################################


@_tool
def list_all_category_names() -> List[str]:
    """Return every category name stored in the finance database.

    Returns:
        List[str]: Alphabetically sorted category names.
    """

    return t.list_all_category_names()


@_tool
def filter_categories_by_keyword(keyword: str) -> List[str]:
    """Return category names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to search for inside category names.

    Returns:
        List[str]: Matching category names (alphabetical order).
    """

    return t.filter_categories_by_keyword(keyword)


@_tool
def get_category_id(category_name: str) -> int:
    """Translate a human-readable category into its internal identifier.

    Args:
        category_name (str): Exact category name as stored in the DB.

    Returns:
        int: Numeric `category_id` primary key.
    """

    return t.get_category_id(category_name)


@_tool
def get_year_id(calendar_year: int) -> int:
    """Convert a calendar year (e.g. 2013) to its internal identifier.

    Args:
        calendar_year (int): 4-digit year.

    Returns:
        int: Numeric `year_id` primary key.
    """

    return t.get_year_id(calendar_year)


@_tool
def list_years_for_category(category_name: str) -> List[int]:
    """List all years for which *category_name* has data.

    Args:
        category_name (str): Exact category name.

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return t.list_years_for_category(category_name)


@_tool
def get_amount_by_ids(category_id: int, year_id: int) -> float:
    """Return the amount (in millions) for the specified IDs.

    Args:
        category_id (int): Primary key from `categories` table.
        year_id (int): Primary key from `years` table.

    Returns:
        float: Amount expressed in millions of USD.
    """

    return t.get_amount_by_ids(category_id, year_id)


@_tool
def compute_absolute_change_by_ids(category_id: int, year_id_a: int, year_id_b: int) -> float:
    """Return the absolute change, in millions, between two years for one category.

    Args:
        category_id (int): Category primary key.
        year_id_a (int): First year identifier.
        year_id_b (int): Second year identifier.

    Returns:
        float: |amount(year_id_b) – amount(year_id_a)| (millions).
    """

    return t.compute_absolute_change_by_ids(category_id, year_id_a, year_id_b)


###############################################################################
# Helper to build the ToolCallingAgent                                      #####
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Alternate base URL for the provider.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    # List of tools exposed to the agent
    toolset = [
        list_all_category_names,
        filter_categories_by_keyword,
        get_category_id,
        get_year_id,
        list_years_for_category,
        get_amount_by_ids,
        compute_absolute_change_by_ids,
    ]

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=15,
        verbosity_level=1,  # keep console noise minimal; full trace saved separately
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                           #####
###############################################################################


def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    parser.add_argument("--db_path", default="synthetic_finance.db", help="SQLite DB file path")
    args = parser.parse_args()

    # Ensure our tool layer points to the correct database (allows harness override)
    if args.db_path:
        t.set_db_path(args.db_path)

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build & invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # Persist plain answer
    Path(args.output).write_text(run_result.output.strip())

    # Persist verbose trace (messages may include rich objects → use model_dump where available)
    serialized_messages = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
    ]
    verbose_payload = {"answer": run_result.output, "messages": serialized_messages}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()