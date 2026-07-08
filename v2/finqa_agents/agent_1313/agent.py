import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # OpenAI-compatible chat LLMs
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    find_company_ids_by_keyword,
    get_company_name,
    list_all_date_codes,
    get_date_id,
    get_cumulative_return,
    compute_absolute_difference,
    get_index_components,
    get_random_financial_headline,
)

###############################################################################
# Wrap every helper into a smolagents Tool object.  Each docstring must list
# *all* parameters so that smolagents can derive a JSON schema.
###############################################################################


@_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of every company or index stored in the database."""

    return list_all_entities()


@_tool
def find_company_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Return IDs of entities whose *name* contains the given substring.

    Args:
        keyword: Substring to search for (case-insensitive).

    Returns:
        A list of internal entity IDs whose name contains the keyword.
    """

    return find_company_ids_by_keyword(keyword)


@_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve the canonical stored name for an entity ID.

    Args:
        company_id: Internal numeric ID of the entity.

    Returns:
        The canonical (lower-cased) name that is stored in the database.
    """

    return get_company_name(company_id)


@_tool
def list_all_date_codes_tool() -> List[str]:
    """Return every available date code (e.g. "12/07") sorted chronologically."""

    return list_all_date_codes()


@_tool
def get_date_id_tool(date_code: str) -> int:
    """Return the internal ID that corresponds to a date code.

    Args:
        date_code: Date code such as "12/07".

    Returns:
        Integer ID from the date_dimension table.
    """

    return get_date_id(date_code)


@_tool
def get_cumulative_return_tool(company_id: int, date_id: int) -> float:
    """Fetch the cumulative total return for an entity at a given date.

    Args:
        company_id: Internal ID of the company or index.
        date_id:    Internal ID of the date (see get_date_id_tool).

    Returns:
        Cumulative total return rounded to two decimals.
    """

    return get_cumulative_return(company_id, date_id)


@_tool
def compute_absolute_difference_tool(a: float, b: float, decimals: int = 2) -> float:
    """Return |a − b| rounded to *decimals* decimal places.

    Args:
        a:        First numeric value.
        b:        Second numeric value.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        Absolute difference rounded to the specified precision.
    """

    return compute_absolute_difference(a, b, decimals)


# ------------------------------- Distractor tools -------------------------------


@_tool
def get_index_components_tool(index_name_keyword: str) -> List[str]:
    """Return components of an index (provided mostly as a distractor).

    Args:
        index_name_keyword: Substring of the index name to search for.

    Returns:
        List of company names that are mapped as components of the matched index.
    """

    return get_index_components(index_name_keyword)


@_tool
def get_random_financial_headline_tool(keyword: str) -> str:
    """Return a random news headline containing the keyword (distractor).

    Args:
        keyword: Substring that must appear in the headline.

    Returns:
        A random headline string, or a default message if none found.
    """

    return get_random_financial_headline(keyword)


###############################################################################
# Helper – assemble a ToolCallingAgent wired to our declared Tool objects
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent instance."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_objects = [
        list_all_entities_tool,
        find_company_ids_by_keyword_tool,
        get_company_name_tool,
        list_all_date_codes_tool,
        get_date_id_tool,
        get_cumulative_return_tool,
        compute_absolute_difference_tool,
        get_index_components_tool,
        get_random_financial_headline_tool,
    ]

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous cap
        verbosity_level=20,  # collect intermediate reasoning for debugging
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model provider")
    args = parser.parse_args()

    # 1⃣ Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2⃣ Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3⃣ Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
