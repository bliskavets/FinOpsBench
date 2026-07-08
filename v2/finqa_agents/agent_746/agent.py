import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must supply it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n``pip install smolagents`` before running this script."  # noqa: E501
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapped as tools for the agent)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_current_group_share_count,
    list_executive_names,
    get_spouse_names_for_executive,
    get_unvested_rsus_for_person,
    # ––– distractors –––
    list_all_people_with_unvested_rsus,
    get_total_rsus_for_person,
)

###############################################################################
# Tool wrappers – every public function must expose a *fully-documented*      #
# docstring so that `smolagents` can derive a JSON schema for the call.       #
###############################################################################

@_make_tool
def get_current_group_share_count_tool() -> int:
    """Return the share count that is **currently reported** for *all* executive
    officers and directors in the ownership table.

    The figure already incorporates vested stock-option grants but **excludes** any
    unvested RSUs.

    Returns:
        The base share count for the group (integer).
    """
    return get_current_group_share_count()


@_make_tool
def list_executive_names_tool() -> List[str]:
    """Return the names of every individual who is considered an executive or
    director in the database.

    Returns:
        A list of full names (strings).
    """
    return list_executive_names()


@_make_tool
def get_spouse_names_for_executive_tool(executive_name: str) -> List[str]:
    """Return the spouse record(s) that aggregate with a given executive.

    Args:
        executive_name: The full name of the executive (e.g., "Tony Fadell").

    Returns:
        A list containing zero or more spouse names whose holdings are combined
        with the specified executive in SEC filings.
    """
    return get_spouse_names_for_executive(executive_name)


@_make_tool
def get_unvested_rsus_for_person_tool(person_name: str) -> int:
    """Return the quantity of *unvested* RSUs for a specific individual.

    Args:
        person_name: The exact name of the person as stored in the database.

    Returns:
        The number of unvested RSUs that were **excluded** from the ownership
        table (integer; can be zero).
    """
    return get_unvested_rsus_for_person(person_name)

###############################################################################
# Distraction / noise tools – included to enlarge the search-space but not   #
# needed for the optimal reasoning chain.                                    #
###############################################################################

@_make_tool
def list_all_people_with_unvested_rsus_tool() -> List[str]:
    """Return *every* name (execs and non-execs alike) that has any unvested RSUs.

    Returns:
        A list of names.  Useful for exploratory analysis but **not** required
        to answer the posed question.
    """
    return list_all_people_with_unvested_rsus()


@_make_tool
def get_total_rsus_for_person_tool(person_name: str) -> int:
    """Return the grand total of RSUs ever granted to *person_name* (vested + unvested).

    Args:
        person_name: Name of the individual.

    Returns:
        Total RSUs granted.  This figure is *not* relevant for computing the
        group ownership if RSUs vest, but is provided as a decoy.
    """
    return get_total_rsus_for_person(person_name)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and configure the smolagents ToolCallingAgent with our tools."""

    tool_objects = [
        get_current_group_share_count_tool,
        list_executive_names_tool,
        get_spouse_names_for_executive_tool,
        get_unvested_rsus_for_person_tool,
        # noise
        list_all_people_with_unvested_rsus_tool,
        get_total_rsus_for_person_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent with the provided system prompt and persist both the concise
    answer and a verbose JSON with all reasoning/tool-call steps."""

    parser = argparse.ArgumentParser(description="Run the equity-ownership QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert message objects (which may be Pydantic) to dicts/strings for JSON serialisation
    messages_serialisable: List[Any] = []
    for m in result.messages:
        try:
            messages_serialisable.append(m.model_dump())  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover – fall back to string
            messages_serialisable.append(str(m))

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
