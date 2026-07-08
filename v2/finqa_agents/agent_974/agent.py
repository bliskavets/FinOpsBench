import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency — smolagents (must be available in the eval runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # noqa: F401 (re-exported)
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required to run the agent.\n"
        "Install it with  pip install smolagents  and retry."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool layer (augmented version)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_currencies,
    get_currency_id,
    get_impact_for_currency_year,
    list_years_with_data_for_currency,
    get_yearly_total_impact,
    get_revenue_exposure_currencies,
    get_usd_fx_rate,
)

###############################################################################
# 🛠  Wrap each helper in @tool so the LLM can invoke it via smolagents        
###############################################################################


@tool
def list_all_currencies_tool() -> List[tuple]:
    """Return every currency stored in the warehouse.

    Returns:
        A list of tuples ``(id, code, name)`` sorted by currency code.
    """

    return list_all_currencies()


@tool
def get_currency_id_tool(code: str) -> int:
    """Translate a 3-letter ISO *code* to the internal numeric id.

    Args:
        code: Three-letter currency code, e.g. ``"EUR"``.

    Returns:
        The integer id that represents this currency in the database.
    """

    return get_currency_id(code)


@tool
def get_impact_for_currency_year_tool(code: str, year: int) -> int:
    """Return the impact figure (millions USD) for (*code*, *year*).

    Args:
        code: Three-letter currency code (e.g. ``"GBP"``).
        year: Fiscal year (e.g. ``2015``).

    Returns:
        Impact expressed in millions of USD for the given currency/year.
    """

    return get_impact_for_currency_year(code, year)


@tool
def list_years_with_data_for_currency_tool(code: str) -> List[int]:
    """Enumerate years that have impact data for the given currency *code*.

    Args:
        code: Three-letter currency code.

    Returns:
        Sorted list of years that contain impact data for that currency.
    """

    return list_years_with_data_for_currency(code)


@tool
def get_yearly_total_impact_tool(year: int) -> int:
    """Return the pre-aggregated *total impact* for all currencies in *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Total impact (millions USD) covering **all** currencies for that year.
    """

    return get_yearly_total_impact(year)


@tool
def get_revenue_exposure_currencies_tool() -> List[str]:
    """Return the list of currencies called out in the disclosure narrative.

    These are the currency codes normally included when computing the
    total-impact KPI.

    Returns:
        List of three-letter currency codes (e.g. ``["BRL", "EUR", ...]``).
    """

    return get_revenue_exposure_currencies()


@tool
def get_usd_fx_rate_tool(code: str, iso_date: str) -> float:
    """Retrieve the historical USD FX rate for a currency on *iso_date*.

    Args:
        code: Three-letter currency code (e.g. ``"JPY"``).
        iso_date: Calendar date in ISO format ``YYYY-MM-DD``.

    Returns:
        USD exchange rate (float).  This tool is *not* required for the core
        task but is available to simulate a realistic environment.
    """

    return get_usd_fx_rate(code, iso_date)


# Collect the tool objects in one list so we can wire them easily.
TOOLS = [
    list_all_currencies_tool,
    get_currency_id_tool,
    get_impact_for_currency_year_tool,
    list_years_with_data_for_currency_tool,
    get_yearly_total_impact_tool,
    get_revenue_exposure_currencies_tool,
    get_usd_fx_rate_tool,
]

###############################################################################
# Helper — build the ToolCallingAgent                                         
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Chat-model identifier understood by smolagents/OpenAI.
        api_key:    API key for the model provider (may be ``None``).
        api_base:   Optional custom base URL for OpenAI-compatible endpoints.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:  # noqa: D401 – simple runner
    parser = argparse.ArgumentParser(description="Run the financial QA agent on the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # `result.output` can be str or int.  Convert safely to string.
    if isinstance(result.output, str):
        final_answer = result.output.strip()
    else:
        final_answer = str(result.output)

    # 3️⃣  Serialise the full message trace (may contain non-JSON objects)
    serialisable_messages: List[Any] = []
    try:
        for m in result.messages:
            if hasattr(m, "model_dump"):
                serialisable_messages.append(m.model_dump())
            elif hasattr(m, "__dict__"):
                serialisable_messages.append(m.__dict__)
            else:
                serialisable_messages.append(str(m))
    except Exception:  # pragma: no cover – make sure serialisation never fails
        serialisable_messages = [str(m) for m in getattr(result, "messages", [])]

    verbose_payload = {
        "final_answer": final_answer,
        "messages": serialisable_messages,
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
