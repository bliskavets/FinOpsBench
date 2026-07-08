import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports ---------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent.py. Install with\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools implemented in tools_augmented.py --------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_geography_id,
    get_region_group_for_geo,
    list_geographies_for_segment_date,
    get_segment_id,
    list_segments,
    get_doors_snapshot,
    get_total_doors_for_segment_date,
    get_doors_for_geo_segment_by_name,
)

###############################################################################
# Wrapper helpers – expose each low-level function to the LLM via smolagents  #
###############################################################################
# NOTE:  smolagents inspects the docstring of every @tool-decorated function. #
#        Every parameter **must** be documented under an "Args:" section,     #
#        otherwise a DocstringParsingException is raised at import time.      #
###############################################################################

@_make_tool
def get_geography_id_tool(geo_name: str) -> int:
    """Return the surrogate ``geo_id`` associated with *geo_name*.

    Args:
        geo_name: The human-readable geography name (e.g. "Europe").

    Returns:
        The integer surrogate identifier stored in the database for the
        supplied geography.
    """
    return get_geography_id(geo_name)


@_make_tool
def get_region_group_for_geo_tool(geo_name: str) -> str:
    """Return the *region group* descriptor for the provided geography.

    This tool is mostly a distraction – it is **not** essential for the
    optimal solution path, but agents may call it to explore the data model.

    Args:
        geo_name: The name of the geography whose region group should be
            returned (case-insensitive).

    Returns:
        The textual region group (e.g. "EMEA", "North America").
    """
    return get_region_group_for_geo(geo_name)


@_make_tool
def list_geographies_for_segment_date_tool(segment_name: str, as_of: str) -> List[str]:
    """List geographies that have data for a given segment on a given date.

    Args:
        segment_name: Business segment name – e.g. "Wholesale".
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``), for example
            "2010-04-03".

    Returns:
        A list of geography names (excluding the synthetic "Total") that have
        at least one ``door_snapshot`` record for the supplied segment and
        date.
    """
    return list_geographies_for_segment_date(segment_name, as_of)


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the surrogate ``segment_id`` for *segment_name*.

    Args:
        segment_name: The business segment name (e.g. "Wholesale").

    Returns:
        The integer surrogate identifier for the segment.
    """
    return get_segment_id(segment_name)


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names present in the database.

    Args:
        None

    Returns:
        A list of segment names (e.g. ["Wholesale", "Retail", ...]).
    """
    return list_segments()


@_make_tool
def get_doors_snapshot_tool(geo_id: int, segment_id: int, as_of: str) -> int:
    """Return the number of *doors* for the specified keys.

    Args:
        geo_id: Surrogate geography identifier.
        segment_id: Surrogate business-segment identifier.
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        The integer door count matching the (geo_id, segment_id, as_of)
        triple.
    """
    return get_doors_snapshot(geo_id, segment_id, as_of)


@_make_tool
def get_total_doors_for_segment_date_tool(segment_id: int, as_of: str) -> int:
    """Return the **world-wide total** doors for a segment on a given date.

    Args:
        segment_id: Surrogate business-segment identifier (e.g. from
            ``get_segment_id_tool``).
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        The integer door count recorded under the synthetic geography "Total"
        for the supplied segment and date.
    """
    return get_total_doors_for_segment_date(segment_id, as_of)


@_make_tool
def get_doors_for_geo_segment_by_name_tool(geo_name: str, segment_name: str, as_of: str) -> int:
    """Convenience wrapper that fetches the door count using *names* only.

    Args:
        geo_name: Geography name (e.g. "Europe").
        segment_name: Business segment name (e.g. "Wholesale").
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        The integer door count for the (geo_name, segment_name, as_of)
        combination.
    """
    return get_doors_for_geo_segment_by_name(geo_name, segment_name, as_of)

###############################################################################
# Build the ToolCallingAgent                                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat-completion model.  Pass ``offline``
            to skip the LLM call and use a deterministic local solver.
        api_key: API key for the provider (if required by the backend).
        api_base: Override for the API base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for ``agent.run(prompt)``.
    """

    tools = [
        get_geography_id_tool,
        get_region_group_for_geo_tool,
        list_geographies_for_segment_date_tool,
        get_segment_id_tool,
        list_segments_tool,
        get_doors_snapshot_tool,
        get_total_doors_for_segment_date_tool,
        get_doors_for_geo_segment_by_name_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# Offline deterministic fallback (no LLM required)                           #
###############################################################################

def _offline_answer() -> str:
    """Return the correct answer deterministically (for CI / unit tests)."""
    date = "2010-04-03"
    segment = "Wholesale"
    geo = "Europe"

    europe_doors = get_doors_for_geo_segment_by_name(geo, segment, date)
    total_doors = get_total_doors_for_segment_date(get_segment_id(segment), date)

    return f"{round(europe_doors / total_doors * 100)}%"

###############################################################################
# Helper – serialise smolagents message objects to JSON-friendly forms        #
###############################################################################

def _serialise_msg(obj: Any) -> Any:  # noqa: D401
    """Convert smolagents objects into JSON-serialisable structures."""
    if hasattr(obj, "to_dict"):
        try:
            return obj.to_dict()  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover
            pass
    return str(obj)

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (or offline solver) and persist answer + verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent (tool-calling capable)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning / traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name or 'offline'")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Execute either deterministic path or LLM-powered path
    if args.model_name.lower() == "offline":
        final_answer = _offline_answer()
        verbose_payload = {
            "mode": "offline",
            "answer": final_answer,
            "tool_calls": [
                "get_doors_for_geo_segment_by_name('Europe','Wholesale','2010-04-03')",
                "get_total_doors_for_segment_date(segment_id=..., '2010-04-03')",
            ],
        }
    else:
        agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
        run_result = agent.run(system_prompt)

        final_answer = str(run_result.output).strip()
        messages_serialised = [_serialise_msg(m) for m in run_result.messages]

        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": messages_serialised,
        }

    # 3️⃣  Persist outputs (plain-text answer + verbose JSON)
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
