import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as err:  # pragma: no cover – evaluation infra provides smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_contract_names,
    fetch_contract_id_by_name,
    fetch_lease_payment_amount,
    fetch_present_value_for_contract,
    list_all_lessees,          # decoy
    fetch_total_lease_payments,  # decoy
    fetch_interest_component,    # decoy
)

# ---------------------------------------------------------------------------
# Each Python helper is wrapped with @smol_tool so the agent can invoke it.  
# Docstrings follow **Google style** which the smolagents parser expects.
# ---------------------------------------------------------------------------


@smol_tool
def list_available_contract_names_tool() -> List[str]:
    """Return all lease-contract names stored in the database.

    Returns:
        List[str]: Sorted list of contract names.
    """

    return list_available_contract_names()


@smol_tool
def fetch_contract_id_by_name_tool(contract_name: str) -> Optional[int]:
    """Translate a human-readable contract name to its internal identifier.

    Args:
        contract_name (str): A contract name obtained from
            ``list_available_contract_names_tool``.

    Returns:
        Optional[int]: Numeric ``contract_id`` for *contract_name*, or ``None``
        if the contract is not found.
    """

    return fetch_contract_id_by_name(contract_name)


@smol_tool
def fetch_lease_payment_amount_tool(contract_id: int, year_label: str) -> Optional[int]:
    """Return the minimum lease payment amount.

    Args:
        contract_id (int): Internal identifier for the contract.
        year_label (str): Row label in the payment schedule (e.g., ``"2022"``).

    Returns:
        Optional[int]: Lease-payment amount (in thousands of USD) or ``None``
        when unavailable.
    """

    return fetch_lease_payment_amount(contract_id, year_label)


@smol_tool
def fetch_present_value_for_contract_tool(contract_id: int) -> Optional[int]:
    """Return the present value of net minimum lease payments for a contract.

    Args:
        contract_id (int): Internal contract identifier.

    Returns:
        Optional[int]: Present value (in thousands of USD) of net minimum lease
        payments, or ``None`` if not stored.
    """

    return fetch_present_value_for_contract(contract_id)

# ---------------------------------------------------------------------------
# Decoy helpers – *not required* for the optimal reasoning path.  
# They are still exposed so the agent must pick the right tools.
# ---------------------------------------------------------------------------


@smol_tool
def list_all_lessees_tool() -> List[str]:
    """List all unique lessee names contained in the contracts table.

    Returns:
        List[str]: Sorted list of lessee names.
    """

    return list_all_lessees()


@smol_tool
def fetch_total_lease_payments_tool(contract_id: int) -> Optional[int]:
    """Return the *total* minimum lease payments row for a contract.

    Args:
        contract_id (int): Internal contract identifier.

    Returns:
        Optional[int]: Total lease payments (in thousands of USD) or ``None``.
    """

    return fetch_total_lease_payments(contract_id)


@smol_tool
def fetch_interest_component_tool(contract_id: int, year_label: str) -> Optional[int]:
    """Return the interest component for a contract/year (decoy information).

    Args:
        contract_id (int): Internal contract identifier.
        year_label (str): Year label (e.g., ``"2022"``).

    Returns:
        Optional[int]: Interest component (in thousands of USD) or ``None`` if
        not stored.
    """

    return fetch_interest_component(contract_id, year_label)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name (str): Chat-completion model name.
        api_key (Optional[str]): API key for the provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent.
    """

    tool_suite = [
        list_available_contract_names_tool,
        fetch_contract_id_by_name_tool,
        fetch_lease_payment_amount_tool,
        fetch_present_value_for_contract_tool,
        # Decoys
        list_all_lessees_tool,
        fetch_total_lease_payments_tool,
        fetch_interest_component_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the Lease-Percentage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning trace will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model name.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    # ``result.messages`` is not JSON-serialisable; convert to string.
    Path(args.output_verbose).write_text(
        json.dumps({"output": result.output, "messages": str(result.messages)})
    )


if __name__ == "__main__":
    main()
