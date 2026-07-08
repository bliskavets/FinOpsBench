import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party: smolagents – LLM + tool-calling framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation env expected to have the lib
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (real implementations live in tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_asset_id,
    get_useful_life_years,
    compute_yearly_amortization_rate,
    format_rate_as_percentage,
    list_asset_ids_by_category,
    get_asset_name,
    list_assets_with_useful_life_between,
    get_random_financial_ratio,
)

###############################################################################
# 1️⃣  Wrap raw Python callables into smolagents.Tool objects                  #
###############################################################################

@_tool
def get_asset_id_tool(asset_name: str) -> int:
    """Return the internal database identifier of a given asset.

    Args:
        asset_name: Plain-English name of the asset (case-insensitive),
            e.g. "trademarks" or "purchased technology".

    Returns:
        The *asset_id* integer primary key used inside the database.
    """
    return get_asset_id(asset_name)


@_tool
def get_useful_life_years_tool(asset_id: int) -> float:
    """Fetch the weighted-average useful life for the supplied asset.

    Args:
        asset_id: Integer primary key that identifies the asset in the DB.

    Returns:
        Useful life expressed in *years* (float). Assets with indefinite life
        return **0.0**.
    """
    return get_useful_life_years(asset_id)


@_tool
def compute_yearly_amortization_rate_tool(useful_life_years: float) -> float:
    """Convert useful life into a straight-line amortisation rate.

    Args:
        useful_life_years: Useful life of an asset in years (must be > 0).

    Returns:
        Annual amortisation rate as a *decimal fraction* (e.g. 0.125).
    """
    return compute_yearly_amortization_rate(useful_life_years)


@_tool
def format_rate_as_percentage_tool(rate: float, decimals: int = 1) -> str:
    """Format a decimal rate into a percentage string.

    Args:
        rate: Rate expressed as a decimal fraction (e.g. 0.125).
        decimals: Number of decimal places to keep in the percentage output.

    Returns:
        Human-readable percentage string, e.g. "12.5%".
    """
    return format_rate_as_percentage(rate, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – the agent decides their usefulness
# ---------------------------------------------------------------------------

@_tool
def list_asset_ids_by_category_tool(category_name: str) -> List[int]:
    """List asset identifiers belonging to a specified high-level category.

    Args:
        category_name: Category label such as "Intangible", "Tangible", etc.

    Returns:
        A list of integer *asset_id* values.
    """
    return list_asset_ids_by_category(category_name)


@_tool
def get_asset_name_tool(asset_id: int) -> str:
    """Return the plain-English name for a given asset identifier.

    Args:
        asset_id: Integer primary key of the asset.

    Returns:
        Asset name as stored in the database.
    """
    return get_asset_name(asset_id)


@_tool
def list_assets_with_useful_life_between_tool(min_years: float, max_years: float) -> List[str]:
    """Retrieve asset names whose useful life falls within a range.

    Args:
        min_years: Lower bound of the useful-life interval (inclusive).
        max_years: Upper bound of the useful-life interval (inclusive).

    Returns:
        List of asset names whose useful life is between *min_years* and *max_years*.
    """
    return list_assets_with_useful_life_between(min_years, max_years)


@_tool
def get_random_financial_ratio_tool(asset_name: str) -> float:
    """Return a random (dummy) financial ratio for the given asset.

    Args:
        asset_name: Plain-English name of the asset.

    Returns:
        Random float between roughly 0.1 and 2.0 (irrelevant to the task).
    """
    return get_random_financial_ratio(asset_name)


###############################################################################
# 2️⃣  Factory – wire the LLM model and the tools                             #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* loaded with our domain tools.

    Args:
        model_name: Chat model identifier (OpenAI-style).
        api_key: API key for the chosen provider.
        api_base: Optional custom base URL.
        max_steps: Safety cap on the number of reasoning/tool-calling steps.

    Returns:
        Configured *ToolCallingAgent* instance.
    """

    tool_objects = [
        get_asset_id_tool,
        get_useful_life_years_tool,
        compute_yearly_amortization_rate_tool,
        format_rate_as_percentage_tool,
        list_asset_ids_by_category_tool,
        get_asset_name_tool,
        list_assets_with_useful_life_between_tool,
        get_random_financial_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # emit reasoning traces for debugging purposes
        return_full_result=True,
    )
    return agent


###############################################################################
# 3️⃣  CLI – thin wrapper around the factory + agent invocation               #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the synthetic-environment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-style)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the API provider")
    parser.add_argument("--max_steps", type=int, default=10, help="Safety cap for reasoning depth")

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 📝 1. Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 🤖 2. Build and invoke the agent
    # ---------------------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
        max_steps=args.max_steps,
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # 💾 3. Persist the results for the evaluation harness
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Serialise the verbose trace as JSON for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
