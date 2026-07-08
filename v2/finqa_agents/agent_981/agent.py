import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env provides this
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_schedule_id_by_description,
    get_payment_amount,
    get_summary_amount,
    list_all_schedule_descriptions,
    list_year_labels_for_schedule,
    get_all_payments_for_schedule,
    get_lease_asset_snapshot,
)

# =============================================================================
# Wrap every domain helper with smolagents' `@tool` decorator **and** provide
# explicit *return-type annotations* so that smolagents can build JSON schemas.
# =============================================================================

@_make_tool
def get_schedule_id_by_description_tool(description: str) -> Optional[int]:
    """Return the *schedule_id* that matches ``description``.

    Args:
        description (str): Human-readable schedule description, e.g. "Capital Lease Obligations".

    Returns:
        Optional[int]: Matching schedule_id or ``None`` if not found.
    """
    return get_schedule_id_by_description(description)


@_make_tool
def get_payment_amount_tool(schedule_id: int, year_label: str) -> Optional[int]:
    """Return the payment amount for ``year_label`` within a schedule.

    Args:
        schedule_id (int): Identifier obtained from ``get_schedule_id_by_description``.
        year_label (str): Year or bucket label, e.g. "2020", "thereafter".

    Returns:
        Optional[int]: Amount (in thousands of USD) or ``None``.
    """
    return get_payment_amount(schedule_id, year_label)


@_make_tool
def get_summary_amount_tool(schedule_id: int, summary_label: str) -> Optional[int]:
    """Return the amount from a summary row (e.g. total minimum lease payments).

    Args:
        schedule_id (int): Identifier of the disclosure schedule.
        summary_label (str): Summary-row label, e.g. "total minimum lease payments".

    Returns:
        Optional[int]: Amount in thousands of USD or ``None``.
    """
    return get_summary_amount(schedule_id, summary_label)


# ---------------------------------------------------------------------------
# Exploratory / distraction tools (not strictly required for solution path)
# ---------------------------------------------------------------------------

@_make_tool
def list_all_schedule_descriptions_tool() -> List[str]:
    """List every disclosure-schedule description present in the database.

    Returns:
        List[str]: e.g. ["Capital Lease Obligations", "Retail Store Leases", …].
    """
    return list_all_schedule_descriptions()


@_make_tool
def list_year_labels_for_schedule_tool(schedule_id: int) -> List[str]:
    """Return all year/bucket labels for ``schedule_id``.

    Args:
        schedule_id (int): Identifier of the schedule.

    Returns:
        List[str]: Year labels, e.g. ["2016", "2017", "thereafter"].
    """
    return list_year_labels_for_schedule(schedule_id)


@_make_tool
def get_all_payments_for_schedule_tool(schedule_id: int) -> List[Tuple[str, int]]:
    """Return every ``(year_label, amount)`` pair for a schedule.

    Args:
        schedule_id (int): Identifier of the schedule.

    Returns:
        List[Tuple[str, int]]: All payment rows for that schedule.
    """
    return get_all_payments_for_schedule(schedule_id)


@_make_tool
def get_lease_asset_snapshot_tool() -> List[Dict[str, Any]]:
    """Return a list of lease-asset records (noise – not required).

    Returns:
        List[Dict[str, Any]]: Each dict contains ``asset_name``, ``cost_basis`` and ``accumulated_depr``.
    """
    return get_lease_asset_snapshot()


# ---------------------------------------------------------------------------
# Factory that wires everything together into a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(*, model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a smolagents *ToolCallingAgent* with our tools.

    Args:
        model_name (str, optional): Chat-model ID. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternative OpenAI API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    tool_objs: List[Tool] = [
        get_schedule_id_by_description_tool,
        get_payment_amount_tool,
        get_summary_amount_tool,
        list_all_schedule_descriptions_tool,
        list_year_labels_for_schedule_tool,
        get_all_payments_for_schedule_tool,
        get_lease_asset_snapshot_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,        # generous reasoning depth
        verbosity_level=20,  # capture intermediate messages
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    serialisable = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(serialisable, indent=2))


if __name__ == "__main__":
    main()
