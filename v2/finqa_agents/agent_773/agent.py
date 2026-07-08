import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will have it
    raise ImportError(
        "The 'smolagents' library is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific raw functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    search_entities,
    get_aliases,
    list_return_series,
    get_series_years,
    get_return_value,
    get_sector,
    compare_latest_returns,
)

###############################################################################
# Thin wrappers that turn the raw Python callables into *smolagents* Tools
###############################################################################
# NOTE:  The smolagents helper `@tool` introspects the function *signature* **and**
#        its docstring in order to build the JSON schema describing the tool.
#        Missing argument descriptions in the docstring trigger the runtime
#        error we observed (DocstringParsingException).  Therefore every wrapper
#        below provides a fully-fledged Google-style docstring listing *all*
#        parameters and the return value.
###############################################################################

@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every canonical entity name contained in the finance database.

    Returns:
        List[str]: A list with the canonical names of all entities.
    """
    return list_all_entities()


@_make_tool
def search_entities_tool(keyword: str) -> List[str]:
    """Fuzzy-search entities whose canonical name or any alias matches *keyword*.

    Args:
        keyword (str): Sub-string to look for (case-insensitive).

    Returns:
        List[str]: Canonical entity names that match the keyword.
    """
    return search_entities(keyword)


@_make_tool
def get_aliases_tool(entity_name: str) -> List[str]:
    """Return all stored aliases for a given entity.

    Args:
        entity_name (str): Canonical name of the entity.

    Returns:
        List[str]: A list of alias strings.  Empty list if none exist.
    """
    return get_aliases(entity_name)


@_make_tool
def list_return_series_tool(entity_name: str) -> List[str]:
    """List all return-series identifiers tracked for *entity_name*.

    Args:
        entity_name (str): Canonical name of the entity.

    Returns:
        List[str]: Series identifiers (e.g. '5y_cumulative_total_return').
    """
    return list_return_series(entity_name)


@_make_tool
def get_series_years_tool(entity_name: str, series_name: str) -> List[int]:
    """Return the years for which data is available.

    Args:
        entity_name (str): Canonical name of the entity.
        series_name (str): Identifier of the return series.

    Returns:
        List[int]: Sorted list of fiscal years with observations.
    """
    return get_series_years(entity_name, series_name)


@_make_tool
def get_return_value_tool(entity_name: str, series_name: str, year: int) -> float:
    """Fetch a single numeric observation.

    Args:
        entity_name (str): Canonical name of the entity.
        series_name (str): Identifier of the return series.
        year (int): Fiscal year of interest.

    Returns:
        float: Numeric return value (relative to an initial $100 investment).
    """
    return get_return_value(entity_name, series_name, year)


# ------------------------- supplementary / distraction tools ----------------
@_make_tool
def get_sector_tool(entity_name: str) -> Optional[str]:
    """Return the sector classification for *company* entities.

    Args:
        entity_name (str): Canonical company name.

    Returns:
        Optional[str]: Sector string, or ``None`` for indices / unknown.
    """
    return get_sector(entity_name)


@_make_tool
def compare_latest_returns_tool(entity1: str, entity2: str) -> float:
    """Difference between *entity1* and *entity2* in their latest common year.

    Args:
        entity1 (str): Canonical name of the first entity.
        entity2 (str): Canonical name of the second entity.

    Returns:
        float: Numerical difference (entity1 − entity2) for the default series.
    """
    return compare_latest_returns(entity1, entity2)

###############################################################################
# Agent constructor
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to all tools.

    Args:
        model_name (str, optional): Chat-model identifier understood by the
            backend provider (defaults to ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): API key for the backend provider.
        api_base (Optional[str]): Optional base URL (useful for self-hosted
            deployments or Azure-style endpoints).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objects = [
        list_all_entities_tool,
        search_entities_tool,
        get_aliases_tool,
        list_return_series_tool,
        get_series_years_tool,
        get_return_value_tool,
        # distraction helpers
        get_sector_tool,
        compare_latest_returns_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity so reasoning is captured in json
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣ Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise the full reasoning trace for debugging
    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
