import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python callables (our "backend" logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_names,
    get_asset_id,
    get_latest_valuation,
    get_all_valuations,
    get_useful_life_years,
    compute_straight_line_amortisation,
    list_divisions,
    get_asset_division_allocations,
)

###############################################################################
# Tool wrappers – every callable is wrapped with @tool so the LLM can invoke it
###############################################################################


@_make_tool
def list_asset_names_tool() -> List[str]:
    """Return an alphabetically sorted list containing the names of every intangible asset.

    Returns:
        List[str]: Sorted asset names available in the finance database.
    """

    return list_asset_names()


@_make_tool
def get_asset_id_tool(asset_name: str) -> int:
    """Translate an *asset_name* into its internal numeric identifier.

    Args:
        asset_name (str): The human-readable name of the asset (case-insensitive).

    Returns:
        int: Internal **asset_id** value required by other tools.
    """

    return get_asset_id(asset_name)


@_make_tool
def get_latest_valuation_tool(asset_id: int) -> Tuple[str, float]:
    """Fetch the most recent valuation for the specified asset.

    Args:
        asset_id (int): Numeric identifier obtained from ``get_asset_id``.

    Returns:
        Tuple[str, float]: ``(ISO valuation date, fair_value_thousands)`` where the amount is
        expressed in **thousands of USD**.
    """

    return get_latest_valuation(asset_id)


@_make_tool
def get_all_valuations_tool(asset_id: int) -> List[Tuple[str, float]]:
    """Return the complete valuation history for an asset.

    Args:
        asset_id (int): Numeric identifier for the asset.

    Returns:
        List[Tuple[str, float]]: List of ``(ISO valuation date, fair_value_thousands)`` ordered
        by date ascending.
    """

    return get_all_valuations(asset_id)


@_make_tool
def get_useful_life_years_tool(asset_id: int) -> float:
    """Return the useful economic life (in years) assigned to the asset.

    Args:
        asset_id (int): Numeric identifier for the asset.

    Returns:
        float: Useful life in **years** to be used for straight-line amortisation.
    """

    return get_useful_life_years(asset_id)


@_make_tool
def compute_straight_line_amortisation_tool(
    fair_value_thousands: float,
    *,
    useful_life_years: float,
) -> float:
    """Compute annual straight-line amortisation expense.

    Args:
        fair_value_thousands (float): Carrying value expressed in **thousands of USD**.
        useful_life_years (float): Useful economic life in **years**.

    Returns:
        float: Annual amortisation expense (thousands of USD).
    """

    return compute_straight_line_amortisation(fair_value_thousands, useful_life_years)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (increase the agent search space)
# ---------------------------------------------------------------------------


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the names of all corporate divisions (not required for amortisation)."""

    return list_divisions()


@_make_tool
def get_asset_division_allocations_tool(asset_id: int) -> List[Tuple[str, float]]:
    """Return the percentage allocation of an asset across company divisions.

    Args:
        asset_id (int): Numeric identifier for the asset.

    Returns:
        List[Tuple[str, float]]: Tuples of ``(division_name, allocation_percentage)``.
    """

    return get_asset_division_allocations(asset_id)

###############################################################################
# Helper to build the ToolCallingAgent instance
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our finance toolset.

    Args:
        model_name (str, optional): Chat model name. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready for execution.
    """

    tools = [
        list_asset_names_tool,
        get_asset_id_tool,
        get_latest_valuation_tool,
        get_all_valuations_tool,
        get_useful_life_years_tool,
        compute_straight_line_amortisation_tool,
        # distractions
        list_divisions_tool,
        get_asset_division_allocations_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=10,  # high verbosity to capture reasoning trace
        return_full_result=True,
    )


###############################################################################
# CLI entry-point (required by the evaluation harness)
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File where the agent's reasoning & tool-call trace will be stored (JSON).",
    )

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
