import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator that exposes functions to the LLM
except ImportError as exc:  # pragma: no cover – evaluation environment will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_ticker,
    get_share_classes,
    list_quarters_for_year,
    get_quarterly_high_price,
    calculate_growth_rate,
    # ––– decoy helpers (keep them to enlarge the tool-space) –––
    get_quarterly_low_price,
    get_latest_close_price,
)

###############################################################################
# 1.  Wrap each function with @tool and provide Google-style docstrings
###############################################################################

@tool
def list_companies_tool() -> List[Dict[str, Any]]:
    """Return an exhaustive list of companies present in the database.

    Returns:
        List[Dict[str, Any]]: Each dict possesses the keys ``company_id``,
        ``ticker`` and ``name``.
    """
    return list_companies()


@tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Translate a public ticker symbol into the internal ``company_id``.

    Args:
        ticker (str): Stock-market ticker symbol, case-insensitive (e.g. "XYZ").

    Returns:
        int: The numeric ``company_id`` associated with *ticker*.
    """
    return get_company_id_by_ticker(ticker)


@tool
def get_share_classes_tool(company_id: int) -> List[Dict[str, Any]]:
    """Enumerate every share class belonging to a given company.

    Args:
        company_id (int): Identifier obtained via ``list_companies_tool`` or
            ``get_company_id_by_ticker_tool``.

    Returns:
        List[Dict[str, Any]]: Dictionaries with ``class_id`` and ``class_name``.
    """
    return get_share_classes(company_id)


@tool
def list_quarters_for_year_tool(company_id: int, class_id: int, year: int) -> List[str]:
    """List the quarter labels available for a (company, share class, year) tuple.

    Args:
        company_id (int): Company identifier.
        class_id (int): Share-class identifier.
        year (int): Calendar year (e.g. 2005).

    Returns:
        List[str]: Quarter labels such as "quarter ended september 30".
    """
    return list_quarters_for_year(company_id, class_id, year)


@tool
def get_quarterly_high_price_tool(
    company_id: int, class_id: int, year: int, quarter_label: str
) -> float:
    """Retrieve the *high* trading price for the specified quarterly row.

    Args:
        company_id (int): Company identifier.
        class_id (int): Share-class identifier.
        year (int): Calendar year of the quarter.
        quarter_label (str): Exact label produced by
            ``list_quarters_for_year_tool``.

    Returns:
        float: Highest recorded stock price for that quarter.
    """
    return get_quarterly_high_price(company_id, class_id, year, quarter_label)


@tool
def calculate_growth_rate_tool(initial_price: float, final_price: float) -> float:
    """Calculate the percentage growth from *initial_price* to *final_price*.

    Args:
        initial_price (float): Starting value.
        final_price (float): Ending value.

    Returns:
        float: Percentage growth (not formatted with a % sign).
    """
    return calculate_growth_rate(initial_price, final_price)

###############################################################################
# 2.  Decoy helpers – they are exposed to enlarge the search space
###############################################################################

@tool
def get_quarterly_low_price_tool(
    company_id: int, class_id: int, year: int, quarter_label: str
) -> float:
    """Return the *low* price for a quarter (primarily a distraction).

    Args:
        company_id (int): Company identifier.
        class_id (int): Share-class identifier.
        year (int): Calendar year.
        quarter_label (str): Quarter label.

    Returns:
        float: Lowest recorded price in that quarter.
    """
    return get_quarterly_low_price(company_id, class_id, year, quarter_label)


@tool
def get_latest_close_price_tool(company_id: int, class_id: int) -> float:
    """Return the most recent *close* price (decoy information).

    Args:
        company_id (int): Company identifier.
        class_id (int): Share-class identifier.

    Returns:
        float: Latest closing price for the share class.
    """
    return get_latest_close_price(company_id, class_id)

###############################################################################
# 3.  Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolset.

    Args:
        model_name (str): OpenAI chat-model name (e.g. "gpt-3.5-turbo-0613").
        api_key (str, optional): OpenAI API key (falls back to env var).
        api_base (str, optional): Alternative base URL for the OpenAI-compatible
            endpoint.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_suite = [
        list_companies_tool,
        get_company_id_by_ticker_tool,
        get_share_classes_tool,
        list_quarters_for_year_tool,
        get_quarterly_high_price_tool,
        calculate_growth_rate_tool,
        # decoys
        get_quarterly_low_price_tool,
        get_latest_close_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=model,
        max_steps=12,        # generous allowance for exploration
        verbosity_level=20,  # include reasoning in verbose payload
        return_full_result=True,
    )

###############################################################################
# 4.  Command-line interface
###############################################################################

def main() -> None:  # noqa: D401 – imperative voice is fine
    """Run the LLM agent using the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's **final** answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env var is set)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    # Serialise messages for debugging purposes
    message_dicts = []
    for msg in getattr(run_result, "messages", []):
        message_dicts.append(getattr(msg, "to_dict", lambda: str(msg))())

    verbose_payload = {
        "output": final_answer,
        "messages": message_dicts,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()