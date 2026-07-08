import argparse
import json
from pathlib import Path
from typing import List, Optional

# -------------------- smolagents runtime --------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env must have it
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it via  pip install smolagents  and try again."
    ) from exc

# -------------------- Domain-specific logic --------------------
# Re-export ONLY the public APIs defined in tools_augmented.py so that the LLM
# is forced to use those abstractions (and *not* raw SQL) to answer the task.
from tools_augmented import (
    list_expiration_years,
    fetch_contract_ids_by_year,
    get_contract_summary,
    list_term_types_for_contract,
    get_price_for_contract_and_term,
    aggregate_prices,
    get_random_mark_prices,
)

###############################################################################
# Thin wrappers that expose each Python function as an LLM-callable **Tool**.  
# The smolagents decorator `@tool` inspects the *docstring* to auto-generate   
# the JSON schema, therefore we MUST give every parameter an explicit          
# description inside an "Args:" (Google style) block.                         
###############################################################################


@_tool
def list_expiration_years_tool() -> List[int]:
    """Return the distinct expiration years for which derivative contracts
    exist in the internal database.

    Returns:
        List[int]: A list of four-digit integers representing expiration years.
    """
    return list_expiration_years()


@_tool
def fetch_contract_ids_by_year_tool(expiration_year: int) -> List[int]:
    """Retrieve the internal identifiers of all contracts that expire in the
    specified year.

    Args:
        expiration_year (int): The four-digit year (e.g. 2009).

    Returns:
        List[int]: A list of contract IDs that can be used with other tools.
    """
    return fetch_contract_ids_by_year(expiration_year)


@_tool
def get_contract_summary_tool(contract_id: int) -> dict:
    """Return a human-readable summary of a single contract.

    Args:
        contract_id (int): The identifier obtained from *fetch_contract_ids_by_year_tool*.

    Returns:
        dict: A dictionary with keys ``id``, ``option_type``, ``expiration_year``,
        ``volume_per_day``, and ``description``.
    """
    return get_contract_summary(contract_id)


@_tool
def list_term_types_for_contract_tool(contract_id: int) -> List[str]:
    """List all monetary *term_type* strings available for the given contract.

    Args:
        contract_id (int): Contract identifier.

    Returns:
        List[str]: Term types such as ``"average_exercise"`` or ``"fixed_swap_price"``.
    """
    return list_term_types_for_contract(contract_id)


@_tool
def get_price_for_contract_and_term_tool(contract_id: int, term_type: str) -> float:
    """Return the numerical price associated with (*contract_id*, *term_type*).

    Args:
        contract_id (int): Contract identifier.
        term_type (str): Monetary term type (case-insensitive),
            e.g. ``"average_exercise"``.

    Returns:
        float: The price expressed in USD per barrel.
    """
    return get_price_for_contract_and_term(contract_id, term_type)


@_tool
def aggregate_prices_tool(expiration_year: int, option_type: str, term_type: str) -> List[float]:
    """Convenience helper that returns *all* prices matching the provided
    filters.

    Args:
        expiration_year (int): Four-digit expiration year.
        option_type (str): Option type such as ``"put"`` or ``"call"``.
        term_type (str): Monetary term type, e.g. ``"average_exercise"``.

    Returns:
        List[float]: All prices (USD) satisfying the three filters.
    """
    return aggregate_prices(expiration_year, option_type, term_type)


@_tool
def get_random_mark_prices_tool(contract_id: int, n: int = 3) -> List[float]:
    """Return up to *n* historical mark prices for the specified contract.
    This is largely *irrelevant* for answering the user’s question and is
    provided as a potential distraction.

    Args:
        contract_id (int): Contract identifier.
        n (int, optional): Maximum number of marks to return. Defaults to 3.

    Returns:
        List[float]: Random historical mark prices (USD) for the contract.
    """
    return get_random_mark_prices(contract_id, n)


###############################################################################
# Helper to build a fully wired ToolCallingAgent instance                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent that is aware of
    every domain tool defined above.

    Args:
        model_name (str, optional): Identifier of the OpenAI chat model.
        api_key (str, optional): OpenAI API key. If omitted, smolagents will
            read the env var ``OPENAI_API_KEY``.
        api_base (str, optional): Custom API base URL (for Azure/OpenAI-proxy).

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """

    registry = [
        list_expiration_years_tool,
        fetch_contract_ids_by_year_tool,
        get_contract_summary_tool,
        list_term_types_for_contract_tool,
        get_price_for_contract_and_term_tool,
        aggregate_prices_tool,
        get_random_mark_prices_tool,  # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=registry,
        model=llm,
        max_steps=12,           # Enough to think but prevents infinite loops
        verbosity_level=1,      # Low noise; full trace saved separately
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs.
    The script writes two files:
        1. A plain-text file containing only the final answer ("yes" / "no").
        2. A JSON file with the agent’s internal message trace for debugging.
    """

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (overrides env var)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    # 3️⃣  Persist minimal answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose reasoning / trace for debugging purposes
    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
