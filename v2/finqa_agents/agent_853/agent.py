import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import domain-level helper functions (augmented tool-layer)  ---------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_facility_types,
    is_type_in_scope,
    get_facility_count_for_type,
    list_all_categories,
    get_facility_count_by_category,
    get_average_capacity_for_type,
    get_random_facility_code,
)

###############################################################################
#                         ─── TOOL WRAPPERS ───                               #
# Each wrapper supplies a Google-style docstring (*Args* / *Returns*) so that  #
# smolagents can derive a JSON schema without throwing parsing errors.         #
###############################################################################

@_make_tool
def list_all_facility_types_tool() -> List[str]:
    """Return every facility-type string that exists in the database.

    Returns:
        List[str]: A list with the raw *type_name* strings (e.g.,
        ``["Liquids Terminal", "Bulk Terminal", ...]``).
    """
    return list_all_facility_types()


@_make_tool
def is_type_in_scope_tool(type_name: str) -> bool:
    """Check if *type_name* contributes to headline storage metrics.

    Args:
        type_name: The exact facility type label (case-insensitive).

    Returns:
        bool: ``True`` when the type is flagged *in-scope*; otherwise ``False``.
    """
    return is_type_in_scope(type_name)


@_make_tool
def get_facility_count_for_type_tool(type_name: str) -> int:
    """Return how many individual facilities belong to *type_name*.

    Args:
        type_name: Facility type label whose count is needed (case-insensitive).

    Returns:
        int: Number of facilities of the requested type.
    """
    return get_facility_count_for_type(type_name)


# --------------------------- Supplementary tools --------------------------- #

@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return the names of the high-level facility *categories*.

    Returns:
        List[str]: Category names such as ``["Storage", "Vessel", ...]``.
    """
    return list_all_categories()


@_make_tool
def get_facility_count_by_category_tool(category_name: str, include_out_of_scope: bool = False) -> int:
    """Aggregate facility counts for *category_name*.

    Args:
        category_name: Category label (e.g., "Storage").
        include_out_of_scope: If ``True`` count *all* facility types in the
            category.  If ``False`` (default) count only in-scope types.

    Returns:
        int: Total facility count that matches the criteria.
    """
    return get_facility_count_by_category(category_name, include_out_of_scope)


@_make_tool
def get_average_capacity_for_type_tool(type_name: str) -> Optional[float]:
    """Return mean capacity (MMBbl) for *type_name*.

    Args:
        type_name: Facility type label.

    Returns:
        Optional[float]: Average capacity in millions of barrels, or ``None``
        if the DB stores no capacity numbers for this type.
    """
    return get_average_capacity_for_type(type_name)


@_make_tool
def get_random_facility_code_tool(type_name: str) -> str:
    """Return a random *facility_code* for *type_name* (debug / exploration).

    Args:
        type_name: Facility type label.

    Returns:
        str: A randomly selected facility code.
    """
    return get_random_facility_code(type_name)

###############################################################################
#                          ─── AGENT FACTORY ───                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Build a smolagents ToolCallingAgent wired to the storage-facility tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        list_all_facility_types_tool,
        is_type_in_scope_tool,
        get_facility_count_for_type_tool,
        # supplemental (distractor) tools
        list_all_categories_tool,
        get_facility_count_by_category_tool,
        get_average_capacity_for_type_tool,
        get_random_facility_code_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=1,
    )

###############################################################################
#                             ─── CLI ───                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the LLM agent that answers the storage-facility question."
    )
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file storing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent ------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
