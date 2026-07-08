import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_risk_id,
    list_all_risk_names,
    get_year_id,
    list_available_years,
    get_impact_type_id,
    get_impact_amount,
    list_top_positive_impacts,
)

###############################################################################
# Wrap every helper into a smolagents-compatible Tool with **complete**
# docstrings so that JSON schema generation succeeds.
###############################################################################

@make_tool
def get_risk_id_tool(risk_name: str) -> Optional[int]:
    """Return the internal identifier for a *risk* category.

    Args:
        risk_name: Exact textual name of the risk category as stored in the
            database, e.g. "foreign exchange rates".

    Returns:
        The numeric surrogate key (``int``) used in the database for this risk
        category, or ``None`` if the name is not present.
    """

    return get_risk_id(risk_name)


@make_tool
def list_all_risk_names_tool() -> List[str]:
    """List **all** risk category names found in the database.

    Returns:
        A list of strings, each being a risk category label (decoys included).
    """

    return list_all_risk_names()


@make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Translate a calendar year into its internal identifier.

    Args:
        year: Four-digit calendar year (e.g. 2015).

    Returns:
        The surrogate key for that year, or ``None`` if the year is absent.
    """

    return get_year_id(year)


@make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year that exists in the database.

    Returns:
        A list of four-digit integers in ascending order.
    """

    return list_available_years()


@make_tool
def get_impact_type_id_tool(label: str) -> Optional[int]:
    """Convert an impact-type label into its internal identifier.

    Args:
        label: Either the string "adverse" or "positive" (case-sensitive).

    Returns:
        The surrogate key for the requested impact type, or ``None`` if the
        label is not recognised.
    """

    return get_impact_type_id(label)


@make_tool
def get_impact_amount_tool(risk_id: int, year_id: int, impact_type_id: int) -> Optional[int]:
    """Retrieve the signed amount (in millions) for a specific fact record.

    Args:
        risk_id: Surrogate key of the risk category (use ``get_risk_id`` to
            obtain).
        year_id: Surrogate key of the calendar year (use ``get_year_id``).
        impact_type_id: Surrogate key of the impact type (use
            ``get_impact_type_id``).

    Returns:
        The signed integer amount (millions of USD) for the given triple, or
        ``None`` if no matching record exists.
    """

    return get_impact_amount(risk_id, year_id, impact_type_id)


# 𝗗𝗶𝘀𝘁𝗿𝗮𝗰𝘁𝗼𝗿 – not required by the optimal solution but exposed to the agent
@make_tool
def list_top_positive_impacts_tool(limit: int = 5) -> List[Tuple[str, int, int]]:  # type: ignore[override]
    """Return the largest *positive* impacts in the dataset.

    Args:
        limit: Maximum number of records to return (default **5**).

    Returns:
        A list of tuples ``(risk_name, year, amount)`` sorted by descending
        *amount*.  This helper is mostly a decoy for the evaluation task.
    """

    return list_top_positive_impacts(limit)

###############################################################################
# Helper to construct the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all available tools.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the chosen LLM provider.
        api_base: Optional custom API base URL.

    Returns:
        An instantiated ``ToolCallingAgent`` ready to be run.
    """

    all_tools = [
        get_risk_id_tool,
        list_all_risk_names_tool,
        get_year_id_tool,
        list_available_years_tool,
        get_impact_type_id_tool,
        get_impact_amount_tool,
        list_top_positive_impacts_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep stdout clean; verbose JSON saved separately
        return_full_result=True,
    )
    return agent

###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()
    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
