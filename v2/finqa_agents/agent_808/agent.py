import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency  ▸  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_brand_id,
    get_latest_divestiture_transaction_id,
    get_transaction_amount_in_mn,
    list_all_brands,
    list_amount_types_for_transaction,
    get_divestiture_buyer,
    list_all_transactions_of_type,
)

###############################################################################
# Tool wrappers – expose *Python* functions as *smolagents* Tools
###############################################################################


@make_tool
def get_brand_id_tool(brand_name: str) -> int:
    """Return the internal identifier for a brand.

    Args:
        brand_name: Brand name (case-insensitive), e.g. "Starter".

    Returns:
        Integer primary-key ID for the supplied brand.
    """
    return get_brand_id(brand_name)


@make_tool
def get_latest_divestiture_transaction_id_tool(brand_id: int) -> int:
    """Fetch the most recent divestiture transaction ID for a brand.

    Args:
        brand_id: Numeric brand identifier obtained from ``get_brand_id_tool``.

    Returns:
        Transaction ID (int) of the latest divestiture recorded for the brand.
    """
    return get_latest_divestiture_transaction_id(brand_id)


@make_tool
def get_transaction_amount_in_mn_tool(transaction_id: int, amount_type: str) -> float:
    """Retrieve a monetary amount (in millions of USD) for a transaction.

    Args:
        transaction_id: Transaction identifier.
        amount_type: Type of amount required – e.g. "proceeds" or "gain".

    Returns:
        Amount expressed in millions of U.S. dollars.
    """
    return get_transaction_amount_in_mn(transaction_id, amount_type)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools
# ---------------------------------------------------------------------------

@make_tool
def list_all_brands_tool() -> List[str]:
    """List every brand contained in the database.

    Returns:
        Alphabetically-sorted list of brand names.
    """
    return list_all_brands()


@make_tool
def list_amount_types_for_transaction_tool(transaction_id: int) -> List[str]:
    """List the kind of monetary amounts available for a transaction.

    Args:
        transaction_id: Transaction identifier.

    Returns:
        List of strings such as ["proceeds", "gain"].
    """
    return list_amount_types_for_transaction(transaction_id)


@make_tool
def get_divestiture_buyer_tool(brand_name: str) -> str:
    """Return the buyer’s name for a brand divestiture.

    Args:
        brand_name: Brand sold, e.g. "Starter".

    Returns:
        Buyer entity name as a string.
    """
    return get_divestiture_buyer(brand_name)


@make_tool
def list_all_transactions_of_type_tool(tx_type: str) -> List[int]:
    """Return IDs of all transactions of a given type.

    Args:
        tx_type: Transaction type filter, e.g. "Divestiture".

    Returns:
        List of transaction IDs (ints).
    """
    return list_all_transactions_of_type(tx_type)

###############################################################################
# Helper – construct agent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up to all defined tools."""

    tools = [
        # primary tools
        get_brand_id_tool,
        get_latest_divestiture_transaction_id_tool,
        get_transaction_amount_in_mn_tool,
        # supplementary tools
        list_all_brands_tool,
        list_amount_types_for_transaction_tool,
        get_divestiture_buyer_tool,
        list_all_transactions_of_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize messages safely (fall back to string if model_dump unavailable)
    messages_serialized = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
    ]
    verbose_payload = {"output": final_answer, "messages": messages_serialized}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
