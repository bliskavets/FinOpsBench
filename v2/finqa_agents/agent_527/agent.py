import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents -----------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.\n"
        "Install it via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (implemented in tools_augmented.py) ----
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_banks,
    fetch_bank_id,
    list_deposit_types,
    fetch_deposit_type_id,
    fetch_deposit_balance_million,
    calculate_percentage_change,
    random_bank_sample,
    average_balance_for_bank,
)

###############################################################################
# smolagents wrappers ---------------------------------------------------------
###############################################################################


@_make_tool
def list_all_banks_tool() -> List[str]:
    """Return every bank name stored in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted list of bank names.
    """
    return list_all_banks()


@_make_tool
def fetch_bank_id_tool(bank_name: str) -> int:
    """Translate a *bank_name* into its internal surrogate key.

    Args:
        bank_name (str): Exact name of the bank, e.g. "State Street Corporation".

    Returns:
        int: Internal numeric identifier for the bank.
    """
    return fetch_bank_id(bank_name)


@_make_tool
def list_deposit_types_tool() -> List[str]:
    """List every deposit-type label present in the data-set.

    Returns:
        List[str]: Deposit-type names (e.g. "client deposits").
    """
    return list_deposit_types()


@_make_tool
def fetch_deposit_type_id_tool(deposit_type_name: str) -> int:
    """Map a deposit-type name to its internal identifier.

    Args:
        deposit_type_name (str): Deposit-type label, e.g. "client deposits".

    Returns:
        int: Surrogate key for the deposit type.
    """
    return fetch_deposit_type_id(deposit_type_name)


@_make_tool
def fetch_deposit_balance_million_tool(bank_id: int, deposit_type_id: int, year: int) -> int:
    """Return the year-end balance (in millions USD) for a composite key.

    Args:
        bank_id (int): Numeric id for the bank (see `fetch_bank_id_tool`).
        deposit_type_id (int): Numeric id for the deposit type (see `fetch_deposit_type_id_tool`).
        year (int): Calendar year (e.g. 2018).

    Returns:
        int: Balance expressed in whole millions of USD.
    """
    return fetch_deposit_balance_million(bank_id, deposit_type_id, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        new_value (float): The newer figure.
        old_value (float): The older / base figure.

    Returns:
        float: Percentage change rounded to one decimal place (e.g. 2.0).
    """
    return calculate_percentage_change(new_value, old_value)


# ---------------------- Optional / distraction tools -------------------------


@_make_tool
def random_bank_sample_tool(k: int = 2) -> List[str]:
    """Return *k* random bank names (purely exploratory).

    Args:
        k (int, optional): Number of names to return. Defaults to 2.

    Returns:
        List[str]: Randomly-selected bank names.
    """
    return random_bank_sample(k)


@_make_tool
def average_balance_for_bank_tool(bank_id: int, start_year: int, end_year: int) -> float:
    """Average *total deposits* balance for *bank_id* between two years.

    Args:
        bank_id (int): Bank identifier.
        start_year (int): Inclusive start of the period.
        end_year (int): Inclusive end of the period.

    Returns:
        float: Average balance (in millions USD).
    """
    return average_balance_for_bank(bank_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent -----------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents `ToolCallingAgent` wired to our wrapped tools.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Alternate base URL (Azure / self-hosted etc.).

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    tool_objects = [
        list_all_banks_tool,
        fetch_bank_id_tool,
        list_deposit_types_tool,
        fetch_deposit_type_id_tool,
        fetch_deposit_balance_million_tool,
        calculate_percentage_change_tool,
        random_bank_sample_tool,
        average_balance_for_bank_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional, for Azure/OAI etc.)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent + run ---------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # `result` exposes `.output` and `.messages` attributes (per smolagents)
    final_answer: str = result.output.strip() if hasattr(result, "output") else str(result).strip()
    chat_log: Any = result.messages if hasattr(result, "messages") else []

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": chat_log,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
