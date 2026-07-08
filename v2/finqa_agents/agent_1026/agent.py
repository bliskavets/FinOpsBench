import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation harness provides deps
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_lease_ids,
    get_lease_payment_amount,
    get_all_payments_for_lease,
    # ‑- noise / distractor helpers
    get_total_pension_expense,
    get_legal_reserve_by_type,
)

###############################################################################
#   Wrap every helper with @tool so the LLM can invoke it.                    #
###############################################################################

@make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Return the internal primary-key identifier for a company.

    Args:
        company_name: Company name exactly as stored in the database.

    Returns:
        Integer *company_id* that uniquely identifies the company.
    """
    return get_company_id_by_name(company_name)


@make_tool
def list_lease_ids_tool(company_id: int, lease_type: str = "operating") -> List[int]:
    """List the lease-contract IDs for a company / lease type.

    Args:
        company_id: Numeric company identifier obtained from
            ``get_company_id_by_name_tool``.
        lease_type: Lease type to filter by (e.g., "operating"). Defaults
            to "operating".

    Returns:
        A list of integer ``lease_id`` values matching the filter.
    """
    return list_lease_ids(company_id, lease_type)


@make_tool
def get_lease_payment_amount_tool(lease_id: int, year_offset: int) -> int:
    """Retrieve the scheduled payment for a specific lease year.

    Args:
        lease_id: Identifier of the lease contract.
        year_offset: Offset year (1 = first fiscal year after the reporting
            date … 6 = payments due after five years).

    Returns:
        Amount in whole U.S. dollars due in that year for the lease.
    """
    return get_lease_payment_amount(lease_id, year_offset)


@make_tool
def get_all_payments_for_lease_tool(lease_id: int) -> Dict[int, int]:
    """Return the full payment schedule for a lease.

    Args:
        lease_id: Identifier of the lease contract.

    Returns:
        Mapping ``{year_offset -> amount_usd}`` covering offsets 1-6.
    """
    return get_all_payments_for_lease(lease_id)

# --------------------------- Noise tools ------------------------------------

@make_tool
def get_total_pension_expense_tool(company_id: int) -> int:
    """Sum of pension expenses for the specified company (distractor).

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        Total expense in whole U.S. dollars recorded in the *pension_expense*
        table for that company.
    """
    return get_total_pension_expense(company_id)


@make_tool
def get_legal_reserve_by_type_tool(company_id: int, claim_type: str) -> int:
    """Return the legal reserve amount for a particular claim type.

    Args:
        company_id: Numeric identifier of the company.
        claim_type: Type of claim (e.g., "patent", "contract").

    Returns:
        Reserve amount in whole U.S. dollars.
    """
    return get_legal_reserve_by_type(company_id, claim_type)

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to all finance tools."""

    tool_registry: List[Tool] = [
        get_company_id_by_name_tool,
        list_lease_ids_tool,
        get_lease_payment_amount_tool,
        get_all_payments_for_lease_tool,
        # noise helpers
        get_total_pension_expense_tool,
        get_legal_reserve_by_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    """Run the LLM agent with the specified system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Run the ADI rental-payment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key, if needed")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL, if using an alternative")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and execute ----------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # The smolagents ToolCallingAgent returns an object whose `.output` stores
    # the assistant's final reply.
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Convert messages to a serialisable form
    messages_serialisable: List[Any] = []
    for m in result.messages:
        # result.messages elements are pydantic BaseModel, convert via dict()
        try:
            messages_serialisable.append(m.dict())
        except AttributeError:
            messages_serialisable.append(str(m))

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
