import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – the evaluation environment is expected to provide
# the `smolagents` package at runtime.  We fail fast with a clear message if
# it is missing so that the CI pipeline surfaces the root cause immediately.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluator will have the pkg
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – we expose *high-level* wrappers around the helper
# functions implemented inside `tools_augmented.py`.  Each wrapper MUST have
# a fully-fledged Google-style docstring including *Args* / *Returns* so that
# `smolagents` can automatically derive a JSON schema for the tool interface.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_facilities_by_classification as _list_facilities_by_classification,
    get_total_square_footage as _get_total_square_footage,
    list_leased_office_properties as _list_leased_office_properties,
)


@make_tool
def list_facilities_by_classification(classification: str) -> List[str]:
    """Return facility locations whose *classification* matches the argument.

    Args:
        classification: Facility class such as "distribution", "mixing", or
            "office" (case-insensitive).

    Returns:
        A list of location strings (e.g. "waco texas") that belong to the
        requested classification.  Only the plain names are returned – no
        square-footage figures or other metadata.
    """
    return _list_facilities_by_classification(classification)


@make_tool
def get_total_square_footage(location: str, ownership_filter: Optional[str] = None) -> int:
    """Return the summed square footage for the specified facility location.

    Args:
        location: Exact name of the facility (must match the database entry).
        ownership_filter: Optional ownership status to filter by – either
            "owned" or "leased" (case-insensitive).  When omitted, **all**
            property units attached to the facility are summed.

    Returns:
        The total square footage (integer) that matches the supplied criteria.
        If the location is unknown the function yields 0, never *None*.
    """
    return _get_total_square_footage(location, ownership_filter)


@make_tool
def list_leased_office_properties() -> List[Tuple[str, int]]:
    """List leased office properties together with their square footage.

    Returns:
        A list of tuples *(location, square_footage)* for every facility whose
        classification is "office" **and** whose space is leased.  These data
        are not required to solve the target task; the tool exists merely as
        a potential distraction.
    """
    return _list_leased_office_properties()


# ---------------------------------------------------------------------------
# Helper – construct a `ToolCallingAgent` wired to the tools defined above.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent instance.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the OpenAI-compatible endpoint (can be *None*
                     if the environment variable is set instead).
        api_base:   Optional custom base URL for OpenAI-compatible endpoints.

    Returns:
        A configured `ToolCallingAgent` ready to consume a system prompt and
        autonomously decide which tools to invoke.
    """

    tools: List[Tool] = [
        list_facilities_by_classification,  # essential
        get_total_square_footage,           # essential
        list_leased_office_properties,      # deliberate decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # generous upper bound for chain-of-thought
        verbosity_level=20,  # include tool call traces in verbose output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the distribution-footprint QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning chain & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible endpoint")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Instantiate and run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()