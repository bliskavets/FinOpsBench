import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependencies (will be available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the package is provided during evaluation
    raise ImportError(
        "The 'smolagents' package is required but is not installed in this "
        "environment.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – we expose the augmented-DB helper functions as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_ids,
    get_plan_name,
    get_issued_securities,
    get_remaining_authorised_securities,
    aggregate_issued_across_plans,
    aggregate_remaining_across_plans,
    get_totals_for_approved_plans,
    # distraction helpers
    get_weighted_avg_exercise_price,
    list_historic_issuance_events,
)

###############################################################################
# Helper wrappers – the ONLY purpose of these thin wrappers is to attach the
# `@tool` decorator so that *smolagents* can build JSON schemas for arguments.
# Each docstring therefore MUST describe every parameter explicitly.
###############################################################################


@_make_tool
def list_plan_ids_tool(only_approved: Optional[bool] = None) -> List[int]:
    """Return the identifiers of equity-compensation plans.

    Args:
        only_approved: If ``True`` the list contains only plans that have been
            approved by security-holders.  If ``False`` only unapproved plans
            are returned.  If ``None`` (default) no approval filter is applied.

    Returns:
        A list of integer ``plan_id`` values.
    """
    return list_plan_ids(only_approved)


@_make_tool
def get_plan_name_tool(plan_id: int) -> str:
    """Resolve the human-readable name of an equity-compensation plan.

    Args:
        plan_id: The numeric identifier of the plan.

    Returns:
        The plan’s descriptive name.
    """
    return get_plan_name(plan_id)


@_make_tool
def get_issued_securities_tool(plan_id: int) -> int:
    """Fetch the number of *issued / outstanding* securities for a plan.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Count of issued securities (integer).
    """
    return get_issued_securities(plan_id)


@_make_tool
def get_remaining_authorised_securities_tool(plan_id: int) -> int:
    """Fetch the number of securities authorised but *not yet issued*.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Count of remaining authorised securities (integer).
    """
    return get_remaining_authorised_securities(plan_id)


@_make_tool
def aggregate_issued_across_plans_tool(plan_ids: List[int]) -> int:
    """Aggregate *issued* securities across several plans.

    Args:
        plan_ids: A list of plan identifiers over which to sum issued amounts.

    Returns:
        The total number of issued securities for the specified plans.
    """
    return aggregate_issued_across_plans(plan_ids)


@_make_tool
def aggregate_remaining_across_plans_tool(plan_ids: List[int]) -> int:
    """Aggregate *remaining authorised* securities across several plans.

    Args:
        plan_ids: A list of plan identifiers over which to sum remaining amounts.

    Returns:
        The total authorised-but-unissued securities for the specified plans.
    """
    return aggregate_remaining_across_plans(plan_ids)


@_make_tool
def get_totals_for_approved_plans_tool() -> Dict[str, int]:
    """Return aggregate *issued* and *remaining* numbers for approved plans.

    Returns:
        A dict with two keys – ``"issued"`` and ``"remaining"``.
    """
    return get_totals_for_approved_plans()

###############################################################################
# Distraction / supplementary tools – fully functional but not essential
###############################################################################


@_make_tool
def get_weighted_avg_exercise_price_tool(plan_id: int) -> float:
    """Return the weighted-average exercise price of awards in one plan.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        The weighted-average exercise price (float).
    """
    return get_weighted_avg_exercise_price(plan_id)


@_make_tool
def list_historic_issuance_events_tool(plan_id: int) -> List[Dict[str, Any]]:
    """Return a chronological list of historic issuance events **(decoy)**.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        A list of dicts each containing ``tx_date`` and ``qty`` keys.
    """
    return list_historic_issuance_events(plan_id)


# Collect all Tool objects in one list – easier to pass to the agent builder
_ALL_TOOLS = [
    list_plan_ids_tool,
    get_plan_name_tool,
    get_issued_securities_tool,
    get_remaining_authorised_securities_tool,
    aggregate_issued_across_plans_tool,
    aggregate_remaining_across_plans_tool,
    get_totals_for_approved_plans_tool,
    # distractions
    get_weighted_avg_exercise_price_tool,
    list_historic_issuance_events_tool,
]


# ---------------------------------------------------------------------------
# Agent builder helper
# ---------------------------------------------------------------------------

def build_agent(*, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent pre-loaded with our tools.

    Args:
        model_name: HuggingFace / OpenAI chat-model identifier.
        api_key:    API key for the chosen model provider (may be ``None`` if
                     the backend does not require authentication in the test
                     harness).
        api_base:   Optional alternate API base URL.

    Returns:
        A ready-to-go ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=12,           # generous yet bounded conversation length
        return_full_result=True,
        verbosity_level=20,     # include tool-call trace in verbose output
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent on the provided system prompt
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Parse CLI args, run the LLM agent, and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the equity-compensation QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing agent reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        # Convert Message objects to plain dicts via jsonable() if available; fall back to str()
        "messages": [m.jsonable() if hasattr(m, "jsonable") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
