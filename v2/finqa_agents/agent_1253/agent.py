import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents imports – these are provided in the execution environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (operate on the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_space_types,
    get_policy_codes_by_space,
    get_min_max_lease_years_for_policy,
    get_renewal_range,
    list_policy_codes,
    get_financial_narrative,
)

###############################################################################
# smolagents-compatible TOOL WRAPPERS                                           
###############################################################################


@_make_tool
def list_space_types_tool() -> List[str]:
    """Return every lease *space-type* name stored in the database.

    Returns
    -------
    List[str]
        A list of space-type names, e.g. ``[\"kiosk\", \"office\", \"retail\", \"warehouse\"]``.
    """
    return list_space_types()


@_make_tool
def get_policy_codes_by_space_tool(space_type: str) -> List[str]:
    """Return the lease-policy code(s) associated with a given space type.

    Args:
        space_type: Name of the space type (case-insensitive), e.g. ``"retail"``.

    Returns:
        A list of policy codes linked to *space_type*.  Multiple codes may be
        returned if the space type is governed by more than one policy.
    """
    return get_policy_codes_by_space(space_type)


@_make_tool
def get_min_max_lease_years_for_policy_tool(policy_code: str) -> Tuple[int, int]:
    """Return the shortest and longest lease terms for a policy code.

    Args:
        policy_code: Lease-policy identifier such as ``"STD_RETL_2007"``.

    Returns:
        A tuple ``(min_years, max_years)`` giving the minimum and maximum lease
        duration, in years, allowed by the policy.
    """
    return get_min_max_lease_years_for_policy(policy_code)


# ------------------------ supplementary / decoy tools ----------------------- #


@_make_tool
def get_renewal_range_tool(policy_code: str) -> Optional[Tuple[int, int]]:
    """Return the allowable renewal-term range for a lease policy.

    Args:
        policy_code: Lease-policy identifier.

    Returns:
        ``(min_extra, max_extra)`` additional years permitted for renewals, or
        ``None`` if the policy defines no renewal option.
    """
    return get_renewal_range(policy_code)


@_make_tool
def list_policy_codes_tool() -> List[str]:
    """Return **all** lease-policy codes stored in the database.

    Returns:
        List of every policy code (mostly noise for the target task).
    """
    return list_policy_codes()


@_make_tool
def get_financial_narrative_tool(year: int) -> Optional[str]:
    """Return the narrative text for *year* from the fake financials table.

    Args:
        year: Fiscal year of interest.

    Returns:
        Narrative string if one exists, otherwise ``None``.
    """
    return get_financial_narrative(year)

###############################################################################
# OFFLINE FALLBACK – deterministic computation (used when --model_name=offline)
###############################################################################

def _compute_answer_offline() -> str:
    """Derive the final answer deterministically without an LLM."""

    # 1️⃣  Discover space types
    spaces = list_space_types()
    retail = next((s for s in spaces if s.lower() == "retail"), None)
    if retail is None:
        raise RuntimeError("Retail space type not found in DB (offline mode).")

    # 2️⃣  Retrieve policy codes
    policy_codes = get_policy_codes_by_space(retail)
    if not policy_codes:
        raise RuntimeError("No policy linked to retail (offline mode).")

    # 3️⃣  Collect min / max lease terms across all policies
    mins, maxs = [], []
    for code in policy_codes:
        min_years, max_years = get_min_max_lease_years_for_policy(code)
        mins.append(min_years)
        maxs.append(max_years)

    lease_range = max(maxs) - min(mins)
    return str(lease_range)

###############################################################################
# Helper to build the ToolCallingAgent                                         
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tool wrappers."""

    toolset = [
        list_space_types_tool,
        get_policy_codes_by_space_tool,
        get_min_max_lease_years_for_policy_tool,
        # distractor tools
        get_renewal_range_tool,
        list_policy_codes_tool,
        get_financial_narrative_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="LLM model name (use 'offline' to run without external API calls)",
    )
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (ignored if offline)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM provider")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Run in offline or LLM mode
    # ------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        final_answer = _compute_answer_offline()
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "steps": [
                "list_space_types() → identify 'retail'",
                "get_policy_codes_by_space('retail')",
                "get_min_max_lease_years_for_policy(<code>)",
                "Compute range (max − min)",
            ],
            "output": final_answer,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = str(agent_result.output).strip()

        verbose_payload = {
            "mode": "llm",
            "output": final_answer,
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
        }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
