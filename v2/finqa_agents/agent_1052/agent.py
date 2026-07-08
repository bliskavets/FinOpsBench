import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval infrastructure
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers built on top of the augmented DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reinsurance_agreements,
    get_agreement_perils,
    get_agreement_total_coverage_thousand,
    list_regions_covered_by_agreement,
    find_agreements_with_peril,
)

# ---------------------------------------------------------------------------
# Wrap database helpers as smolagents Tool objects
# ---------------------------------------------------------------------------


@_make_tool
def list_reinsurance_agreements_tool(
    year: Optional[int] = None, collateralized: Optional[bool] = None
) -> List[Dict]:
    """List reinsurance agreements.

    Args:
        year: Calendar year to filter on (e.g. 2014). If *None*, no year
            filtering is applied.
        collateralized: When provided, restricts the result set to contracts
            where *is_collateralized* matches the boolean value.

    Returns:
        A list of dictionaries, each having the keys ``id``, ``agreement_date``
        and ``agreement_name``.
    """
    return list_reinsurance_agreements(year=year, collateralized=collateralized)


@_make_tool
def get_agreement_perils_tool(agreement_id: int) -> List[str]:
    """Return peril types covered by an agreement.

    Args:
        agreement_id: The numeric identifier of a contract obtained from
            ``list_reinsurance_agreements_tool``.

    Returns:
        A list of peril type strings, e.g. ["named storm", "earthquake"].
    """
    return get_agreement_perils(agreement_id)


@_make_tool
def get_agreement_total_coverage_thousand_tool(agreement_id: int) -> int:
    """Return total catastrophe coverage for an agreement.

    Args:
        agreement_id: The numeric identifier of a contract obtained from
            ``list_reinsurance_agreements_tool``.

    Returns:
        The total coverage provided by the agreement expressed in *thousands*
        of US dollars.
    """
    return get_agreement_total_coverage_thousand(agreement_id)


# Optional / distraction tools ----------------------------------------------


@_make_tool
def list_regions_covered_by_agreement_tool(agreement_id: int) -> List[str]:
    """List geographic regions covered by an agreement (auxiliary tool).

    Args:
        agreement_id: Identifier returned by ``list_reinsurance_agreements_tool``.

    Returns:
        A list of region strings.
    """
    return list_regions_covered_by_agreement(agreement_id)


@_make_tool
def find_agreements_with_peril_tool(peril: str, year: Optional[int] = None) -> List[int]:
    """Find agreements that include a given peril.

    Args:
        peril: Peril type to search for (case-insensitive), e.g. "named storm".
        year: Optional calendar year to restrict the search.

    Returns:
        A list of agreement IDs meeting the criteria.
    """
    return find_agreements_with_peril(peril, year)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the reinsurance tools."""

    tool_objects: List[Tool] = [
        list_reinsurance_agreements_tool,
        get_agreement_perils_tool,
        get_agreement_total_coverage_thousand_tool,
        list_regions_covered_by_agreement_tool,
        find_agreements_with_peril_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM agent and persist both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the catastrophe-coverage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣ Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build agent & run ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣ Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
