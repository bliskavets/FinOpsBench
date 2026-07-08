import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helpers from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_event_ids,
    get_issuance_shares,
    aggregate_shares,
    get_dividend_event_ids,  #  distractor
    get_repurchase_amounts,  #  distractor
)

###############################################################################
# 1️⃣  Wrap helpers with @tool so that *smolagents* can build JSON schemas.   #
###############################################################################

@make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Resolve *company_name* to its numeric primary-key id (case-insensitive).

    Args:
        company_name: Exact legal name of the company (e.g. "Kraft Heinz").

    Returns:
        The database id of the company if it exists, otherwise ``None``.
    """
    return get_company_id_by_name(company_name)


@make_tool
def list_event_ids_tool(company_id: int, category: str, start_date: str, end_date: str) -> List[int]:
    """Return ids of events that match the supplied constraints.

    Args:
        company_id: Numeric id obtained from ``get_company_id_by_name_tool``.
        category:   Event category label (e.g., "issuance", "dividend").
        start_date: Inclusive lower date boundary in ISO format ``YYYY-MM-DD``.
        end_date:   Inclusive upper date boundary in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of integer event ids satisfying the filter.
    """
    return list_event_ids(company_id=company_id, category=category, start_date=start_date, end_date=end_date)


@make_tool
def get_issuance_shares_tool(event_ids: List[int]) -> List[int]:
    """Translate issuance-event ids to their individual share counts.

    Args:
        event_ids: List of event ids that correspond to *issuance* events.

    Returns:
        A list of integers, each indicating the number of shares issued in
        the respective event.  If *event_ids* is empty, an empty list is
        returned.
    """
    return get_issuance_shares(event_ids)


@make_tool
def aggregate_shares_tool(numbers: List[int]) -> int:
    """Sum a list of integers and return the total.

    Args:
        numbers: Sequence of integer values (e.g., individual share counts).

    Returns:
        The arithmetic sum of the provided numbers.  If the list is empty,
        ``0`` is returned.
    """
    return aggregate_shares(numbers)

# ------------------------------  Distractors  ------------------------------ #

@make_tool
def get_dividend_event_ids_tool(company_name: str, year: int) -> List[int]:
    """Return event ids for *dividend* events (irrelevant to this query).

    Args:
        company_name: Exact company name.
        year: Calendar year of interest.

    Returns:
        A list of event ids that correspond to dividend declarations for the
        supplied company within the given year.
    """
    return get_dividend_event_ids(company_name, year)


@make_tool
def get_repurchase_amounts_tool(company_name: str, year: int) -> List[int]:
    """Return share amounts tied to *repurchase* events (noise).

    Args:
        company_name: Exact company name.
        year: Calendar year of interest.

    Returns:
        A list of integers representing the share amounts related to
        repurchase events, if any exist.  Often returns an empty list.
    """
    return get_repurchase_amounts(company_name, year)

###############################################################################
# 2️⃣  Helper to build a ToolCallingAgent wired to our wrapped tools.         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    All wrapped tools – including a couple of distractors – are registered so
    that the language model can decide which ones to call.
    """

    toolset = [
        get_company_id_by_name_tool,
        list_event_ids_tool,
        get_issuance_shares_tool,
        aggregate_shares_tool,
        get_dividend_event_ids_tool,   # distractor
        get_repurchase_amounts_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Command-line interface                                                #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # Persist the concise answer
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    # ---------------------------------------------------------------------
    # Persist a *verbose* record for debugging
    # ---------------------------------------------------------------------
    verbose_payload = {
        "output": getattr(result, "output", str(result)),
    }
    if hasattr(result, "messages"):
        verbose_payload["messages"] = result.messages  # type: ignore[attr-defined]

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
