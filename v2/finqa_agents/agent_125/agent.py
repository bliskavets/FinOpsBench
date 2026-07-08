import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – expected to be available in the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for this agent to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_component_id,
    get_year_end_balance,
    get_oci_change,
    list_all_component_names,
    get_average_balance_for_year,
    search_components,
)

###############################################################################
#                          ───  TOOL WRAPPERS  ───                            #
###############################################################################
# NOTE:  smolagents inspects the *docstring* of each wrapper to build an
#        OpenAI-compatible JSON schema.  Therefore every argument must be
#        documented in an "Args:" section and the return value in "Returns:".

@make_tool
def find_component_id_tool(component_name: str) -> int:
    """Return the numeric identifier of an OCI component.

    Args:
        component_name: Full name of the OCI component (case-insensitive).

    Returns:
        The primary-key *id* of the component inside table `oci_components`.
    """
    return find_component_id(component_name)


@make_tool
def get_year_end_balance_tool(component_id: int, year: int) -> float:
    """Fetch the 31-December balance for a component.

    Args:
        component_id: Numeric id obtained from ``find_component_id_tool``.
        year: Fiscal year whose year-end balance is required (e.g., ``2007``).

    Returns:
        Year-end balance expressed in *millions* of USD.
    """
    return get_year_end_balance(component_id, year)


@make_tool
def get_oci_change_tool(component_id: int, year: int) -> float:
    """Return the OCI recognised *during* a given year for a component.

    Args:
        component_id: Numeric id obtained from ``find_component_id_tool``.
        year: Fiscal year of interest (e.g., ``2007``).

    Returns:
        OCI change (millions of USD) recognised during ``year``.
    """
    return get_oci_change(component_id, year)


# ───── supplementary / potential distraction tools ───── #
@make_tool
def list_all_component_names_tool() -> List[str]:
    """List every OCI component stored in the database.

    Returns:
        Alphabetically-sorted list of component names.
    """
    return list_all_component_names()


@make_tool
def get_average_balance_for_year_tool(year: int) -> float:
    """Compute the *average* balance across all components for a year.

    Args:
        year: Fiscal year (e.g., ``2007``).

    Returns:
        Average balance (millions of USD) across all components.
    """
    return get_average_balance_for_year(year)


@make_tool
def search_components_tool(keyword: str) -> List[str]:
    """Search component names that contain a keyword.

    Args:
        keyword: Sub-string to look for inside component names (case-insensitive).

    Returns:
        List of matching component names.
    """
    return search_components(keyword)

###############################################################################
#                         ───  AGENT FACTORY  ───                             #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the OCI helper tools.

    Args:
        model_name: Underlying chat-model id (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    API key for the LLM provider (if required).
        api_base:   Alternate base URL for the LLM endpoint (optional).

    Returns:
        An initialised ``ToolCallingAgent`` ready for ``.run(...)``.
    """

    tools = [
        find_component_id_tool,
        get_year_end_balance_tool,
        get_oci_change_tool,
        list_all_component_names_tool,
        get_average_balance_for_year_tool,
        search_components_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                ───  CLI  ───                                #
###############################################################################

def _serialize_run_result(result) -> Dict[str, Any]:
    """Convert ``RunResult`` from smolagents into a JSON-serialisable dict."""

    serialised: Dict[str, Any] = {"output": result.output}

    if hasattr(result, "messages"):
        try:
            serialised["messages"] = [
                {k: v for k, v in msg.__dict__.items() if not k.startswith("_")}
                for msg in result.messages
            ]
        except Exception:  # pragma: no cover – best-effort fallback
            serialised["messages"] = str(result.messages)

    return serialised


def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the OCI QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model id")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM endpoint")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose artefacts for debugging
    Path(args.output_verbose).write_text(json.dumps(_serialize_run_result(run_result), indent=2))


if __name__ == "__main__":
    main()
