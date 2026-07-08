import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected in the execution env.
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    get_date_id,
    get_cumulative_return_value_by_ids,
    percentage_change,
    list_all_entities,
    get_sector,
)

###############################################################################
# Tool wrappers (each must have a fully-specified docstring so that smolagents
# can auto-generate the JSON schema without errors).
###############################################################################

@_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the internal integer identifier for an *entity*.

    Args:
        entity_name: Human-readable company / index name (case-insensitive).

    Returns:
        The integer `id` used internally by the database for *entity_name*.
    """
    return get_entity_id(entity_name)


@_tool
def get_date_id_tool(date_string: str) -> int:
    """Return the internal integer identifier for a *reporting date*.

    Args:
        date_string: Date written as ``MM/DD/YYYY`` (e.g. "12/31/2015").

    Returns:
        The integer `id` used internally by the database for *date_string*.
    """
    return get_date_id(date_string)


@_tool
def get_cumulative_return_value_by_ids_tool(entity_id: int, date_id: int) -> float:
    """Return the cumulative-return index for an *(entity_id, date_id)* pair.

    Args:
        entity_id: Internal identifier obtained via :pyfunc:`get_entity_id_tool`.
        date_id:   Internal identifier obtained via :pyfunc:`get_date_id_tool`.

    Returns:
        The cumulative-return index (value of a hypothetical $100 investment).
    """
    return get_cumulative_return_value_by_ids(entity_id, date_id)


@_tool
def percentage_change_tool(start_value: float, end_value: float, precision: int = 2) -> str:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Starting numeric value.
        end_value:   Ending numeric value.
        precision:   Number of decimals to include in the formatted result.

    Returns:
        A string such as ``"60.61%"`` with *precision* decimals and a "%" sign.
    """
    return percentage_change(start_value, end_value, precision)


# ---------------------------------------------------------------------------
# Extra / distracting tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------

@_tool
def list_all_entities_tool() -> List[str]:
    """Return a list of every entity name stored in the database.

    Returns:
        A list of canonical entity names ordered alphabetically.
    """
    return list_all_entities()


@_tool
def get_sector_tool(entity_name: str) -> str:
    """Return the *sector* label associated with *entity_name* (if any).

    Args:
        entity_name: Company / index name.

    Returns:
        A sector label such as ``"Industrials"``.  "Unknown" if not present.
    """
    return get_sector(entity_name)

###############################################################################
# Agent builder
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent`` wired to the
    cumulative-return toolset.

    Args:
        model_name: Identifier of the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the provider (passed through to *smolagents*).
        api_base:   Optional custom base URL for on-prem / proxy endpoints.

    Returns:
        A configured ``ToolCallingAgent`` ready to be prompted.
    """

    tool_objs = [
        get_entity_id_tool,
        get_date_id_tool,
        get_cumulative_return_value_by_ids_tool,
        percentage_change_tool,
        list_all_entities_tool,
        get_sector_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,  # keep full trace for debugging / grading
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main():  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the cumulative-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning & tool-call transcript",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # Depending on smolagents' return type, handle both string & rich result
    if isinstance(result, str):
        final_answer: str = result.strip()
        verbose_payload: Dict[str, Any] = {"output": final_answer, "messages": []}
    else:
        final_answer = str(result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                msg.model_dump() if hasattr(msg, "model_dump") else str(msg)
                for msg in getattr(result, "messages", [])
            ],
        }

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
