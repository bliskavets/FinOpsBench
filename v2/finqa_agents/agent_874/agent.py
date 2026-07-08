import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents (expected to be available in eval sandbox)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The `smolagents` package is required to run this file.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_snapshot_dates,
    get_snapshot_id,
    list_obligation_types,
    get_obligation_type_id,
    fetch_amount_millions,
    get_total_obligations_amount,
    get_category_total,          # distraction
    get_random_recent_snapshot,  # distraction
)

# ---------------------------------------------------------------------------
# smolagents "Tool" wrappers – these are exposed to the LLM
# ---------------------------------------------------------------------------


@_make_tool
def list_snapshot_dates_tool() -> List[str]:
    """Return every date for which an obligation snapshot exists."""
    return list_snapshot_dates()


@_make_tool
def get_snapshot_id_tool(date_iso: str) -> Optional[int]:
    """Translate a *snapshot date* to its internal numeric identifier.

    Args:
        date_iso (str): Date in ISO format (e.g. "2017-12-30").

    Returns:
        Optional[int]: The corresponding ``snapshot_id`` or ``None`` if not found.
    """
    return get_snapshot_id(date_iso)


@_make_tool
def list_obligation_types_tool() -> List[str]:
    """List every obligation type name stored in the database."""
    return list_obligation_types()


@_make_tool
def get_obligation_type_id_tool(type_name: str) -> Optional[int]:
    """Resolve a human-readable obligation *type name* to its internal id.

    Args:
        type_name (str): Obligation type (case-insensitive), e.g. "capital purchase obligations".

    Returns:
        Optional[int]: Numeric ``type_id`` or ``None`` if the name is unknown.
    """
    return get_obligation_type_id(type_name)


@_make_tool
def fetch_amount_millions_tool(type_id: int, snapshot_id: int) -> Optional[int]:
    """Fetch the obligation amount for a specific (type, snapshot) pair.

    Args:
        type_id (int): Internal identifier of the obligation type.
        snapshot_id (int): Internal identifier of the snapshot date.

    Returns:
        Optional[int]: Amount in *millions* of USD, or ``None`` if unavailable.
    """
    return fetch_amount_millions(type_id, snapshot_id)


@_make_tool
def get_total_obligations_amount_tool(snapshot_id: int) -> Optional[int]:
    """Return the grand total contractual obligations for a snapshot.

    Args:
        snapshot_id (int): Internal identifier of the snapshot date.

    Returns:
        Optional[int]: Total obligations (USD millions) or ``None`` if missing.
    """
    return get_total_obligations_amount(snapshot_id)

# ---------------------------  supplementary / noise  ---------------------------


@_make_tool
def get_category_total_tool(category_name: str, date_iso: str) -> Optional[int]:
    """Return the sum of all obligations within a *category* on a given date.

    Args:
        category_name (str): Broad category name (e.g. "lease").
        date_iso (str): Snapshot date (YYYY-MM-DD).

    Returns:
        Optional[int]: Aggregated amount (USD millions) or ``None``.
    """
    return get_category_total(category_name, date_iso)


@_make_tool
def get_random_recent_snapshot_tool() -> Tuple[str, int]:
    """Return an arbitrary recent snapshot (date, id).

    Returns:
        Tuple[str, int]: A tuple ``(date_iso, snapshot_id)`` chosen by the system.
    """
    return get_random_recent_snapshot()

# ---------------------------------------------------------------------------
# Helper that assembles the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired to every exported tool.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key (if not set via env var).
        api_base (Optional[str]): Alternate base URL for the OpenAI-compatible endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready for interaction.
    """

    tool_objects = [
        list_snapshot_dates_tool,
        get_snapshot_id_tool,
        list_obligation_types_tool,
        get_obligation_type_id_tool,
        fetch_amount_millions_tool,
        get_total_obligations_amount_tool,
        # distractions
        get_category_total_tool,
        get_random_recent_snapshot_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,      # ample head-room
        verbosity_level=1,  # keep stdout minimal
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Main CLI entry-point – conforms to the specification in the task description
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name (OpenAI chat completion)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – env var may be used)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & execute
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (strip to ensure clean comparison)
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "final_output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
