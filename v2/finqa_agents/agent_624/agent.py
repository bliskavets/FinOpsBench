import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "`pip install smolagents` before executing this script.  Original error: "
        f"{e}"
    )

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_contract_type_id,
    list_all_contract_type_ids,
    get_notional_amount,
    calculate_percentage,
    get_quarterly_notional,
    get_designations_for_contract,
)

# ---------------------------------------------------------------------------
# smolagents requires each tool wrapper to have *complete* docstrings that
# mention every argument by name.  Otherwise a DocstringParsingException is
# raised when JSON-schemas are generated.  We therefore provide explicit
# Google-style docstrings for every wrapper below.
# ---------------------------------------------------------------------------


@_make_tool
def get_contract_type_id_tool(contract_name: str) -> int:  # noqa: D401
    """Return internal identifier for a derivative contract type.

    Args:
        contract_name: Human-readable contract type name (e.g. "interest rate contracts").

    Returns:
        Unique integer identifier corresponding to *contract_name*.
    """
    return get_contract_type_id(contract_name)


@_make_tool
def list_all_contract_type_ids_tool(year: int) -> List[int]:  # noqa: D401
    """List every contract-type identifier that has notional data for a year.

    Args:
        year: Fiscal year for which identifiers should be listed (e.g. 2012).

    Returns:
        A list of integer *contract_type_id* values available for *year*.
    """
    return list_all_contract_type_ids(year)


@_make_tool
def get_notional_amount_tool(year: int, contract_type_id: int) -> float:  # noqa: D401
    """Fetch annual notional amount for a contract in a given year.

    Args:
        year: Fiscal year (e.g. 2012).
        contract_type_id: Internal identifier of the contract type.

    Returns:
        Notional amount in millions of USD for the specified contract & year.
    """
    return get_notional_amount(year, contract_type_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Compute *part / whole × 100* rounded to one decimal place.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Percentage figure rounded to one decimal (e.g. 75.3).
    """
    return calculate_percentage(part, whole)


# ---------------------------- Distractor tools -----------------------------

@_make_tool
def get_quarterly_notional_tool(year: int, quarter: int, contract_type_id: int) -> float:  # noqa: D401
    """Return quarterly notional amount (in millions). *Distractor tool.*

    Args:
        year: Fiscal year (e.g. 2012).
        quarter: Quarter number (1-4).
        contract_type_id: Internal identifier of the contract type.

    Returns:
        Quarterly notional amount in millions of USD.
    """
    return get_quarterly_notional(year, quarter, contract_type_id)


@_make_tool
def get_designations_for_contract_tool(year: int, contract_type_id: int) -> List[str]:  # noqa: D401
    """List hedging designations attached to a contract. *Distractor tool.*

    Args:
        year: Fiscal year.
        contract_type_id: Internal identifier of the contract type.

    Returns:
        A list of hedging-designation names (strings).
    """
    return get_designations_for_contract(year, contract_type_id)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our tool wrappers.

    Args:
        model_name: Chat model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: Optional API key for the model provider.
        api_base: Optional custom API base URL.

    Returns:
        Configured ToolCallingAgent ready for inference.
    """
    tools = [
        get_contract_type_id_tool,
        list_all_contract_type_ids_tool,
        get_notional_amount_tool,
        calculate_percentage_tool,
        get_quarterly_notional_tool,      # distractor
        get_designations_for_contract_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the supplied system prompt and store results."""
    parser = argparse.ArgumentParser(description="Run the derivative-analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full agent run logs")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist the answer and verbose logs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": getattr(result, "messages", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
