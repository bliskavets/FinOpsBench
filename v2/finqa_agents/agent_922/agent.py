import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years,
    find_year_id,
    list_period_codes,
    get_period_id,
    get_share_purchase_record,
    get_price_for_year_period,
    compute_average,
    get_expected_volatility,
    get_pension_expense,
)

###############################################################################
# smolagents requires well-formed Google-style docstrings whose **Args** /     #
# **Returns** sections cover every parameter and return value.  The wrappers   #
# below merely forward to the underlying implementation but have full         #
# docstrings so that a JSON schema can be generated.                          #
###############################################################################

@_make_tool
def list_years_tool() -> List[int]:
    """Return every calendar year present in the finance database.

    Returns:
        List[int]: A list of calendar years, ordered ascending.
    """
    return list_years()


@_make_tool
def find_year_id_tool(year: int) -> int:
    """Translate a calendar year to the database’s surrogate key.

    Args:
        year (int): The calendar year, e.g. ``2012``.

    Returns:
        int: The internal identifier used as a foreign-key in other tables.
    """
    return find_year_id(year)


@_make_tool
def list_period_codes_tool() -> List[Tuple[str, str]]:
    """List all purchase-period codes defined in the database.

    Returns:
        List[Tuple[str, str]]: A list of tuples ``(code, description)`` such as
        ``("H1", "First purchase period: Oct–Mar")``.
    """
    return list_period_codes()


@_make_tool
def get_period_id_tool(code: str) -> int:
    """Retrieve the primary-key of a purchase-period code.

    Args:
        code (str): The period code, e.g. ``"H1"`` or ``"H2"``.

    Returns:
        int: The internal identifier of the period.
    """
    return get_period_id(code)


@_make_tool
def get_share_purchase_record_tool(year_id: int, period_id: int) -> Dict[str, Any]:
    """Return the complete share-purchase record for a (year, period) pair.

    Args:
        year_id (int): Surrogate key from the ``years`` table.
        period_id (int): Surrogate key from the ``purchase_periods`` table.

    Returns:
        Dict[str, Any]: Dictionary containing columns ``id, year_id, period_id,
        price, volume_mn, source``.
    """
    return get_share_purchase_record(year_id, period_id)


@_make_tool
def get_price_for_year_period_tool(year_id: int, period_id: int) -> float:
    """Return only the share-purchase *price* for a (year, period) pair.

    Args:
        year_id (int): Surrogate key of the calendar year.
        period_id (int): Surrogate key of the purchase period.

    Returns:
        float: The per-share purchase price in USD.
    """
    return get_price_for_year_period(year_id, period_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values (List[float]): A non-empty list of numeric values.

    Returns:
        float: The arithmetic mean of the supplied numbers.
    """
    return compute_average(values)

###############################################################################
# Decoy / distraction tools – exposed but not required for the correct answer
###############################################################################

@_make_tool
def get_expected_volatility_tool(year: int) -> float:
    """Return the expected stock-price volatility for *year* (decoy).

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Expected volatility in percent (synthetic value).
    """
    return get_expected_volatility(year)


@_make_tool
def get_pension_expense_tool(year: int) -> float:
    """Return the company’s pension expense for *year* (decoy).

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Pension expense in millions of USD (synthetic value).
    """
    return get_pension_expense(year)

###############################################################################
# Helper to build a ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str, optional): OpenAI chat-model identifier.
        api_key (str, optional): OpenAI API key.  If ``None`` the library will
            fall back to the ``OPENAI_API_KEY`` environment variable.
        api_base (str, optional): Alternate API base URL for non-default
            OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: A ready-to-use agent instance wired to the tools
        defined above.
    """

    tool_objects = [
        # Core tools
        list_years_tool,
        find_year_id_tool,
        list_period_codes_tool,
        get_period_id_tool,
        get_share_purchase_record_tool,
        get_price_for_year_period_tool,
        compute_average_tool,
        # Decoys
        get_expected_volatility_tool,
        get_pension_expense_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,              # Reasonable upper bound
        verbosity_level=1,         # Keep stdout noise minimal
        return_full_result=True,   # So we can persist the entire trace
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM agent with the provided system prompt and capture outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent’s reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()