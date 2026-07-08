import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – present in eval container
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helpers pulled from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: F401  – imported for side-effect/use in wrappers below
    list_all_category_names,
    list_aliases_for_category,
    resolve_category_alias,
    list_available_period_labels,
    get_commitment_amount,
    get_total_commitment_for_category,
    compute_period_percentage,
    get_fx_rate_for_year,  # deliberate distractor
)

# ---------------------------------------------------------------------------
# Wrap the plain Python helpers above into *smolagents* Tool objects
# ---------------------------------------------------------------------------

@_tool
def list_all_category_names_tool() -> List[str]:
    """Return every canonical payment-commitment category stored in the DB."""
    return list_all_category_names()


@_tool
def list_aliases_for_category_tool(category_name: str) -> List[str]:
    """Obtain all recorded textual aliases for a given category.

    Args:
        category_name: The canonical payment-commitment category name for which
            to list aliases.

    Returns:
        A list of alias strings associated with *category_name*.
    """
    return list_aliases_for_category(category_name)


@_tool
def resolve_category_alias_tool(alias: str) -> str:
    """Resolve any alias (or canonical name itself) to the canonical category.

    Args:
        alias: A textual alias or canonical category name.

    Returns:
        The canonical category name that *alias* maps to.
    """
    return resolve_category_alias(alias)


@_tool
def list_available_period_labels_tool() -> List[str]:
    """List the time-period labels recognised by the commitments database."""
    return list_available_period_labels()


@_tool
def get_commitment_amount_tool(category_or_alias: str, period_label: str) -> float:
    """Fetch the numeric commitment amount (in millions of USD).

    Args:
        category_or_alias: Canonical category name or any recognised alias.
        period_label: A period label such as "2019" or "total".

    Returns:
        The commitment amount for *(category_or_alias, period_label)* measured
        in millions of U.S. dollars.
    """
    return get_commitment_amount(category_or_alias, period_label)


@_tool
def get_total_commitment_for_category_tool(category_or_alias: str) -> float:
    """Convenience wrapper that returns the *total* line for a category.

    Args:
        category_or_alias: Canonical category name or any recognised alias.

    Returns:
        Total commitment amount (in millions of USD) for the category.
    """
    return get_total_commitment_for_category(category_or_alias)


@_tool
def compute_period_percentage_tool(
    category_or_alias: str,
    numerator_period: str,
    denominator_period: str = "total",
    round_to: int = 2,
) -> float:
    """Compute (numerator_period ÷ denominator_period) × 100 for a category.

    Args:
        category_or_alias: Canonical name or alias of the category.
        numerator_period: Period label used as the numerator (e.g., "2019").
        denominator_period: Period label used as the denominator. Defaults to
            "total".
        round_to: Number of decimal places to round the result to. Defaults to 2.

    Returns:
        The calculated percentage rounded to *round_to* decimal places.
    """
    return compute_period_percentage(category_or_alias, numerator_period, denominator_period, round_to)


# Distractor ------------------------------------------------------------------
@_tool
def get_fx_rate_for_year_tool(currency: str, year: int) -> float:
    """Retrieve a historical FX rate (irrelevant to the main task).

    Args:
        currency: ISO currency code (e.g., "EUR").
        year: Calendar year (e.g., 2020).

    Returns:
        The FX rate stored in the database for *currency* in *year*.
    """
    return get_fx_rate_for_year(currency, year)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_category_names_tool,
        list_aliases_for_category_tool,
        resolve_category_alias_tool,
        list_available_period_labels_tool,
        get_commitment_amount_tool,
        get_total_commitment_for_category_tool,
        compute_period_percentage_tool,
        get_fx_rate_for_year_tool,  # intentional distractor
    ]

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM-based agent and persist its answer & reasoning."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON with full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
