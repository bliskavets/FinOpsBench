import argparse
import json
from pathlib import Path
from typing import List, Optional

# ──────────────────────────────────────────────────────────────────────────────
#  External dependency – smolagents
# ──────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – eval env must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ──────────────────────────────────────────────────────────────────────────────
#  Domain-specific functions (imported from our augmented toolset)
# ──────────────────────────────────────────────────────────────────────────────
from tools_augmented import (
    list_commitment_categories,
    list_years_for_category,
    get_commitment_amount_millions,
    get_total_letters_and_surety_millions,
    get_aggregate_guarantees_millions,
    convert_millions_to_dollars,
    list_decoy_categories,
    get_decoy_total_millions,
)

# ============================================================================
#                               TOOL WRAPPERS
# ============================================================================
# NOTE: The *smolagents* library derives a JSON schema from the docstring of
#       each tool-wrapper.  Therefore EVERY argument that appears in the
#       function signature **must** have a description in the docstring –
#       otherwise an exception is thrown at import-time.  The previous version
#       of this file missed such a description for `year` in one wrapper which
#       caused a DocstringParsingException.  This has been fixed below.
# ----------------------------------------------------------------------------


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return every commitment category present in the synthetic database.

    Returns:
        A list of commitment-category names (e.g. ``["letters_of_credit", ...]``).
    """
    return list_commitment_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """Return fiscal years that contain an amount for the supplied category.

    Args:
        category_name: Commitment-category name (for example ``"letters_of_credit"``).

    Returns:
        Sorted list of fiscal years for which *category_name* has data.
    """
    return list_years_for_category(category_name)


@_make_tool
def get_commitment_amount_millions_tool(year: int, category_name: str) -> Optional[float]:
    """Retrieve the amount (in millions USD) for *category_name* in *year*.

    Args:
        year: Fiscal year (e.g. ``2011``).
        category_name: Commitment category whose amount is requested.

    Returns:
        Amount expressed in millions of USD, or ``None`` if no record exists.
    """
    return get_commitment_amount_millions(year, category_name)


@_make_tool
def get_total_letters_and_surety_millions_tool(year: int) -> Optional[float]:
    """Return letters-of-credit + surety-bonds for *year* (millions USD).

    Args:
        year: Fiscal year of interest.

    Returns:
        Combined amount (in millions) or ``None`` if either component is missing.
    """
    return get_total_letters_and_surety_millions(year)


@_make_tool
def get_aggregate_guarantees_millions_tool(year: int) -> Optional[float]:
    """Return domestic + international guarantees for *year* (millions USD).

    Args:
        year: Fiscal year for which the aggregated guarantees are requested.

    Returns:
        Sum of domestic and international guarantees (millions USD) or ``None``
        if data for one of the components is missing.
    """
    return get_aggregate_guarantees_millions(year)


@_make_tool
def convert_millions_to_dollars_tool(amount_millions: float) -> float:
    """Convert *amount_millions* into ordinary dollars.

    Args:
        amount_millions: Amount expressed in millions of USD.

    Returns:
        The same amount expressed in whole dollars (``amount_millions * 1_000_000``).
    """
    return convert_millions_to_dollars(amount_millions)


# ─── Decoy helpers – not required for optimal path ───────────────────────────


@_make_tool
def list_decoy_categories_tool() -> List[str]:
    """Return categories that are not relevant to the main question.

    Returns:
        A list of decoy commitment-category names.
    """
    return list_decoy_categories()


@_make_tool
def get_decoy_total_millions_tool(year: int) -> Optional[float]:
    """Return the combined *decoy*-category amount (millions USD) for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Total of decoy categories (millions USD) or ``None`` if any component
        is missing for that year.
    """
    return get_decoy_total_millions(year)


# ============================================================================
#                        AGENT CONSTRUCTION HELPER
# ============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the wrappers above.

    Args:
        model_name: Identifier of the chat model to use (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (may be ``None`` if environment variable is used).
        api_base: Optional custom base URL for an OpenAI-compatible endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tools = [
        list_commitment_categories_tool,
        list_years_for_category_tool,
        get_commitment_amount_millions_tool,
        get_total_letters_and_surety_millions_tool,
        get_aggregate_guarantees_millions_tool,
        convert_millions_to_dollars_tool,
        # Decoys
        list_decoy_categories_tool,
        get_decoy_total_millions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        return_full_result=True,
        verbosity_level=20,
    )


# ============================================================================
#                                CLI ENTRY-POINT
# ============================================================================

def main() -> None:  # noqa: D401 – simple imperative description is fine
    """Run the LLM agent on the given system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – be robust to non-string results
    final_answer_str = str(result.output).strip()
    Path(args.output).write_text(final_answer_str, encoding="utf-8")

    verbose_payload = {
        "output": final_answer_str,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()