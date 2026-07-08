import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _wrap
except ImportError as exc:  # pragma: no cover – evaluation environment must provide it
    raise ImportError(
        "The 'smolagents' package is required but is not installed in the current "
        "environment.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_known_asset_aliases,
    canonical_asset_name,
    asset_id_from_name,
    year_end_period_id,
    fetch_reported_amount,
    compute_difference,
    format_financial_delta,
    quarterly_average_amount,  # distractor
)

###############################################################################
# Wrapper layer – expose each helper as a *tool* that the LLM may invoke.     #
###############################################################################


@_wrap
def list_all_known_asset_aliases_tool() -> List[str]:
    """Return every alias stored for any asset name.

    Returns:
        List[str]: A sorted list of aliases.
    """
    return list_all_known_asset_aliases()


@_wrap
def canonical_asset_name_tool(alias_or_name: str) -> str:
    """Resolve an alias to its canonical asset name.

    Args:
        alias_or_name (str): Either an alias *or* the canonical asset name.

    Returns:
        str: The canonical asset name corresponding to the input.
    """
    return canonical_asset_name(alias_or_name)


@_wrap
def asset_id_from_name_tool(canonical_name: str) -> int:
    """Retrieve the internal asset identifier for a canonical asset name.

    Args:
        canonical_name (str): The canonical asset name (e.g., "cash").

    Returns:
        int: The asset_id used as a foreign-key in the database.
    """
    return asset_id_from_name(canonical_name)


@_wrap
def year_end_period_id_tool(fiscal_year: int) -> int:
    """Get the period_id corresponding to 31-December of a fiscal year.

    Args:
        fiscal_year (int): The year (e.g., 2008).

    Returns:
        int: The period_id for the year-end reporting period.
    """
    return year_end_period_id(fiscal_year)


@_wrap
def fetch_reported_amount_tool(canonical_asset_name_: str, period_id: int) -> float:
    """Fetch the reported amount (in billions) for an asset and period.

    Args:
        canonical_asset_name_ (str): The canonical asset name.
        period_id (int): The identifier of the reporting period.

    Returns:
        float: The disclosed amount in billions of dollars.
    """
    return fetch_reported_amount(canonical_asset_name_, period_id)


@_wrap
def compute_difference_tool(later_amount: float, earlier_amount: float) -> float:
    """Compute (later − earlier) between two numeric amounts.

    Args:
        later_amount (float): The later (more recent) value.
        earlier_amount (float): The earlier value to subtract.

    Returns:
        float: The difference, rounded to one decimal place.
    """
    return compute_difference(later_amount, earlier_amount)


@_wrap
def format_financial_delta_tool(value: float) -> str:
    """Format a numeric delta per the disclosure convention.

    Args:
        value (float): A numeric change (e.g., -0.1).

    Returns:
        str: The formatted representation (e.g., "-.1").
    """
    return format_financial_delta(value)


# --------------------------- Distractor tool ---------------------------------
@_wrap
def quarterly_average_amount_tool(alias_or_name: str, fiscal_year: int) -> float:
    """Return the average of interim-quarter amounts for an asset.

    Args:
        alias_or_name (str): An alias or canonical asset name.
        fiscal_year (int): Fiscal year of interest (e.g., 2008).

    Returns:
        float: Average of March, June, and September quarter amounts.
    """
    return quarterly_average_amount(alias_or_name, fiscal_year)


###############################################################################
# Build a ToolCallingAgent wired to the above tools                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return the ToolCallingAgent.

    Args:
        model_name (str, optional): Chat model id (OpenAI-style). Defaults to "gpt-3.5-turbo-0613".
        api_key (str, optional): OpenAI API key. May also be supplied via env var.
        api_base (str, optional): Custom base URL for the OpenAI API.

    Returns:
        ToolCallingAgent: The configured agent ready for execution.
    """

    tools = [
        list_all_known_asset_aliases_tool,
        canonical_asset_name_tool,
        asset_id_from_name_tool,
        year_end_period_id_tool,
        fetch_reported_amount_tool,
        compute_difference_tool,
        format_financial_delta_tool,
        quarterly_average_amount_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:
    """CLI entry-point used by the evaluation harness."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path where the agent's reasoning & tool-call trace (JSON) will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model id for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or set via env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL override")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt supplied by the evaluation harness
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist the answer (plain) and an expanded verbose payload
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
