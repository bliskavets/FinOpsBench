import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_share_types,
    get_share_type_description,
    list_snapshot_dates_for_type,
    get_last_snapshot_in_year,
    get_share_count_on_date,
    summarize_grant_activity,
    get_quarterly_average_shares,
)

###############################################################################
# Tool wrappers – every function MUST have an explicit return-type annotation
###############################################################################


@make_tool
def list_available_share_types_tool() -> List[str]:
    """Return the list of every *share type code* stored in the database.

    Returns:
        list[str]: A list such as ["NIPU", "RSU", "DSU", "ESPP"].
    """
    return list_available_share_types()


@make_tool
def get_share_type_description_tool(code: str) -> str:
    """Retrieve the human-readable description for a share *code*.

    Args:
        code (str): The share-type code, e.g. "NIPU".

    Returns:
        str: Descriptive label for the share type.
    """
    return get_share_type_description(code)


@make_tool
def list_snapshot_dates_for_type_tool(code: str, ascending: bool = True) -> List[str]:
    """List all snapshot dates stored for a specific share *code*.

    Args:
        code (str): Share-type code (e.g. "NIPU").
        ascending (bool, optional): True for chronological order, False for reverse. Defaults to True.

    Returns:
        list[str]: Sequence of ISO dates (YYYY-MM-DD).
    """
    return list_snapshot_dates_for_type(code, ascending=ascending)


@make_tool
def get_last_snapshot_in_year_tool(code: str, year: int) -> str:
    """Return the *latest* snapshot date for ``code`` inside ``year``.

    Args:
        code (str): Share-type code.
        year (int): Fiscal year such as 2011.

    Returns:
        str: ISO date (YYYY-MM-DD) of the last snapshot in that year.
    """
    return get_last_snapshot_in_year(code, year)


@make_tool
def get_share_count_on_date_tool(code: str, report_date: str) -> int:
    """Return how many shares (in thousands) were outstanding on *report_date*.

    Args:
        code (str): Share-type code.
        report_date (str): ISO date (YYYY-MM-DD).

    Returns:
        int: Share count reported for that date (in thousands).
    """
    return get_share_count_on_date(code, report_date)


# ---------------------------------------------------------------------------
# Extra (distractor) tools – not required for the optimal solution path
# ---------------------------------------------------------------------------


@make_tool
def summarize_grant_activity_tool(code: str, year: int) -> Dict[str, int]:
    """Summarise *grant / vest / forfeit* activity for a share type & year.

    Args:
        code (str): Share-type code.
        year (int): Fiscal year.

    Returns:
        dict: Keys ``granted``, ``vested`` and ``forfeited`` with integer values.
    """
    return summarize_grant_activity(code, year)


@make_tool
def get_quarterly_average_shares_tool(code: str, year: int) -> float:
    """Return the arithmetic average of quarter-end share counts.

    Args:
        code (str): Share-type code.
        year (int): Fiscal year.

    Returns:
        float: Average share count (in thousands).
    """
    return get_quarterly_average_shares(code, year)


###############################################################################
# Agent factory – builds one *ToolCallingAgent* wired with our tool wrappers
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired with our financial tools."""

    tool_objects = [
        list_available_share_types_tool,
        get_share_type_description_tool,
        list_snapshot_dates_for_type_tool,
        get_last_snapshot_in_year_tool,
        get_share_count_on_date_tool,
        summarize_grant_activity_tool,
        get_quarterly_average_shares_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – run the agent and persist the outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's raw messages & reasoning trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Ensure we always handle the answer as *text*
    answer_text = str(result.output).strip()

    # 3️⃣  Persist outputs so that the evaluation harness can read them
    Path(args.output).write_text(answer_text, encoding="utf-8")

    verbose_payload = {
        "answer": answer_text,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
