import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – all public functions come from tools_augmented.py   
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_parent_guarantee_ids,
    get_guarantee_amount_by_id,
    get_guarantee_type_name,
    list_years_with_any_guarantees,
    total_subsidiary_guarantees,
    get_source_notes,
)

###############################################################################
# Tool wrapper helpers                                                        #
###############################################################################

@_make_tool
def get_parent_guarantee_ids_tool(year: int) -> List[int]:
    """Retrieve the database row-IDs for *parent-company* guarantees.

    Args:
        year: The fiscal year for which the IDs should be fetched (e.g., ``2016``).

    Returns:
        A list of integer primary-key IDs in the ``guarantees`` table
        that correspond to guarantees issued **by the parent company** in
        the specified ``year``.
    """
    return get_parent_guarantee_ids(year)


@_make_tool
def get_guarantee_amount_by_id_tool(guarantee_id: int) -> float:
    """Fetch the monetary amount – in millions of USD – for a given guarantee.

    Args:
        guarantee_id: Primary-key identifier of a row in the ``guarantees`` table.

    Returns:
        The ``amount_mm`` value (float) associated with the supplied ``guarantee_id``.
    """
    return get_guarantee_amount_by_id(guarantee_id)


@_make_tool
def get_guarantee_type_name_tool(guarantee_id: int) -> str:
    """Return the human-readable guarantee *type* for a specific record.

    Args:
        guarantee_id: Primary-key identifier of a row in the ``guarantees`` table.

    Returns:
        A string such as ``"lease_obligations"`` or ``"credit_facilities"`` that
        describes the nature of the guarantee.
    """
    return get_guarantee_type_name(guarantee_id)


# ---------------------------- Supplementary tools ----------------------------

@_make_tool
def list_years_with_any_guarantees_tool() -> List[int]:
    """List every fiscal year for which the database contains *any* guarantee.

    Returns:
        An ordered list of integer years present in the ``guarantees`` table.
    """
    return list_years_with_any_guarantees()


@_make_tool
def total_subsidiary_guarantees_tool(year: int) -> float:
    """Aggregate guarantees issued *by subsidiaries* in a given year (distractor).

    Args:
        year: The fiscal year of interest (e.g., ``2016``).

    Returns:
        A float representing the total amount (in millions of USD) of
        guarantees provided **by subsidiaries**, i.e. rows where
        ``is_parent == 0``.
    """
    return total_subsidiary_guarantees(year)


@_make_tool
def get_source_notes_tool(guarantee_id: int) -> str:
    """Retrieve the narrative note attached to a guarantee record (metadata).

    Args:
        guarantee_id: Primary-key identifier of a row in the ``guarantees`` table.

    Returns:
        A free-form text note describing the source or context of the guarantee.
    """
    return get_source_notes(guarantee_id)

###############################################################################
# Utility: build the ToolCallingAgent                                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: OpenAI-compatible chat model identifier.
        api_key:    API key for the chosen model provider.
        api_base:   Optional custom base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` ready to process the system prompt.
    """

    tools: List[Tool] = [
        get_parent_guarantee_ids_tool,
        get_guarantee_amount_by_id_tool,
        get_guarantee_type_name_tool,
        list_years_with_any_guarantees_tool,
        total_subsidiary_guarantees_tool,
        get_source_notes_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous cap; task solvable in ~4 steps
        verbosity_level=20,    # include chain-of-thought & tool calls in verbose log
        return_full_result=True,
    )
    return agent

###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Execute the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL.")

    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
