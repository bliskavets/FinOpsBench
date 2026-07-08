import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.models import OpenAIModel

try:
    # Core smolagents classes
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_ticker,
    list_share_classes,
    get_dividend_policies_for_share_class,
    get_annual_dividend_for_year,
    calculate_quarterly_dividend,
    list_policies_time_range,
    average_annual_dividend,
)

###############################################################################
# Wrapper functions – every one is decorated with `@make_tool`
# IMPORTANT:  smolagents parses the Google-style "Args:/Returns:" sections in
#             docstrings to auto-generate JSON schemas, so we must provide them.
###############################################################################

@make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the synthetic finance database.

    Returns:
        A list of company names contained in the dataset.
    """
    return list_companies()


@make_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Get the stock-ticker symbol for a company.

    Args:
        company_name: The exact (or case-insensitive) name of the company.

    Returns:
        The ticker symbol, e.g. "CE" for Celanese.
    """
    return get_company_ticker(company_name)


@make_tool
def list_share_classes_tool(company_name: str, only_active: bool = False) -> List[str]:
    """List every share-class name belonging to the specified company.

    Args:
        company_name: The company whose share classes should be listed.
        only_active: If ``True``, inactive classes (is_active = 0) are filtered out.

    Returns:
        A list of share-class names.
    """
    return list_share_classes(company_name, only_active=only_active)


@make_tool
def get_dividend_policies_for_share_class_tool(company_name: str, share_class: str) -> List[Dict[str, Any]]:
    """Retrieve every dividend-policy record for a given share class.

    Args:
        company_name: Company name (case-insensitive).
        share_class:  Share-class name (exact or case-insensitive).

    Returns:
        A list of dictionaries, each with the keys ``start_year``, ``end_year``
        and ``annual_dividend_millions``.
    """
    return get_dividend_policies_for_share_class(company_name, share_class)


@make_tool
def get_annual_dividend_for_year_tool(company_name: str, share_class: str, year: int) -> float:
    """Return the *annual* cash dividend (in millions) applicable to a year.

    Args:
        company_name: Company name (e.g. "Celanese").
        share_class:  Specific share-class name (e.g. "Series A Common Stock").
        year:         Calendar year for which the dividend amount is required.

    Returns:
        The annual dividend in millions of USD for the supplied year.
    """
    return get_annual_dividend_for_year(company_name, share_class, year)


@make_tool
def calculate_quarterly_dividend_tool(annual_dividend_millions: float) -> float:
    """Convert an annual dividend to a per-quarter figure.

    Args:
        annual_dividend_millions: Dividend amount expressed on an *annual* basis
            (millions of USD).

    Returns:
        The corresponding *per-quarter* dividend in millions of USD.
    """
    return calculate_quarterly_dividend(annual_dividend_millions)


@make_tool
def list_policies_time_range_tool(company_name: str, share_class: str) -> List[tuple]:
    """Return just the (start_year, end_year) spans for dividend policies.

    Args:
        company_name: Company name.
        share_class:  Share-class name.

    Returns:
        A list of 2-tuples ``(start_year, end_year)``.
    """
    return list_policies_time_range(company_name, share_class)


@make_tool
def average_annual_dividend_tool(company_name: str, share_class: str) -> Optional[float]:
    """Compute the average annual dividend across all recorded policies.

    Args:
        company_name: Company name.
        share_class:  Share-class name.

    Returns:
        The arithmetic mean of the ``annual_dividend_millions`` values, or
        ``None`` if the share class has no policies.
    """
    return average_annual_dividend(company_name, share_class)


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired to the above wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` with our tools.

    Args:
        model_name: OpenAI (or API-compatible) chat-model identifier.
        api_key:    API key for the selected provider.
        api_base:   Optional custom base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """
    tool_objects = [
        list_companies_tool,
        get_company_ticker_tool,
        list_share_classes_tool,
        get_dividend_policies_for_share_class_tool,
        get_annual_dividend_for_year_tool,
        calculate_quarterly_dividend_tool,
        list_policies_time_range_tool,
        average_annual_dividend_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the dividend-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will store the full reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name used via smolagents.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg)  # type: ignore[attr-defined]
            for msg in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
