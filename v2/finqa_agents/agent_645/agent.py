import argparse
import json
from pathlib import Path
from typing import List, Dict, Union, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (must be available in the eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as ie:  # pragma: no cover – the package is expected to exist
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` and retry."
    ) from ie

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_contract_types,
    lookup_contract_id,
    list_metrics_for_contract,
    fetch_balance,
    get_balances_across_years,
    calculate_average,
    get_fair_value_level,
    list_valuation_techniques,
)

###############################################################################
# Wrapper layer – expose every helper as a *smolagents* tool                  #
###############################################################################
# NOTE:  smolagents parses Google-style "Args:" / "Returns:" docstrings in
#        order to auto-generate a JSON schema for each tool.  Therefore EVERY
#        argument appearing in the function signature **must** be documented
#        underneath an "Args:" section; otherwise an exception is raised at
#        import time.                                                           
###############################################################################

@_make_tool
def list_contract_types_tool() -> List[str]:
    """Return all derivative contract names available in the database.

    Returns:
        List[str]: A list containing the human-readable names of every
            derivative contract (e.g., "interest rate swaps").
    """
    return list_contract_types()


@_make_tool
def lookup_contract_id_tool(contract_name: str) -> int:
    """Look up the internal identifier (primary key) for a contract.

    Args:
        contract_name (str): The exact, human-readable name of the derivative
            contract whose ID should be retrieved – e.g., "interest rate swaps".

    Returns:
        int: The numeric primary-key ID corresponding to *contract_name*.
    """
    return lookup_contract_id(contract_name)


@_make_tool
def list_metrics_for_contract_tool(contract_name: str) -> List[str]:
    """List the distinct metrics recorded for a given contract.

    Args:
        contract_name (str): Human-readable contract name for which the metric
            list is requested.

    Returns:
        List[str]: Metric identifiers such as "aocl" or "net_income_effect".
    """
    return list_metrics_for_contract(contract_name)


@_make_tool
def fetch_balance_tool(contract_name: str, year: int, metric: str = "aocl") -> int:
    """Retrieve a single numeric balance (in thousands) from the database.

    Args:
        contract_name (str): The derivative contract, e.g., "interest rate swaps".
        year (int): Fiscal year for which the balance is requested (e.g., 2009).
        metric (str, optional): Metric to query. Defaults to "aocl" (Accumulated
            Other Comprehensive Loss).

    Returns:
        int: The requested balance expressed in thousands of dollars.
    """
    return fetch_balance(contract_name, year, metric)


@_make_tool
def get_balances_across_years_tool(contract_name: str, metric: str = "aocl") -> Dict[int, int]:
    """Return balances for *all* years of a given contract & metric.

    Args:
        contract_name (str): The derivative contract name.
        metric (str, optional): Metric identifier (default "aocl").

    Returns:
        Dict[int, int]: Mapping from *year* → *balance* (in thousands).
    """
    return get_balances_across_years(contract_name, metric)


@_make_tool
def calculate_average_tool(numbers: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of the supplied numeric values.

    Args:
        numbers (List[Union[int, float]]): A non-empty list of numeric inputs.

    Returns:
        float: The average (mean) of *numbers*.
    """
    return calculate_average(numbers)

# ---------------------------  Distraction tools  ----------------------------

@_make_tool
def get_fair_value_level_tool(contract_name: str, year: int) -> int:
    """Return the fair-value hierarchy level (1/2/3) for a contract-year.

    Args:
        contract_name (str): Name of the contract, e.g., "interest rate swaps".
        year (int): Fiscal year of interest.

    Returns:
        int: The hierarchy level (1, 2 or 3).
    """
    return get_fair_value_level(contract_name, year)


@_make_tool
def list_valuation_techniques_tool() -> List[str]:
    """List the distinct valuation techniques referenced in the dataset.

    Returns:
        List[str]: Technique names such as "income approach" or "market approach".
    """
    return list_valuation_techniques()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every available tool.

    Args:
        model_name (str, optional): Identifier of the OpenAI chat model to use.
            Defaults to "gpt-3.5-turbo-0613".
        api_key (str, optional): OpenAI API key. If omitted, the library falls
            back to the `OPENAI_API_KEY` environment variable.
        api_base (str, optional): Alternative base URL for OpenAI-compatible
            deployments.

    Returns:
        ToolCallingAgent: A configured agent ready for inference.
    """
    tool_objects = [
        list_contract_types_tool,
        lookup_contract_id_tool,
        list_metrics_for_contract_tool,
        fetch_balance_tool,
        get_balances_across_years_tool,
        calculate_average_tool,
        # Distractions below
        get_fair_value_level_tool,
        list_valuation_techniques_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,         # generous exploration budget
        verbosity_level=20,   # include tool traces in verbose log
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Run the agent with the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env-var fallback works too)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise the verbose payload in a JSON-friendly manner
    verbose_payload = {
        "final_answer": final_answer,
        # Convert message objects (which are not JSON-serialisable) to dicts if possible
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
