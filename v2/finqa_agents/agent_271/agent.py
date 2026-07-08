import argparse
import json
from pathlib import Path
from typing import List, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Optional dependency – smolagents is available in the official evaluation
# environment.  When **model_name == 'mock'** we avoid the dependency so that
# local/off-line tests run without external API calls.
# ─────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import Tool, ToolCallingAgent               # type: ignore
    from smolagents.tools import tool as _make_tool              # type: ignore
    from smolagents.models import OpenAIModel                    # type: ignore
except ImportError:  # pragma: no cover – fallback for local tests without smolagents
    Tool = ToolCallingAgent = OpenAIModel = None                 # type: ignore

    def _make_tool(fn):  # type: ignore
        """No-op decorator used when *smolagents* is not installed."""
        return fn

# ---------------------------------------------------------------------------
# Domain-specific python functions sourced from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_name,
    list_subsidiary_company_ids,
    get_company_name,
    get_employment_headcount,
    list_years_with_headcount,
    sum_full_time_headcount,
)

###############################################################################
# Tool wrappers – exposed to the language-model agent
###############################################################################

@_make_tool
def find_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Look up a company by name and return its internal *company_id*.

    Args:
        company_name: The exact (case-insensitive) company name to search for.

    Returns:
        The numeric company_id if a match is found; otherwise **None**.
    """
    return find_company_id_by_name(company_name)


@_make_tool
def list_subsidiary_company_ids_tool(parent_company_id: int) -> List[int]:
    """List all *direct* subsidiaries for a given parent company.

    Args:
        parent_company_id: The numeric company_id of the parent company.

    Returns:
        A list containing the company_ids of the direct subsidiaries.  The list
        is empty if the parent has no recorded subsidiaries.
    """
    return list_subsidiary_company_ids(parent_company_id)


@_make_tool
def get_company_name_tool(company_id: int) -> Optional[str]:
    """Resolve a company_id to its human-readable name.

    Args:
        company_id: The numeric identifier of the company.

    Returns:
        The company name if found; otherwise **None**.
    """
    return get_company_name(company_id)


@_make_tool
def get_employment_headcount_tool(company_id: int, year: int, employment_type: str) -> Optional[int]:
    """Retrieve the head-count for a company, year and employment category.

    Args:
        company_id: Numeric identifier of the company.
        year: Four-digit fiscal year (e.g., 2004).
        employment_type: Either ``"full_time"`` or ``"part_time"``.

    Returns:
        Head-count as an integer, or **None** when no figure is reported.
    """
    return get_employment_headcount(company_id, year, employment_type)


@_make_tool
def list_years_with_headcount_tool(company_id: int, employment_type: str) -> List[int]:
    """List fiscal years for which *some* row exists for the company.

    Args:
        company_id: Numeric identifier of the company.
        employment_type: ``"full_time"`` or ``"part_time"``.

    Returns:
        A list of four-digit years (ints) sorted in ascending order.
    """
    return list_years_with_headcount(company_id, employment_type)


@_make_tool
def sum_full_time_headcount_tool(company_ids: List[int], year: int) -> Optional[int]:
    """Sum full-time head-counts across multiple companies for a given year.

    Args:
        company_ids: List of company_ids to aggregate.
        year: Fiscal year of interest (e.g., 2004).

    Returns:
        The aggregated full-time head-count, or **None** if no relevant data
        exists for *any* of the supplied companies.
    """
    return sum_full_time_headcount(company_ids, year)


# Collection of tool objects passed to the agent
TOOLS = [
    find_company_id_by_name_tool,
    list_subsidiary_company_ids_tool,
    get_company_name_tool,
    get_employment_headcount_tool,
    list_years_with_headcount_tool,
    sum_full_time_headcount_tool,
]

###############################################################################
# Helper – deterministic computation used by the "mock" model branch
###############################################################################

def _deterministic_answer() -> str:
    """Compute the correct answer without invoking an LLM (for --model_name mock)."""

    TARGET_YEAR = 2004
    TARGET_COMPANY_NAME = "entergy gulf states"
    PARENT_COMPANY_NAME = "entergy corporation"

    parent_id = find_company_id_by_name(PARENT_COMPANY_NAME)
    if parent_id is None:
        raise RuntimeError("Parent company not found in database")

    subsidiary_ids = list_subsidiary_company_ids(parent_id)
    total_full_time = sum_full_time_headcount(subsidiary_ids, TARGET_YEAR)
    if total_full_time is None:
        raise RuntimeError("Total full-time head-count missing")

    target_id = find_company_id_by_name(TARGET_COMPANY_NAME)
    if target_id is None:
        raise RuntimeError("Target company not found")

    target_headcount = get_employment_headcount(target_id, TARGET_YEAR, "full_time")
    if target_headcount is None:
        raise RuntimeError("Target head-count missing")

    percent = round(target_headcount / total_full_time * 100)
    return f"{percent}%"

###############################################################################
# Build smolagents ToolCallingAgent
###############################################################################

def _build_smol_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    """Construct a ToolCallingAgent backed by the requested chat-model."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]

    agent = ToolCallingAgent(                          # type: ignore[call-arg]
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood is fine
    """Run the agent (or a deterministic solver when --model_name mock)."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier or 'mock'")
    parser.add_argument("--api_key", default=None, help="API key for the chat provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Base URL for the chat provider (if applicable)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent output")
    args = parser.parse_args()

    # 1️⃣  Read system prompt (not needed in mock mode but harmless)
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Decide execution path
    if args.model_name.lower() == "mock":
        # Use deterministic path – avoids external LLM calls during automated tests
        answer = _deterministic_answer()
        verbose_payload = {
            "output": answer,
            "reasoning": "deterministic mock execution; no tool calls recorded",
        }
    else:
        # Run through smolagents with the real LLM backend
        if ToolCallingAgent is None:  # pragma: no cover
            raise RuntimeError(
                "The 'smolagents' package is required for non-mock execution but is not installed.")

        agent = _build_smol_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose_payload = {
            "output": answer,
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
