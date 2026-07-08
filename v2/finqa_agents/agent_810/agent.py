import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra supplies pkg
    raise ImportError(
        "The ‘smolagents’ package is required to run the agent.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic  –  imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_amortization_summaries,
    get_years_in_summary,
    get_amortized_amount_for_year,
    get_plant_asset_value,
    get_liability_amount,
    list_random_metrics,
)

###############################################################################
# Tool wrappers (decorated so that *smolagents* can introspect them)          #
###############################################################################

@_make_tool
def list_amortization_summaries_tool() -> List[Tuple[int, str]]:
    """Return all amortisation summary buckets.

    Returns:
        List[Tuple[int, str]]: Each tuple is *(summary_id, category)*.
    """
    return list_amortization_summaries()


@_make_tool
def get_years_in_summary_tool(summary_id: int) -> List[int]:
    """Return the fiscal years that belong to a given summary bucket.

    Args:
        summary_id (int): Identifier of the summary bucket as returned by
            `list_amortization_summaries_tool`.

    Returns:
        List[int]: Sorted list of fiscal years in that bucket.
    """
    return get_years_in_summary(summary_id)


@_make_tool
def get_amortized_amount_for_year_tool(year: int) -> int:
    """Return the amount amortised to revenue for a specific fiscal year.

    Args:
        year (int): Fiscal year for which the amount is requested (e.g., 2009).

    Returns:
        int: Amount in *millions* of USD amortised to revenue in that year.
    """
    return get_amortized_amount_for_year(year)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – not required for the optimal reasoning path
# ---------------------------------------------------------------------------

@_make_tool
def get_plant_asset_value_tool(plant_name: str) -> int:
    """Return the recorded asset value of a plant.

    Args:
        plant_name (str): Name of the nuclear plant (e.g., "Indian Point 3").

    Returns:
        int: Asset value in millions of USD.
    """
    return get_plant_asset_value(plant_name)


@_make_tool
def get_liability_amount_tool(liability_type: str) -> int:
    """Return the balance of a specified liability type.

    Args:
        liability_type (str): Liability descriptor (e.g., "Decommissioning").

    Returns:
        int: Amount in millions of USD.
    """
    return get_liability_amount(liability_type)


@_make_tool
def list_random_metrics_tool() -> List[Tuple[str, float]]:
    """Return an assorted collection of financial metrics.

    Returns:
        List[Tuple[str, float]]: Each tuple is *(metric_name, metric_value)*.
    """
    return list_random_metrics()

###############################################################################
# Helper – build a ToolCallingAgent wired up with our wrapper tools           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return the LLM-backed ToolCallingAgent.

    Args:
        model_name (str, optional): Chat-model identifier understood by
            *smolagents*’ OpenAI backend.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to `.run(prompt)`.
    """

    tool_objects = [
        list_amortization_summaries_tool,
        get_years_in_summary_tool,
        get_amortized_amount_for_year_tool,
        # Distraction tools
        get_plant_asset_value_tool,
        get_liability_amount_tool,
        list_random_metrics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # produce detailed reasoning traces
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run Entergy QA tool-calling agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent’s reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist answer & verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
