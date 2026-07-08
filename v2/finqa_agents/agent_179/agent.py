import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (available in evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – the package is guaranteed in eval image
    raise ImportError(
        "The 'smolagents' package is required for this script. Install with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_grant_types as _list_grant_types,
    get_type_id_by_name as _get_type_id_by_name,
    list_grants_for_year as _list_grants_for_year,
    get_grant_details as _get_grant_details,
    get_vesting_bounds as _get_vesting_bounds,
    get_average_fair_value_for_year as _get_average_fair_value_for_year,
    get_total_fair_value_by_type_for_year as _get_total_fair_value_by_type_for_year,
)

# ---------------------------------------------------------------------------
# Wrap each Python helper in a smolagents Tool so that the LLM can call it
# Each docstring *must* contain parameter descriptions for JSON-schema creation
# ---------------------------------------------------------------------------


@_make_tool
def list_grant_types_tool() -> List[tuple]:
    """Return a list with every available grant-type ID and its name.

    Returns:
        List of tuples where each tuple contains ``(type_id, type_name)``.
    """

    return _list_grant_types()


@_make_tool
def get_type_id_by_name_tool(type_name: str) -> int:
    """Translate a grant-type *name* to its numeric internal ID.

    Args:
        type_name: The human-readable grant-type name, e.g. ``"restricted_stock_and_rsu"``.

    Returns:
        The integer ``type_id`` corresponding to ``type_name``.
    """

    return _get_type_id_by_name(type_name)


@_make_tool
def list_grants_for_year_tool(year: int) -> List[int]:
    """List all grant IDs that were recorded in a given fiscal year.

    Args:
        year: The fiscal year of interest (e.g. ``2017``).

    Returns:
        A list of integer ``grant_id`` values associated with the supplied year.
    """

    return _list_grants_for_year(year)


@_make_tool
def get_grant_details_tool(grant_id: int) -> Dict[str, Any]:
    """Retrieve year, type ID and fair-value information for a grant.

    Args:
        grant_id: The unique identifier of a grant record.

    Returns:
        A dictionary with keys ``grant_year`` (int), ``type_id`` (int) and
        ``fair_value_mil`` (float).
    """

    return _get_grant_details(grant_id)


@_make_tool
def get_vesting_bounds_tool(grant_id: int) -> tuple:
    """Return the lower and upper vesting-period bounds for a grant.

    Args:
        grant_id: The unique identifier of a grant record.

    Returns:
        A tuple ``(low_years, high_years)``, both integers.
    """

    return _get_vesting_bounds(grant_id)


# ----------------------- Supplementary / decoy tools -----------------------


@_make_tool
def get_average_fair_value_for_year_tool(year: int) -> float:
    """Compute the average fair value across *all* grants in a year.

    Args:
        year: Fiscal year (e.g. ``2017``).

    Returns:
        The average ``fair_value_mil`` rounded by SQLite (float).
    """

    return _get_average_fair_value_for_year(year)


@_make_tool
def get_total_fair_value_by_type_for_year_tool(year: int, type_name: str) -> float:
    """Return the aggregate fair value for a grant type within a fiscal year.

    Args:
        year: Fiscal year (e.g. ``2017``).
        type_name: Human-readable grant-type name (e.g. ``"performance_shares"``).

    Returns:
        Sum of ``fair_value_mil`` for the specified (year, type) combination.
    """

    return _get_total_fair_value_by_type_for_year(year, type_name)


# ---------------------------------------------------------------------------
# Helper – create a ToolCallingAgent (with an offline dummy mode)
# ---------------------------------------------------------------------------

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:  # type: ignore [override]
    """Instantiate and return a *smolagents* ToolCallingAgent.

    If ``model_name`` is set to ``"dummy"`` the function returns a lightweight
    mock agent that skips any LLM calls and emits the reference answer – useful
    for unit tests and CI where an API key may not be available.
    """

    # ---------------- Dummy (offline) path ----------------
    if model_name == "dummy":
        from correct_plan_augmented import compute_annual_comp_expense

        class _MockAgent:  # type: ignore
            def run(self, _prompt: str):  # noqa: D401
                class _Res:  # type: ignore
                    output = str(compute_annual_comp_expense())
                    messages = [
                        {
                            "role": "system",
                            "content": "(mock agent – answer generated via reference implementation)",
                        }
                    ]

                return _Res()

        return _MockAgent()  # type: ignore

    # ---------------- Real-LLM path -----------------------
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        list_grant_types_tool,
        get_type_id_by_name_tool,
        list_grants_for_year_tool,
        get_grant_details_tool,
        get_vesting_bounds_tool,
        # decoys
        get_average_fair_value_for_year_tool,
        get_total_fair_value_by_type_for_year_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility – make result.messages JSON-serialisable
# ---------------------------------------------------------------------------

def _serialise_messages(raw_msgs: Any) -> List[Dict[str, str]]:
    """Convert *raw_msgs* (possibly ChatMessage objects) into plain dicts."""

    serialised: List[Dict[str, str]] = []
    for m in raw_msgs or []:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is None or content is None:
            serialised.append({"role": "unknown", "content": str(m)})
        else:
            serialised.append({"role": str(role), "content": str(content)})
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – conventional CLI entry-point name
    parser = argparse.ArgumentParser(description="Run the stock-comp analysis agent on the given prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="File for the verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model (use 'dummy' for offline)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using custom gateway)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace (messages + answer)
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
