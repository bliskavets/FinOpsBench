import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – **smolagents** (provided in evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required at runtime. Install via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Task-specific, DB-backed helper layer (no SQL leaks)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_agreements,
    get_agreement_id,
    list_cost_categories,
    get_category_id,
    list_components,
    get_component_id,
    get_amount_for_component,
    add_amounts,
)

# ---------------------------------------------------------------------------
# Ensure the *augmented* SQLite DB exists with the correct schema.  We remove
# any pre-existing file so that ON-CONFLICT clauses match their UNIQUE keys.
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as _db_gen  # idempotent generator

_DB_PATH = "synthetic_finance.db"
if os.path.exists(_DB_PATH):
    os.remove(_DB_PATH)
_db_gen.create_augmented_database(_DB_PATH)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################


@make_tool
def list_agreements_tool() -> List[str]:
    """Return the names of every commercial agreement present in the system.

    Returns:
        A list of agreement names sorted alphabetically.
    """

    return list_agreements()


@make_tool
def get_agreement_id_tool(name: str) -> int:
    """Translate an agreement *name* into its internal numeric identifier.

    Args:
        name: The human-readable agreement name exactly as stored.

    Returns:
        The unique numeric identifier of the agreement.
    """

    aid = get_agreement_id(name)
    if aid is None:
        raise ValueError(f"Unknown agreement: {name}")
    return aid


@make_tool
def list_cost_categories_tool(agreement_id: int) -> List[str]:
    """List the cost-category names that belong to a specific agreement.

    Args:
        agreement_id: Numeric identifier returned by *get_agreement_id_tool*.

    Returns:
        A list of cost-category names sorted alphabetically.
    """

    return list_cost_categories(agreement_id)


@make_tool
def get_category_id_tool(name: str) -> int:
    """Convert a cost-category *name* into its internal numeric identifier.

    Args:
        name: The exact cost-category name.

    Returns:
        The unique numeric identifier of the cost category.
    """

    cid = get_category_id(name)
    if cid is None:
        raise ValueError(f"Unknown category: {name}")
    return cid


@make_tool
def list_components_tool(category_id: int) -> List[str]:
    """Return all component (fee-type) names inside a cost category.

    Args:
        category_id: Identifier obtained from *get_category_id_tool*.

    Returns:
        A list of component names sorted alphabetically.
    """

    return list_components(category_id)


@make_tool
def get_component_id_tool(name: str) -> int:
    """Translate a component *name* into its internal numeric identifier.

    Args:
        name: The exact component name (e.g., "Transportation Fees").

    Returns:
        The unique numeric identifier of the component.
    """

    cid = get_component_id(name)
    if cid is None:
        raise ValueError(f"Unknown component: {name}")
    return cid


@make_tool
def get_amount_for_component_tool(component_id: int, year: int) -> float:
    """Fetch the monetary amount for a component-and-year pair.

    Args:
        component_id: Identifier from *get_component_id_tool*.
        year: Fiscal year (e.g., 2017).

    Returns:
        Amount in millions of U.S. dollars for that component/year.
    """

    return get_amount_for_component(component_id, year)


@make_tool
def add_amounts_tool(values: List[float]) -> float:
    """Sum several monetary amounts and round to one decimal place.

    Args:
        values: List of monetary figures (each in millions of USD).

    Returns:
        The rounded sum of the input values (one decimal place).
    """

    return add_amounts(values)

###############################################################################
#                           AGENT CONSTRUCTION                               #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to all task-relevant tools.

    Args:
        model_name: Hugging Face / OpenAI chat-model identifier.
        api_key:    API key for the model (if required by backend).
        api_base:   Alternative API base URL (optional).

    Returns:
        Configured ToolCallingAgent instance ready for execution.
    """

    toolset = [
        list_agreements_tool,
        get_agreement_id_tool,
        list_cost_categories_tool,
        get_category_id_tool,
        list_components_tool,
        get_component_id_tool,
        get_amount_for_component_tool,
        add_amounts_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=15,
        verbosity_level=20,  # rich reasoning trace
        return_full_result=True,
    )

###############################################################################
#                               CLI ENTRY-POINT                              #
###############################################################################

def main() -> None:  # noqa: D401 – simple orchestration
    """Run the agent on the supplied system prompt and record its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs for grading / debugging
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,  # chat messages incl. tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
