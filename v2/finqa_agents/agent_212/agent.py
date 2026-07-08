import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must be available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – fails fast during evaluation
    raise ImportError(
        "The 'smolagents' Python package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – deferred import after smolagents
    list_available_years,
    list_regions,
    get_countries_in_region,
    get_country_name,
    get_new_sites_for_country,
    get_acquired_and_constructed,
)

###############################################################################
# Wrapper functions exposed to the LLM as *tools*                            #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *site statistics* exist.

    Returns:
        A list of integer years available in the database, sorted ascendingly.
    """
    return list_available_years()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the distinct region labels present in the database.

    Returns:
        A list of region strings such as ``["domestic", "international"]``.
    """
    return list_regions()


@_make_tool
def get_countries_in_region_tool(region: str) -> List[str]:
    """Return ISO-3166 country codes that belong to *region*.

    Args:
        region: The region label to query (e.g., ``"domestic"``).

    Returns:
        A list of two-letter ISO country codes that belong to the specified
        region.
    """
    return get_countries_in_region(region)


@_make_tool
def get_country_name_tool(country_code: str) -> str:
    """Return the full country name for a given ISO code.

    Args:
        country_code: Two-letter ISO-3166 country code (e.g., ``"US"``).

    Returns:
        The full country name corresponding to ``country_code`` (e.g.,
        ``"United States"``).
    """
    return get_country_name(country_code)


@_make_tool
def get_new_sites_for_country_tool(year: int, country_code: str) -> int:
    """Return total **new sites** (acquired + constructed) for a country & year.

    Args:
        year: Fiscal year of interest (e.g., ``2010``).
        country_code: Two-letter ISO country code (e.g., ``"US"``).

    Returns:
        The integer count of new (acquired + constructed) sites for the given
        ``(year, country_code)`` pair.
    """
    return get_new_sites_for_country(year, country_code)


@_make_tool
def get_acquired_and_constructed_tool(year: int, country_code: str) -> tuple:  # type: ignore[override]
    """Return a tuple ``(acquired, constructed)`` for *(year, country)*.

    Args:
        year: Fiscal year of interest (e.g., ``2010``).
        country_code: Two-letter ISO country code (e.g., ``"US"``).

    Returns:
        A tuple ``(acquired, constructed)`` containing two integers: the number
        of sites acquired and the number constructed in ``year`` for
        ``country_code``.
    """
    return get_acquired_and_constructed(year, country_code)

###############################################################################
# Agent builder                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Identifier for the chat model.
        api_key: API key (if required by the backend provider).
        api_base: Optional custom API base URL.

    Returns:
        An instance of :class:`smolagents.ToolCallingAgent` ready to be run.
    """

    tool_objs = [
        list_available_years_tool,
        list_regions_tool,
        get_countries_in_region_tool,
        get_country_name_tool,
        get_new_sites_for_country_tool,
        get_acquired_and_constructed_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,       # generous upper-bound for this task
        verbosity_level=20, # keep detailed reasoning for debugging
        return_full_result=True,
    )

###############################################################################
# Helper – serialise chat messages                                           #
###############################################################################

def _serialise_messages(raw_messages: Any) -> List[Dict[str, str]]:
    """Convert *raw_messages* (ChatMessage objects) into JSON-serialisable dicts."""

    serialised: List[Dict[str, str]] = []
    if not raw_messages:
        return serialised

    for msg in raw_messages:
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": str(role), "content": str(content)})
        else:
            serialised.append({"repr": str(msg)})
    return serialised

###############################################################################
# CLI entry point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-enabled financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's full reasoning / tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # `run_result` is a ToolCallingAgentResult with `.output` and `.messages`.
    final_answer: str = getattr(run_result, "output", str(run_result)).strip()
    raw_messages = getattr(run_result, "messages", [])

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(raw_messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
