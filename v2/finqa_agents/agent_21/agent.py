import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation harness is expected to provide
# `smolagents`.  Import errors are surfaced clearly for local debugging.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover  – helps local linting
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in `tools_augmented.py`
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_repurchase_program_replacements,
    get_program_details,
    get_board_meeting_date,
    get_board_meeting_year,
    get_program_id_by_meeting_year,
    get_authorization_cap_by_program_id,
)

###############################################################################
# Tool wrappers – the `@tool` decorator turns plain Python callables into
# JSON-schema compliant functions that *smolagents* can invoke.
###############################################################################


@_make_tool
def list_repurchase_program_replacements_tool() -> List[Dict[str, str]]:
    """Return every replacement link between share-repurchase programmes.

    Returns:
        List of dictionaries with the keys ``old_program_id``,
        ``new_program_id`` and ``link_date``.
    """

    return list_repurchase_program_replacements()


@_make_tool
def get_program_details_tool(program_id: int) -> Optional[Dict[str, str]]:
    """Return details of a single repurchase programme.

    Args:
        program_id: Primary-key that identifies the programme in the database.

    Returns:
        A dictionary describing the programme (board_meeting_id, 
        authorization_cap, currency, status, …) or ``None`` if not found.
    """

    return get_program_details(program_id)


@_make_tool
def get_board_meeting_date_tool(meeting_id: int) -> Optional[str]:
    """Return the calendar date of a board meeting.

    Args:
        meeting_id: Primary-key that identifies the board meeting.

    Returns:
        ISO-formatted date string (YYYY-MM-DD) or ``None`` if the meeting does
        not exist.
    """

    return get_board_meeting_date(meeting_id)


@_make_tool
def get_board_meeting_year_tool(meeting_id: int) -> Optional[int]:
    """Return the year component of a board meeting date.

    Args:
        meeting_id: Primary-key of the board meeting whose year is requested.

    Returns:
        Integer year (e.g. 2016) or ``None`` if the meeting id is invalid.
    """

    return get_board_meeting_year(meeting_id)


@_make_tool
def get_program_id_by_meeting_year_tool(year: int) -> List[int]:
    """Return programme IDs whose *board meeting* occurred in the given year.

    Args:
        year: Four-digit calendar year (e.g. 2014).

    Returns:
        List of programme primary-keys that match the criterion (may be empty).
    """

    return get_program_id_by_meeting_year(year)


@_make_tool
def get_authorization_cap_by_program_id_tool(program_id: int) -> Optional[float]:
    """Return the authorised repurchase cap for a programme.

    Args:
        program_id: Primary-key that identifies the programme.

    Returns:
        Authorised cap expressed in *billions* of USD, or ``None``.
    """

    return get_authorization_cap_by_program_id(program_id)


###############################################################################
# Helper to build a ToolCallingAgent wired to the above wrappers              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a `ToolCallingAgent` bound to our toolset."""

    tool_objects = [
        list_repurchase_program_replacements_tool,
        get_program_details_tool,
        get_board_meeting_date_tool,
        get_board_meeting_year_tool,
        get_program_id_by_meeting_year_tool,
        get_authorization_cap_by_program_id_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,               # a handful of steps suffices yet is non-trivial
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI runner
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning / tool-calls will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use via OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY if unset)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build the agent & run it
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()