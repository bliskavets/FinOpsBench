import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency :  smolagents (OpenAI-compatible tool-calling wrapper)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the package is present in the eval image
    raise ImportError(
        "The 'smolagents' library is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions that interact with the augmented DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    find_company_ticker_by_partial_name,
    get_company_id_by_ticker,
    fetch_financial_fact,
    calculate_percentage,
    get_operating_expenses,
    list_available_facts,
    get_random_financial_fact,
)

###############################################################################
#                         Helper – docstring formatter                       #
###############################################################################
# smolagents is picky about Google-style "Args:" / "Returns:" sections.        #
# All wrappers therefore follow that convention to avoid JSON-schema errors.   #
###############################################################################

# ---------------------------------------------------------------------------
#                 Wrap each plain-python function in a Tool
# ---------------------------------------------------------------------------

@make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:  # type: ignore[type-arg]
    """Return metadata for every company stored in the database.

    Returns:
        list[dict]: Each dict contains the keys ``id``, ``ticker`` and ``name``.
    """
    return list_all_companies()


@make_tool
def find_company_ticker_by_partial_name_tool(partial_name: str) -> str:
    """Fuzzy-match a company's ticker symbol.

    Args:
        partial_name: Case-insensitive substring to look for in the company        
            name (e.g. "packaging").

    Returns:
        str: Matching ticker symbol (e.g. "PCA").
    """
    return find_company_ticker_by_partial_name(partial_name)


@make_tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Translate a public ticker into the internal numeric ``company_id``.

    Args:
        ticker: Public ticker symbol (e.g. "PCA").

    Returns:
        int: Internal primary-key identifier used inside the database.
    """
    return get_company_id_by_ticker(ticker)


@make_tool
def fetch_financial_fact_tool(company_id: int, year: int, fact: str) -> float:
    """Retrieve a single numeric fact for a given company and fiscal year.

    Args:
        company_id: Internal numeric id of the company.
        year: Fiscal year (e.g. 2002).
        fact: Name of the metric – e.g. ``"net_sales"`` or ``"ebit"``.

    Returns:
        float: Numeric value of the requested fact.
    """
    return fetch_financial_fact(company_id, year, fact)


@make_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute a percentage value and round it.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        precision: Number of decimal places to round to. Defaults to 2.

    Returns:
        float: Calculated percentage value.
    """
    return calculate_percentage(numerator, denominator, precision)

# ----------------------------  Distractor tools  ---------------------------

@make_tool
def get_operating_expenses_tool(company_id: int, year: int) -> float:
    """Return operating expenses (decoy – *not required* for the answer).

    Args:
        company_id: Internal company id.
        year: Fiscal year requested.

    Returns:
        float: Operating expenses value.
    """
    return get_operating_expenses(company_id, year)


@make_tool
def list_available_facts_tool(company_id: int, year: int) -> List[str]:
    """List all financial fact labels present for a company/year (noise).

    Args:
        company_id: Internal company id.
        year: Fiscal year.

    Returns:
        list[str]: Sorted list of fact names available for that entity/year pair.
    """
    return list_available_facts(company_id, year)


@make_tool
def get_random_financial_fact_tool(year: int) -> Dict[str, Any]:  # type: ignore[type-arg]
    """Return an arbitrary (ticker, fact, value) triple for the given year.

    Args:
        year: Fiscal year.

    Returns:
        dict: Dictionary containing ``ticker``, ``fact`` and ``value`` keys.
    """
    return get_random_financial_fact(year)

# Master list of tools exposed to the agent
TOOLS: List[Tool] = [
    list_all_companies_tool,
    find_company_ticker_by_partial_name_tool,
    get_company_id_by_ticker_tool,
    fetch_financial_fact_tool,
    calculate_percentage_tool,
    # Distractors below
    get_operating_expenses_tool,
    list_available_facts_tool,
    get_random_financial_fact_tool,
]

# ---------------------------------------------------------------------------
#                         Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore[name-defined]
    """Instantiate and return a ToolCallingAgent wired to our tool set.

    Args:
        model_name: Chat model name (e.g. "gpt-3.5-turbo-0613").
        api_key: LLM provider API key.
        api_base: Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,       # ample for this task
        verbosity_level=20, # include reasoning chain in verbose trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                               CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the operating-margin QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Override base URL for the LLM API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize the verbose trace (LLM messages & tool invocations)
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
