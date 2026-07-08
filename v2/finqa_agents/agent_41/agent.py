import argparse
import json
from pathlib import Path
from typing import Any, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n`pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_issuers,
    list_bonds_for_issuer,
    get_latest_term_version,
    get_coupon_rate_percent,
    get_payment_frequency,
    get_latest_principal_millions,
    compute_periodic_interest_payment,
    get_misc_cash_flows,
    list_all_bond_ids,
)

###############################################################################
# Wrap every helper inside a smolagents-compatible @tool decorated function.
# IMPORTANT: smolagents parses the docstring to build a JSON schema, therefore
# each **argument** MUST be documented under an "Args:" section (Google style).
###############################################################################


@_tool
def search_issuers_tool(keyword: str) -> List[Tuple[int, str]]:
    """Find issuers whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside issuer names.

    Returns:
        A list of tuples ``(issuer_id, name)`` sorted alphabetically.
    """
    return search_issuers(keyword)


@_tool
def list_bonds_for_issuer_tool(issuer_id: int) -> List[Tuple[int, str]]:
    """List all bonds belonging to the specified issuer.

    Args:
        issuer_id: Primary-key of the desired issuer (integer).

    Returns:
        A list of tuples ``(bond_id, bond_name)`` ordered by *bond_id*.
    """
    return list_bonds_for_issuer(issuer_id)


@_tool
def get_latest_term_version_tool(bond_id: int) -> int:
    """Fetch the highest *version* number of contractual terms for *bond_id*.

    Args:
        bond_id: Primary-key identifying the bond.

    Returns:
        The latest (maximum) version integer present in *bond_terms* table.
    """
    return get_latest_term_version(bond_id)


@_tool
def get_coupon_rate_percent_tool(bond_id: int, version: Optional[int] = None) -> float:
    """Retrieve the annual coupon rate (percentage) for a bond/version.

    Args:
        bond_id: Target bond primary-key.
        version: Optional specific version to query.  If *None*, the latest
            available version is selected automatically.

    Returns:
        The fixed annual coupon rate expressed as a percentage (e.g. 7.81).
    """
    return get_coupon_rate_percent(bond_id, version)


@_tool
def get_payment_frequency_tool(bond_id: int, version: Optional[int] = None) -> str:
    """Return the payment-frequency string for a bond (e.g. "semi-annual").

    Args:
        bond_id: Bond primary-key.
        version: Optional terms version. If omitted, the latest version is used.

    Returns:
        Human-readable payment frequency description.
    """
    return get_payment_frequency(bond_id, version)


@_tool
def get_latest_principal_millions_tool(bond_id: int) -> float:
    """Fetch the most-recent outstanding principal balance.

    Args:
        bond_id: Bond primary-key.

    Returns:
        Principal outstanding *in millions of USD* for the most recent
        reporting date available in the database.
    """
    return get_latest_principal_millions(bond_id)


@_tool
def compute_periodic_interest_payment_tool(bond_id: int) -> float:
    """Compute the coupon payment due each period for the specified bond.

    Args:
        bond_id: Bond primary-key.

    Returns:
        Interest payment per coupon period (in millions USD).
    """
    return compute_periodic_interest_payment(bond_id)

# ---------------------------------------------------------------------------
# "Noise" tools – exposed but not needed to solve the task (add complexity)
# ---------------------------------------------------------------------------


@_tool
def get_misc_cash_flows_tool(bond_id: int, limit: int = 3) -> List[Tuple[str, float, str]]:
    """Return a random subset of miscellaneous cash-flow rows.

    Args:
        bond_id: Bond primary-key.
        limit: Maximum number of rows to return.

    Returns:
        List of tuples ``(cf_date, amount_mil, description)``. Pure distraction.
    """
    return get_misc_cash_flows(bond_id, limit)


@_tool
def list_all_bond_ids_tool() -> List[int]:
    """Return *all* bond_id values in the database (mostly noise).

    Returns:
        A list of integers representing every bond_id stored in the DB.
    """
    return list_all_bond_ids()

###############################################################################
# Helper to assemble the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to every tool above."""

    tool_objects = [
        search_issuers_tool,
        list_bonds_for_issuer_tool,
        get_latest_term_version_tool,
        get_coupon_rate_percent_tool,
        get_payment_frequency_tool,
        get_latest_principal_millions_tool,
        compute_periodic_interest_payment_tool,
        # -- noise tools ---------------------------------------------------
        get_misc_cash_flows_tool,
        list_all_bond_ids_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,   # capture reasoning chain for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
