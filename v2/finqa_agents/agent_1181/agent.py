import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # orchestration engine
    from smolagents.models import OpenAIModel  # wrapper around an OpenAI-compatible chat model
    from smolagents.tools import tool as make_tool  # decorator → Tool object
except ImportError as exc:  # pragma: no cover – evaluation infra provides smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py* -----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_groups,
    list_available_years,
    list_components_in_group,
    get_component_description,
    get_aoci_value,
    get_total_aoci_for_group,
    compute_group_net_change,
    get_total_aoci_all_groups,
)

# ---------------------------------------------------------------------------
# Wrap every helper in a smolagents *Tool* object ---------------------------
# The docstrings **must** include argument descriptions so that smolagents
# can auto-generate a JSON schema.  We therefore adopt the Google-style
# "Args:" / "Returns:" convention for each wrapper.  ----------------------
# ---------------------------------------------------------------------------


@make_tool
def list_groups_tool() -> List[Tuple[str, str]]:
    """List all high-level AOCI groups that exist in the database.

    Returns:
        A list of tuples ``(group_code, group_name)`` sorted alphabetically
        by ``group_code``.
    """

    return list_groups()


@make_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which AOCI data exist.

    Returns:
        A sorted list of integer fiscal years (e.g., ``[2012, 2013, …]``).
    """

    return list_available_years()


@make_tool
def list_components_in_group_tool(group_code: str) -> List[Tuple[str, str]]:
    """List component codes that belong to a specific group.

    Args:
        group_code: The short identifier of the group (e.g., ``"DMS"`` for
            *Derivatives & Marketable Securities*).

    Returns:
        A list of tuples ``(component_code, component_name)`` sorted by
        ``component_code``.
    """

    return list_components_in_group(group_code)


@make_tool
def get_component_description_tool(component_code: str) -> str:
    """Get the human-readable description of a component.

    Args:
        component_code: Code of the component whose description is needed.

    Returns:
        The full descriptive name of the component.
    """

    return get_component_description(component_code)


@make_tool
def get_aoci_value_tool(year: int, component_code: str) -> int:
    """Fetch the AOCI amount for a single component in a given year.

    Args:
        year: Fiscal year (e.g., ``2017``).
        component_code: Component code obtained via
            ``list_components_in_group_tool``.

    Returns:
        The monetary amount in *thousands* of U.S. dollars.
    """

    return get_aoci_value(year, component_code)


@make_tool
def get_total_aoci_for_group_tool(year: int, group_code: str) -> int:
    """Sum all component amounts for *group_code* in *year*.

    Args:
        year: Fiscal year (e.g., ``2017``).
        group_code: High-level group identifier (e.g., ``"DMS"``).

    Returns:
        The aggregated amount in thousands of U.S. dollars.
    """

    return get_total_aoci_for_group(year, group_code)


@make_tool
def compute_group_net_change_tool(start_year: int, end_year: int, group_code: str) -> int:
    """Compute the net change for a group between two fiscal year-ends.

    Args:
        start_year: The earlier fiscal year (e.g., ``2014``).
        end_year:   The later fiscal year  (e.g., ``2017``).
        group_code: Identifier of the AOCI group (e.g., ``"DMS"``).

    Returns:
        ``(total_end_year) – (total_start_year)`` expressed in thousands of
        U.S. dollars.
    """

    return compute_group_net_change(start_year, end_year, group_code)


@make_tool
def get_total_aoci_all_groups_tool(year: int) -> Dict[str, int]:
    """Return totals for *every* AOCI group in a given year (mostly distraction).

    Args:
        year: Fiscal year of interest.

    Returns:
        A mapping ``{group_code: total_amount}`` where each amount is in
        thousands of U.S. dollars.
    """

    return get_total_aoci_all_groups(year)


# ---------------------------------------------------------------------------
# Utility to assemble an agent instance -------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to all declared tools.

    Args:
        model_name:  The chat-model identifier recognised by the backend
            OpenAI-compatible API.
        api_key:     Your API key (if required by the endpoint).
        api_base:    Alternative API base URL (optional).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tools = [
        list_groups_tool,
        list_available_years_tool,
        list_components_in_group_tool,
        get_component_description_tool,
        get_aoci_value_tool,
        get_total_aoci_for_group_tool,
        compute_group_net_change_tool,
        get_total_aoci_all_groups_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,        # safeguard against infinite loops
        verbosity_level=20,  # include reasoning/tool calls in verbose payload
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script entry-point
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the AOCI QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & execute ---------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # agent_result.output might be an int; convert to str for consistency
    final_answer_str: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer_str)

    verbose_payload = {
        "output": agent_result.output,
        # messages is JSON serialisable; convert any non-native objects to str
        "messages": [json.loads(json.dumps(m, default=str)) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
