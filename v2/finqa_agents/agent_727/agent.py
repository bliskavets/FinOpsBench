import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required but not installed. Install it with\n"
        "pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_expenditure_buckets,
    list_capex_categories_by_bucket,
    get_capex_amount_raw,
    get_capex_amount_usd,
    get_fx_rate,
    get_random_noise_category,
)

###############################################################################
# smolagents TOOL WRAPPERS                                                    #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of every fiscal year present in the dataset.

    Returns:
        List[int]: Sorted list of four-digit fiscal years (e.g., [1999, 2000, 2001]).
    """
    return list_available_years()


@_make_tool
def list_expenditure_buckets_tool() -> List[str]:
    """Return the distinct high-level *bucket* labels assigned to expenditure categories.

    Returns:
        List[str]: Bucket labels such as ``["capital", "operational"]``.
    """
    return list_expenditure_buckets()


@_make_tool
def list_capex_categories_by_bucket_tool(year: int, bucket: str) -> List[str]:
    """List CAPEX category names that belong to *bucket* and have a record for *year*.

    Args:
        year (int): Four-digit fiscal year (e.g., 2002).
        bucket (str): Bucket label such as ``"capital"``.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """
    return list_capex_categories_by_bucket(year, bucket)


@_make_tool
def get_capex_amount_raw_tool(year: int, category_name: str) -> Tuple[int, str]:
    """Return the stored amount and its currency exactly as kept in the DB.

    Args:
        year (int): Fiscal year (e.g., 2002).
        category_name (str): Category label (case-insensitive).

    Returns:
        Tuple[int, str]: ``(amount_in_thousands, currency_code)``.
    """
    return get_capex_amount_raw(year, category_name)


@_make_tool
def get_capex_amount_usd_tool(year: int, category_name: str) -> int:
    """Return the CAPEX amount for *category_name* in *year* converted to thousands of USD.

    Args:
        year (int): Fiscal year (e.g., 2002).
        category_name (str): Category label (case-insensitive).

    Returns:
        int: Amount in *thousands of USD* after currency conversion if needed.
    """
    return get_capex_amount_usd(year, category_name)


@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> float:
    """Fetch the FX rate (currency → USD) for the selected year.

    Args:
        year (int): Fiscal year (e.g., 2002).
        currency (str): Three-letter ISO currency code (e.g., ``"EUR"``).

    Returns:
        float: FX rate to USD for the provided inputs.
    """
    return get_fx_rate(year, currency)


@_make_tool
def get_random_noise_category_tool(year: int) -> str:
    """Return a random expenditure category for *year* that is NOT one of the four core categories.

    Args:
        year (int): Fiscal year (e.g., 2002).

    Returns:
        str: A random category name – purely for distraction / exploration.
    """
    return get_random_noise_category(year)


# A list with every exported Tool wrapper – will be passed to the agent
ALL_TOOLS: List[Tool] = [
    list_available_years_tool,
    list_expenditure_buckets_tool,
    list_capex_categories_by_bucket_tool,
    get_capex_amount_raw_tool,
    get_capex_amount_usd_tool,
    get_fx_rate_tool,
    get_random_noise_category_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the agent object
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the full toolset.

    Args:
        model_name (str): Chat-model identifier understood by *smolagents*.
        api_key (Optional[str]): Provider API key (if required).
        api_base (Optional[str]): Alternate base URL (useful for Azure/OpenAI-compatible back-ends).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity for easier debugging
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent with the supplied prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()