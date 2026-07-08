import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smol-agents imports (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – available during evaluation
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`.\nOriginal error: " + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific raw functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_runs_for_year,
    get_run_details,
    get_diversification_benefit_for_run,
    compute_difference,
    round_to_int,
    list_failed_runs,
    get_var_component_breakdown,
)

###############################################################################
# Wrap raw python callables as smol-agents Tool objects                       #
# ––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––#
# Every wrapper MUST specify type hints for *all* parameters AND the return   #
# value – otherwise smol-agents will raise a `TypeHintParsingException`.      #
###############################################################################


@_make_tool
def list_runs_for_year_tool(year: int) -> List[int]:
    """Return all calculation run IDs that belong to *year*.

    Args:
        year: The calendar year for which to list calculation runs (e.g., 2010).

    Returns:
        A list of integer ``run_id`` values for that year.
    """
    return list_runs_for_year(year)


@_make_tool
def get_run_details_tool(run_id: int) -> Dict[str, Any]:
    """Return meta-data for a given calculation *run_id*.

    Args:
        run_id: Unique identifier of the calculation run.

    Returns:
        A dict with keys ``year``, ``version``, ``status``, ``created_at``.
    """
    return get_run_details(run_id)


@_make_tool
def get_diversification_benefit_for_run_tool(run_id: int) -> float:
    """Fetch the diversification-benefit figure for *run_id*.

    Args:
        run_id: Unique identifier of the calculation run.

    Returns:
        Diversification benefit (float, millions of USD) produced by that run.
    """
    return get_diversification_benefit_for_run(run_id)


@_make_tool
def compute_difference_tool(value_new: float, value_old: float) -> float:
    """Arithmetic difference *value_new − value_old*.

    Args:
        value_new: The newer / current value.
        value_old: The older / comparison value.

    Returns:
        The signed difference (float). Positive ⇒ increase, negative ⇒ decrease.
    """
    return compute_difference(value_new, value_old)


@_make_tool
def round_to_int_tool(value: float) -> int:
    """Round *value* to the nearest integer.

    Args:
        value: A floating-point number.

    Returns:
        The value rounded to the nearest integer (int).
    """
    return round_to_int(value)

# -------------------------- Distraction helpers -----------------------------


@_make_tool
def list_failed_runs_tool(year: int) -> List[int]:
    """List calculation runs that *failed* in the given *year*.

    Args:
        year: Calendar year to examine.

    Returns:
        A list of ``run_id`` values whose status is ``failed``.
    """
    return list_failed_runs(year)


@_make_tool
def get_var_component_breakdown_tool(run_id: int) -> List[List[Any]]:
    """Return component-level VaR breakdown for *run_id*.

    Args:
        run_id: Unique identifier of the calculation run.

    Returns:
        A list of ``[component:str, value_million:float]`` pairs.
    """
    return get_var_component_breakdown(run_id)


###############################################################################
# Helper to build the ToolCallingAgent                                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all wrapped tool objects."""

    tool_objs = [
        list_runs_for_year_tool,
        get_run_details_tool,
        get_diversification_benefit_for_run_tool,
        compute_difference_tool,
        round_to_int_tool,
        list_failed_runs_tool,
        get_var_component_breakdown_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,  # generous cap
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the diversification-benefit QA agent and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the diversification-benefit QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
