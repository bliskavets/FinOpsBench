import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_instruments_by_rate,
    get_instrument_ids_by_maturity_year,
    get_description,
    get_principal_amount,
    sum_principal_amounts,
    calculate_ratio,
    list_all_maturities,
    get_total_principal_by_rate,
)

###############################################################################
# Every helper is wrapped with smolagents' @tool decorator.  The decorator
# requires the docstring to explicitly document **all** parameters so that a
# JSON schema for tool-calling can be generated.  We therefore follow the
# Google-style "Args:" section for every wrapper.
###############################################################################


@_make_tool
def list_instruments_by_rate_tool(rate_type: str) -> List[Tuple[int, str]]:
    """Return ``(instrument_id, description)`` pairs for a given rate type.

    Args:
        rate_type: The rate type to filter by (e.g. "Floating", "Fixed").

    Returns:
        A list of tuples where each tuple contains the instrument ID and its
        human-readable description.
    """
    return list_instruments_by_rate(rate_type)


@_make_tool
def get_instrument_ids_by_maturity_year_tool(
    year: int, rate_type: Optional[str] = None
) -> List[int]:
    """Retrieve instrument IDs that mature in *year*.

    Args:
        year: Four-digit calendar year of maturity (e.g. 2015).
        rate_type: Optional rate-type filter (e.g. "Floating").  If omitted
            instruments of *all* rate types are returned.

    Returns:
        A list of instrument IDs that satisfy the filter criteria.
    """
    return get_instrument_ids_by_maturity_year(year, rate_type)


@_make_tool
def get_description_tool(instrument_id: int) -> str:
    """Return description for a specific debt instrument.

    Args:
        instrument_id: Primary-key identifier of the instrument.

    Returns:
        The human-readable description stored in the database.
    """
    return get_description(instrument_id)


@_make_tool
def get_principal_amount_tool(instrument_id: int) -> float:
    """Return the principal amount (in millions USD) for *instrument_id*.

    Args:
        instrument_id: Primary-key identifier of the instrument.

    Returns:
        The principal amount expressed in millions of U.S. dollars.
    """
    return get_principal_amount(instrument_id)


@_make_tool
def sum_principal_amounts_tool(instrument_ids: List[int]) -> float:
    """Sum principals for multiple instruments.

    Args:
        instrument_ids: List of instrument IDs whose principal amounts will be
            aggregated.

    Returns:
        The cumulative principal amount (in millions USD).
    """
    return sum_principal_amounts(instrument_ids)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute a ratio and round it.

    Args:
        numerator: The dividend of the ratio calculation.
        denominator: The divisor of the ratio calculation.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        The rounded ratio *numerator ÷ denominator*.
    """
    return calculate_ratio(numerator, denominator, decimals)

# ------------------------------- extras ------------------------------------


@_make_tool
def list_all_maturities_tool() -> List[str]:
    """Return all distinct maturity years present in the database.

    Returns:
        A list of four-digit year strings (e.g. ["2015", "2016"]).
    """
    return list_all_maturities()


@_make_tool
def get_total_principal_by_rate_tool(rate_type: str) -> float:
    """Aggregate principal by rate type.

    Args:
        rate_type: Rate classification such as "Floating" or "Fixed".

    Returns:
        Total principal amount (in millions USD) for the specified rate type.
    """
    return get_total_principal_by_rate(rate_type)


# ---------------------------------------------------------------------------
# Helper for constructing the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* for inference.

    Args:
        model_name: HuggingFace/OpenAI chat model ID (e.g. "gpt-3.5-turbo-0613").
        api_key: Optional API key for the model provider.
        api_base: Optional alternative base URL for the API.

    Returns:
        An initialised ToolCallingAgent ready to process prompts.
    """

    tool_objects = [
        list_instruments_by_rate_tool,
        get_instrument_ids_by_maturity_year_tool,
        get_description_tool,
        get_principal_amount_tool,
        sum_principal_amounts_tool,
        calculate_ratio_tool,
        list_all_maturities_tool,
        get_total_principal_by_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # silence unless debugging is needed
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the debt-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()
    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
