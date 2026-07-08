import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
#  ✅ Required external dependency (installed in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific helper functions coming from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_active_facilities,
    list_all_facilities,
    get_aliases_for_facility,
    get_latest_metric_for_facility,
    get_latest_metric_for_multiple,
    get_covenant_snapshot,
    compute_total_credit_limit,
)

###############################################################################
# ------------------------------  WRAPPED TOOLS  -----------------------------#
#  Each wrapper is decorated with `@tool` so that the LLM can invoke it.      #
###############################################################################


@_make_tool
def list_active_facilities_tool() -> List[str]:
    """Return all *active* credit-facility names.

    Returns:
        List[str]: A list containing the canonical names of every facility that
            is currently flagged as active in the database.
    """

    return list_active_facilities()


@_make_tool
def list_all_facilities_tool() -> List[str]:
    """Return *every* facility name, regardless of status.

    Returns:
        List[str]: A list of canonical names for both active and inactive / legacy
            facilities.
    """

    return list_all_facilities()


@_make_tool
def get_aliases_for_facility_tool(facility_name: str) -> List[str]:
    """Return the registered aliases for a facility.

    Args:
        facility_name (str): The canonical name of the facility for which you
            want to retrieve aliases (case-insensitive).

    Returns:
        List[str]: Zero or more alternative names / abbreviations used for the
            specified facility.
    """

    return get_aliases_for_facility(facility_name)


@_make_tool
def get_latest_metric_for_facility_tool(
    facility_name: str,
    metric: str = "credit_limit",
) -> float:
    """Return the most recent numeric *metric* for a single facility.

    Args:
        facility_name (str): Canonical facility name (case-insensitive).
        metric (str, optional): Either ``"credit_limit"`` or ``"usage"``.  If
            omitted, ``"credit_limit"`` is assumed – this is the value relevant
            for the current question.

    Returns:
        float: The latest value of the requested metric expressed in *millions*
            of U.S. dollars.
    """

    return get_latest_metric_for_facility(facility_name, metric)


@_make_tool
def get_latest_metric_for_multiple_tool(
    facility_names: List[str],
    metric: str = "credit_limit",
) -> List[Tuple[str, float]]:
    """Batch-fetch the latest *metric* for several facilities at once.

    Args:
        facility_names (List[str]): A list of canonical facility names.
        metric (str, optional): Metric to fetch – ``"credit_limit"`` or
            ``"usage"``.  Defaults to ``"credit_limit"``.

    Returns:
        List[Tuple[str, float]]: A list of ``(facility_name, amount)`` tuples in
            the same order as ``facility_names``.
    """

    return get_latest_metric_for_multiple(facility_names, metric)


@_make_tool
def get_covenant_snapshot_tool(snapshot_date: str) -> Dict[str, Any]:
    """Return the covenant metrics captured on a specific date.

    Args:
        snapshot_date (str): Date in ISO format (YYYY-MM-DD) for which to obtain
            the covenant snapshot.

    Returns:
        Dict[str, Any]: A dict containing the keys ``snapshot_date``,
            ``net_worth`` and ``debt_to_cap``.  This tool is *not* necessary for
            the target computation but is provided to increase environment
            richness.
    """

    return get_covenant_snapshot(snapshot_date)


@_make_tool
def compute_total_credit_limit_tool(active_only: bool = True) -> float:
    """Compute the aggregate credit-limit across facilities.

    Args:
        active_only (bool, optional): When ``True`` (default) only active
            facilities are included in the sum.  Passing ``False`` will sum over
            every facility in the database.

    Returns:
        float: The total of the latest *credit_limit* values expressed in
            millions of U.S. dollars.
    """

    return compute_total_credit_limit(active_only=active_only)


###############################################################################
# -------------------------  AGENT CONSTRUCTION -----------------------------#
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create the ToolCallingAgent wired to every exposed tool.

    Args:
        model_name (str, optional): The chat-model identifier understood by
            ``smolagents``.  Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): API key for the model provider.
            Defaults to ``None`` – environment variables / provider defaults
            will be used.
        api_base (Optional[str], optional): Optional custom base URL for the
            provider (e.g. Azure or local proxy).  Defaults to ``None``.

    Returns:
        ToolCallingAgent: A fully initialised agent ready for ``run()``.
    """

    tools = [
        list_active_facilities_tool,
        list_all_facilities_tool,
        get_aliases_for_facility_tool,
        get_latest_metric_for_facility_tool,
        get_latest_metric_for_multiple_tool,
        get_covenant_snapshot_tool,
        compute_total_credit_limit_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# ----------------------------------  CLI  ----------------------------------#
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry point
    """Run the agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the credit-facility QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace (convert messages to serialisable form)
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [
            msg.__dict__ if hasattr(msg, "__dict__") else str(msg) for msg in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
