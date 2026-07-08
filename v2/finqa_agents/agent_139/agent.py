import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents (light-weight agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval harness will provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via\n"
        "pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    search_company_ids_by_name,
    list_reporting_periods,
    get_period_id,
    get_metric_value,
    calculate_shares_outstanding,
    get_basic_shares_outstanding,
    get_revenue,
    list_all_metric_codes,
    get_random_noise_fact,
)

################################################################################
#  smolagents requires well-formed docstrings with *argument descriptions* in  #
#  order to auto-generate the JSON schema passed to the model.  The wrappers    #
#  below therefore include Args/Returns sections for every parameter.           #
################################################################################

@make_tool
def find_company_id_by_ticker_tool(ticker: str) -> int:
    """Return the internal company-id for a given stock-ticker.

    Args:
        ticker: The company’s stock ticker symbol (case-insensitive), e.g. "RSG".

    Returns:
        The primary-key integer used inside the database for this company.
    """
    return find_company_id_by_ticker(ticker)


@make_tool
def search_company_ids_by_name_tool(substring: str) -> List[int]:
    """Fuzzy search for company-ids containing *substring* in their legal name.

    Args:
        substring: Portion of the company name to search for (case-insensitive).

    Returns:
        A list of integer company-ids whose names contain the substring.  List
        may be empty if nothing matches.
    """
    return search_company_ids_by_name(substring)


@make_tool
def list_reporting_periods_tool(company_id: int) -> List[str]:
    """List human-readable period names for a company.

    Args:
        company_id: Internal id obtained from *find_company_id_by_ticker* or
                     *search_company_ids_by_name*.

    Returns:
        An unsorted list of period labels such as "FY2008", "FY2007".
    """
    return list_reporting_periods(company_id)


@make_tool
def get_period_id_tool(company_id: int, fiscal_year: int) -> int:
    """Resolve the database id for the full fiscal-year reporting period.

    Args:
        company_id: Internal company identifier.
        fiscal_year: Calendar year corresponding to the fiscal period (e.g., 2008).

    Returns:
        The primary-key of the *reporting_periods* row (integer).
    """
    return get_period_id(company_id, fiscal_year)


@make_tool
def get_metric_value_tool(period_id: int, metric_code: str) -> float:
    """Fetch a numeric fact for a given reporting period and metric code.

    Args:
        period_id: Foreign-key referencing *reporting_periods.id*.
        metric_code: Code string such as "basic_earnings_per_share".

    Returns:
        The requested value as a float.
    """
    return get_metric_value(period_id, metric_code)


@make_tool
def calculate_shares_outstanding_tool(income_millions: float, basic_eps: float) -> float:
    """Compute weighted-average *basic* shares outstanding (in millions).

    Args:
        income_millions: Income from continuing ops available to common shareholders (MM USD).
        basic_eps: Basic earnings-per-share (USD/share).

    Returns:
        Shares outstanding expressed in millions, rounded to one decimal place.
    """
    return calculate_shares_outstanding(income_millions, basic_eps)


@make_tool
def get_basic_shares_outstanding_tool(company_ticker: str, fiscal_year: int) -> float:
    """High-level helper that returns basic shares outstanding in one hop.

    Args:
        company_ticker: Ticker symbol, e.g. "RSG".
        fiscal_year: Year, e.g. 2008.

    Returns:
        Weighted-average basic shares outstanding (millions, 1-dp).
    """
    return get_basic_shares_outstanding(company_ticker, fiscal_year)

# ------------- Distractor tools (not required for the optimal plan) ----------

@make_tool
def get_revenue_tool(company_ticker: str, fiscal_year: int) -> float:
    """Return *revenue* for the given company / year.

    This is a legitimate but irrelevant datapoint for the target question.

    Args:
        company_ticker: Company stock symbol.
        fiscal_year: Year of interest.

    Returns:
        Revenue in millions of USD.
    """
    return get_revenue(company_ticker, fiscal_year)


@make_tool
def list_all_metric_codes_tool() -> List[str]:
    """Return every metric code present in the database.

    Returns:
        A list of all metric code strings (high-entropy helper).
    """
    return list_all_metric_codes()


@make_tool
def get_random_noise_fact_tool() -> Tuple[str, float]:
    """Return a random (metric_code, value) pair from the database.

    Provided solely as a distraction / for debugging.

    Returns:
        A tuple where element-0 is the metric code (str) and element-1 is the
        numeric value (float).
    """
    return get_random_noise_fact()

# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired to the wrappers above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate the LLM + tool-calling agent.

    Args:
        model_name: OpenAI model id.
        api_key: OpenAI API key (if needed).
        api_base: Alternative base URL for OpenAI-compatible endpoints.

    Returns:
        Configured *ToolCallingAgent* ready for `.run(system_prompt)`.
    """

    tools = [
        find_company_id_by_ticker_tool,
        search_company_ids_by_name_tool,
        list_reporting_periods_tool,
        get_period_id_tool,
        get_metric_value_tool,
        calculate_shares_outstanding_tool,
        get_basic_shares_outstanding_tool,
        # distractors
        get_revenue_tool,
        list_all_metric_codes_tool,
        get_random_noise_fact_tool,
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
# Utility – serialise ChatMessage objects to make them JSON-friendly
# ---------------------------------------------------------------------------

def _serialise_messages(messages):
    serialised = []
    for m in messages:
        # ChatMessage is a pydantic model that supports .dict()
        try:
            serialised.append(m.dict())  # type: ignore[attr-defined]
        except AttributeError:  # fall back to string representation
            serialised.append(str(m))
    return serialised

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
