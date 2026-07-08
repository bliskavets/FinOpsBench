import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_category_id,
    fetch_sensitivity_measure,
    compute_percentage,
    list_asset_categories,
    list_available_measures,
    describe_category,
    get_macro_factors,
)

# ---------------------------------------------------------------------------
# Wrappers – every Python callable must be decorated with @tool so that the
# LLM can call it.  smolagents requires that **each argument be documented**
# inside the docstring, otherwise JSON-schema generation fails.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_category_id_tool(name: str) -> int:  # noqa: D401
    """Get the numeric identifier for an asset-category.

    Args:
        name: The human-readable asset-category name (case-insensitive), e.g.
            "equity" or "total".

    Returns:
        The primary-key (integer) that represents the supplied category inside
        the database.
    """

    return resolve_category_id(name)


@_make_tool
def fetch_sensitivity_measure_tool(category_id: int, year: int, measure: str = "10pct") -> float:  # noqa: D401
    """Retrieve a sensitivity amount (in millions of USD).

    Args:
        category_id: Numeric identifier obtained from *resolve_category_id_tool*.
        year: Calendar year to query (e.g., 2013).
        measure: Risk-measure label; defaults to "10pct".

    Returns:
        The sensitivity amount expressed in millions of U.S. dollars.
    """

    return fetch_sensitivity_measure(category_id, year, measure)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> str:  # noqa: D401
    """Compute **part / whole** as a rounded percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.  Must not be zero.

    Returns:
        Percentage rounded to the nearest whole number with a trailing "%",
        e.g. "60%".
    """

    return compute_percentage(part, whole)


# ----------------------- Supplementary / exploratory tools ------------------


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """List all asset-category names available in the database.

    Returns:
        A list of category names in lower-case form.
    """

    return list_asset_categories()


@_make_tool
def list_available_measures_tool(category_id: int) -> List[str]:
    """List risk-measure labels present for a specific category.

    Args:
        category_id: Numeric identifier of the asset category.

    Returns:
        A list of risk-measure labels such as ["10pct", "var"].
    """

    return list_available_measures(category_id)


@_make_tool
def describe_category_tool(category_id: int) -> str:
    """Return the textual description for an asset category.

    Args:
        category_id: Numeric identifier of the asset category.

    Returns:
        A free-text description stored in the database for that category.
    """

    return describe_category(category_id)


@_make_tool
def get_macro_factors_tool(year: int) -> Dict[str, float]:
    """Retrieve macro-economic factors (decoy tool).

    Args:
        year: Calendar year.

    Returns:
        A dictionary containing keys ``gdp_growth``, ``inflation`` and
        ``unemployment``.
    """

    return get_macro_factors(year)


# ---------------------------------------------------------------------------
# Helper to assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        resolve_category_id_tool,
        fetch_sensitivity_measure_tool,
        compute_percentage_tool,
        list_asset_categories_tool,
        list_available_measures_tool,
        describe_category_tool,
        get_macro_factors_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include tool-call traces in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – matches the specification in the instructions
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (if any)")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-call history")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # smolagents returns an object with `.output` and `.messages`.  If it ever
    # returns a bare string we normalise into the same structure.
    if isinstance(result, str):
        final_answer = result.strip()
        messages_serialised = json.dumps([{"role": "assistant", "content": final_answer}])
    else:
        final_answer = str(result.output).strip()
        # Convert individual message objects to strings to ensure JSON serialisable
        messages_serialised = json.dumps([str(m) for m in result.messages])

    # 3️⃣  Persist results so the evaluation harness can pick them up
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(messages_serialised)


if __name__ == "__main__":
    main()
