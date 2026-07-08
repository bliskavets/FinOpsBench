import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smol-agents (will be present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required but not installed. Install it via\n            `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# PUBLIC TOOL FUNCTIONS (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents for clarity
    list_all_regions,
    list_region_aliases,
    get_regions_in_continent,
    is_summary_region,
    get_continent_of_region,
    get_acres_thousands,
    get_acres_for_regions,
    sum_acres,
    get_random_financial_ratio,
)

###############################################################################
# We wrap every domain function with the smol-agents @tool decorator.         #
# smol-agents validates doc-strings to auto-generate JSON schemas; therefore   #
# every parameter MUST be documented under an "Args:" section.                #
###############################################################################

@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return the alphabetically-sorted list of *all* canonical region names.

    Returns:
        A list of region names (strings) ordered A→Z.
    """
    return list_all_regions()


@_make_tool
def list_region_aliases_tool() -> List[str]:
    """Return every alternate name (alias) recognised by the database.

    Returns:
        A list of alias strings.
    """
    return list_region_aliases()


@_make_tool
def get_regions_in_continent_tool(continent: str, include_summaries: bool = True) -> List[str]:
    """Return canonical region names that belong to *continent*.

    Args:
        continent: Name of the continent (case-insensitive).
        include_summaries: When *False* rows flagged as summary totals are
            excluded.  Defaults to *True*.

    Returns:
        A list with the canonical names of the regions found.
    """
    return get_regions_in_continent(continent, include_summaries)


@_make_tool
def is_summary_region_tool(name_or_alias: str) -> bool:
    """Tell whether *name_or_alias* corresponds to a summary-level region.

    Args:
        name_or_alias: A canonical name *or* an alias for the region.

    Returns:
        True if the region is marked as a summary row, else False.
    """
    return is_summary_region(name_or_alias)


@_make_tool
def get_continent_of_region_tool(name_or_alias: str) -> Optional[str]:
    """Return the continent in which the supplied region is classified.

    Args:
        name_or_alias: A canonical name or an alias of the region.

    Returns:
        The continent string (e.g. "Africa") or *None* if not found.
    """
    return get_continent_of_region(name_or_alias)


@_make_tool
def get_acres_thousands_tool(name_or_alias: str, year: int) -> Optional[int]:
    """Return the net-undeveloped-acres figure (in thousands).

    Args:
        name_or_alias: Region identifier (canonical name or alias).
        year: Four-digit fiscal year (e.g. 2015).

    Returns:
        The acreage value in thousands, or *None* if absent.
    """
    return get_acres_thousands(name_or_alias, year)


@_make_tool
def get_acres_for_regions_tool(region_names: List[str], year: int) -> Dict[str, int]:
    """Batch helper returning a mapping of acreage values.

    Args:
        region_names: List of region identifiers (canonical names or aliases).
        year: Four-digit fiscal year to query.

    Returns:
        A dict mapping each supplied identifier to its acreage value.
    """
    return get_acres_for_regions(region_names, year)


@_make_tool
def sum_acres_tool(region_names: List[str], year: int) -> int:
    """Return the arithmetic sum of acreage for *region_names* in *year*.

    Args:
        region_names: List of region identifiers (canonical names or aliases).
        year: Four-digit fiscal year whose acreage will be summed.

    Returns:
        The sum of acreage values (in thousands) for the provided list.
    """
    return sum_acres(region_names, year)


@_make_tool
def get_random_financial_ratio_tool(region_name_or_alias: str) -> float:
    """Return an unrelated pseudo-random financial ratio (noise tool).

    Args:
        region_name_or_alias: Region identifier to seed the pseudo-random value.

    Returns:
        A deterministic pseudo-random float in the range [0, 1).
    """
    return get_random_financial_ratio(region_name_or_alias)


# List of all wrapped tools – passed to the agent constructor
_WRAPPED_TOOLS = [
    list_all_regions_tool,
    list_region_aliases_tool,
    get_regions_in_continent_tool,
    is_summary_region_tool,
    get_continent_of_region_tool,
    get_acres_thousands_tool,
    get_acres_for_regions_tool,
    sum_acres_tool,
    get_random_financial_ratio_tool,
]


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smol-agents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Identifier of the chat model to use (e.g. "gpt-3.5-turbo").
        api_key: API key for the chosen LLM provider.
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        An initialised ToolCallingAgent ready to process a system prompt.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_WRAPPED_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility – serialise *result.messages* so it is JSON-friendly
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert smol-agents ChatMessage objects into JSON-serialisable dicts."""
    serialised: List[Any] = []
    for m in messages:
        if hasattr(m, "dict") and callable(getattr(m, "dict")):
            serialised.append(m.dict())  # pydantic v1
        elif hasattr(m, "model_dump") and callable(getattr(m, "model_dump")):
            serialised.append(m.model_dump())  # pydantic v2
        else:
            serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the acreage-analysis agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the acreage-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Base URL for the chat model API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
