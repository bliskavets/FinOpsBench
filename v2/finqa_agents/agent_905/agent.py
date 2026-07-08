import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_operating_lease_payment_by_year_id,
    get_category_id,
    get_total_future_payments_for_category,
    # Distractors – intentionally *not* required for the optimal plan
    get_finance_lease_payment_by_year_id,
    list_all_year_labels,
    list_lease_categories,
    get_notes_receivable,
)

###############################################################################
# 1️⃣  Wrap raw Python helpers with @tool so the LLM can invoke them
###############################################################################

@smol_tool
def get_year_id_tool(year_label: str) -> Optional[int]:
    """Translate a year label into its internal database identifier.

    Args:
        year_label: The textual year (e.g. "2016", "thereafter").

    Returns:
        The integer *id* associated with the supplied ``year_label`` or
        ``None`` if the year does not exist in the database.
    """
    return get_year_id(year_label)


@smol_tool
def get_operating_lease_payment_by_year_id_tool(year_id: int) -> Optional[int]:
    """Return the operating-lease payment for a given *year_id*.

    Args:
        year_id: Internal identifier obtained from ``get_year_id_tool``.

    Returns:
        The operating-lease payment (in thousands of USD) for the given year
        or ``None`` if no record exists.
    """
    return get_operating_lease_payment_by_year_id(year_id)


@smol_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Translate a lease *category* name into its internal identifier.

    Args:
        category_name: Category label such as "operating" or "finance".

    Returns:
        The integer identifier for the category or ``None`` if not found.
    """
    return get_category_id(category_name)


@smol_tool
def get_total_future_payments_for_category_tool(category_id: int) -> Optional[int]:
    """Return the aggregate minimum future payments for a lease category.

    Args:
        category_id: The identifier obtained from ``get_category_id_tool``.

    Returns:
        Total minimum future payments (in thousands of USD) for the given
        category, or ``None`` if no entry exists.
    """
    return get_total_future_payments_for_category(category_id)

###############################################################################
# Distractor tools – present to add noise for the language model
###############################################################################

@smol_tool
def get_finance_lease_payment_by_year_id_tool(year_id: int) -> Optional[int]:
    """(Distractor) Finance-lease payment for the given *year_id*.

    Args:
        year_id: Internal year identifier.

    Returns:
        Finance-lease payment amount (in thousands of USD) or ``None``.
    """
    return get_finance_lease_payment_by_year_id(year_id)


@smol_tool
def list_all_year_labels_tool() -> List[str]:
    """List every year label present in the database.

    Returns:
        A list of textual year labels sorted in ascending order.
    """
    return list_all_year_labels()


@smol_tool
def list_lease_categories_tool() -> List[str]:
    """Return the names of all lease categories.

    Returns:
        A list of category names (e.g. ["capital", "finance", "operating"]).
    """
    return list_lease_categories()


@smol_tool
def get_notes_receivable_tool():
    """(Irrelevant) Retrieve the contents of the *notes_receivable* table.

    Returns:
        A list of tuples with ``(counterparty, principal, rate)``.
    """
    return get_notes_receivable()

###############################################################################
# 2️⃣  Helper to construct the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent with every tool defined in this file.

    Args:
        model_name: Chat-model identifier, e.g. ``gpt-3.5-turbo-0613``.
        api_key:    API key for the model provider (if required).
        api_base:   Optional custom base URL for the API provider.

    Returns:
        A configured ``ToolCallingAgent`` ready for use.
    """

    all_tools = [
        get_year_id_tool,
        get_operating_lease_payment_by_year_id_tool,
        get_category_id_tool,
        get_total_future_payments_for_category_tool,
        # Distractors
        get_finance_lease_payment_by_year_id_tool,
        list_all_year_labels_tool,
        list_lease_categories_tool,
        get_notes_receivable_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,        # ample room for multi-hop chains
        verbosity_level=0,   # keep stdout clean; verbose trace saved separately
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  Command-line entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM-powered finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file where the agent's reasoning trace will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 📝  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 🤖  Build & run agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 💾  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
