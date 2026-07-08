import argparse
import json
from pathlib import Path
from typing import List, Tuple, Union, Optional

# ---------------------------------------------------------------------------
# smolagents (tool-calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator
except ImportError as exc:  # pragma: no cover – evaluation infra must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic coming from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_hedge_types as _list_hedge_types,
    list_contracts_for_type as _list_contracts_for_type,
    list_years_for_contract as _list_years_for_contract,
    get_contract_notional_year as _get_contract_notional_year,
    convert_to_billions as _convert_to_billions,
    aggregate_notional_for_type_year as _aggregate_notional_for_type_year,
    get_average_notional_for_type as _get_average_notional_for_type,
)

# ---------------------------------------------------------------------------
# Tool wrappers – the LLM sees only these.  **Every** function MUST have a
# return-type annotation so that *smolagents* can create a JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_hedge_types() -> List[str]:
    """Return every hedge category contained in the finance database.

    Returns:
        List[str]: All distinct hedge categories present in the DB.
    """
    return _list_hedge_types()


@_tool
def list_contracts_for_type(hedge_type: str) -> List[str]:
    """List all hedge contracts that belong to *hedge_type*.

    Args:
        hedge_type (str): Hedge category (e.g., "foreign_currency").

    Returns:
        List[str]: Contract names inside that category.
    """
    return _list_contracts_for_type(hedge_type)


@_tool
def list_years_for_contract(contract_name: str) -> List[int]:
    """Show the fiscal years for which *contract_name* has data.

    Args:
        contract_name (str): Exact contract name.

    Returns:
        List[int]: Sorted list of years.
    """
    return _list_years_for_contract(contract_name)


@_tool
def get_contract_notional_year(contract_name: str, year: int) -> List[Union[float, str]]:
    """Return the notional amount and its unit for *contract_name* in *year*.

    Args:
        contract_name (str): Hedge contract.
        year (int): Fiscal year (e.g., 2012).

    Returns:
        List[Union[float, str]]: [value, unit] where *unit* is "billion" or "million".
    """
    value, unit = _get_contract_notional_year(contract_name, year)
    return [value, unit]


@_tool
def convert_to_billions(value: float, unit: str) -> float:
    """Convert *value* expressed in *unit* to billions.

    Args:
        value (float): Numeric amount.
        unit (str): Either "billion"/"b" or "million"/"m" (case-insensitive).

    Returns:
        float: Amount converted to billions.
    """
    return _convert_to_billions(value, unit)


@_tool
def aggregate_notional_for_type_year(hedge_type: str, year: int) -> float:
    """Sum all contract notionals (in billions) for *hedge_type* in *year*.

    Args:
        hedge_type (str): Hedge category (e.g., "foreign_currency").
        year (int): Fiscal year.

    Returns:
        float: Aggregate notional in billions.
    """
    return _aggregate_notional_for_type_year(hedge_type, year)


@_tool
def get_average_notional_for_type(hedge_type: str) -> float:
    """Compute the multi-year average notional (in billions) for *hedge_type*.

    Args:
        hedge_type (str): Hedge category.

    Returns:
        float: Average notional (billions).
    """
    return _get_average_notional_for_type(hedge_type)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the *smolagents* ToolCallingAgent.

    Args:
        model_name (str, optional): OpenAI chat-model identifier.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """
    tool_registry = [
        list_hedge_types,
        list_contracts_for_type,
        list_years_for_contract,
        get_contract_notional_year,
        convert_to_billions,
        aggregate_notional_for_type_year,
        get_average_notional_for_type,  # deliberate distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")

    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "answer": answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
