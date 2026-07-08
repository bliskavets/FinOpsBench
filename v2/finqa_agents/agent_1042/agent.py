import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Any

# ---------------------------------------------------------------------------
# Third-party imports – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided at eval time
    raise ImportError(
        "The `smolagents` package is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented elsewhere in the repo)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    get_primary_network_id,
    get_total_route_miles,
    get_owned_route_miles,
    list_networks_for_company,
    get_random_stats_snapshot,
)

# ---------------------------------------------------------------------------
# Tool wrappers – the ONLY interface exposed to the LLM agent
# ---------------------------------------------------------------------------
# NOTE ▸ The smolagents decorator requires fully-fledged Google-style docstrings
#        including **Args** / **Returns** sections for every parameter; otherwise
#        JSON schema generation fails.  We therefore provide explicit
#        docstrings for each wrapper.
# ---------------------------------------------------------------------------


@_tool
def list_all_companies_tool() -> List[str]:
    """Return the legal names of all companies present in the database.

    Returns:
        A list of company names (e.g., ``["Union Pacific Corporation", ...]``).
    """

    return list_all_companies()


@_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a *company name* into its internal numeric identifier.

    Args:
        company_name: The exact name of the company as stored in the database
            (case sensitive).

    Returns:
        The ``company_id`` associated with *company_name*.
    """

    return get_company_id_by_name(company_name)


@_tool
def get_primary_network_id_tool(company_id: int) -> int:
    """Return the *primary* rail-network identifier for a company.

    Args:
        company_id: Numeric identifier previously obtained via
            ``get_company_id_by_name_tool``.

    Returns:
        The ``network_id`` of the first (primary) network for the company.
    """

    return get_primary_network_id(company_id)


@_tool
def get_total_route_miles_tool(network_id: int, fiscal_year: int) -> int:
    """Fetch **total** route-miles for a given network and year.

    Args:
        network_id: Identifier of the rail network.
        fiscal_year: Four-digit fiscal year (e.g., ``2017``).

    Returns:
        Total route miles (owned + trackage rights) for that network and year.
    """

    return get_total_route_miles(network_id, fiscal_year)


@_tool
def get_owned_route_miles_tool(network_id: int, fiscal_year: int) -> int:
    """Fetch **owned** route-miles for a given network and year.

    Args:
        network_id: Identifier of the rail network.
        fiscal_year: Four-digit fiscal year (e.g., ``2017``).

    Returns:
        Route miles *owned* outright by the company for that network and year.
    """

    return get_owned_route_miles(network_id, fiscal_year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal path
# ---------------------------------------------------------------------------


@_tool
def list_networks_for_company_tool(company_id: int) -> List[int]:
    """Return *all* network identifiers that belong to a company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A list of ``network_id`` integers associated with the company.
    """

    return list_networks_for_company(company_id)


@_tool
def get_random_stats_snapshot_tool(year: int) -> Tuple[str, int, int]:
    """Return **one random** (company, total, owned) triple for a year.

    Args:
        year: Fiscal year to sample from.

    Returns:
        A tuple ``(company_name, total_route_miles, owned_route_miles)`` chosen
        at random for the specified *year*.
    """

    return get_random_stats_snapshot(year)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tool set.

    Args:
        model_name: The chat-model name compatible with OpenAI-style APIs.
        api_key:    OpenAI API key (may be ``None`` if the environment variable
                     ``OPENAI_API_KEY`` is already set).
        api_base:   Alternate base URL for OpenAI-compatible endpoints.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_registry = [
        list_all_companies_tool,
        get_company_id_by_name_tool,
        get_primary_network_id_tool,
        get_total_route_miles_tool,
        get_owned_route_miles_tool,
        # Decoys
        list_networks_for_company_tool,
        get_random_stats_snapshot_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=llm,
        tools=tool_registry,
        max_steps=12,
        verbosity_level=0,  # set >0 for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to store the agent's full reasoning (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
