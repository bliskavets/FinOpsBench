import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – the evaluation environment is expected to have it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n        `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific back-end functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    list_periods,
    get_period_id,
    get_obligation_amount,
    calculate_percentage,
    # Distractors -----------------------------------------------------------
    list_suppliers,
    get_total_contract_value,
)

# ===========================================================================
# Tool wrappers – every callable is decorated with @tool so that the LLM can
# invoke it.  smolagents validates the *Google-style* docstrings: an "Args:"  
# section describing **every** argument and a "Returns:" section are mandatory.
# ===========================================================================

@tool
def list_obligation_categories_tool() -> List[str]:
    """Return the textual names of all obligation categories.

    Returns:
        List[str]: A list like ['lease obligations', 'long-term debt obligations', ...].
    """
    return list_obligation_categories()


@tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable category name to its internal identifier.

    Args:
        category_name (str): A category label exactly as produced by
            :pyfunc:`list_obligation_categories_tool`, e.g. ``"long-term debt obligations"``.

    Returns:
        int: The numeric primary-key for that category inside the database.
    """
    return get_category_id(category_name)


@tool
def list_periods_tool() -> List[str]:
    """Return every period label that appears in the database.

    Returns:
        List[str]: For example ['total', '2006', '2007', '2008', ...].
    """
    return list_periods()


@tool
def get_period_id_tool(period_label: str) -> int:
    """Convert a period label (e.g. ``"2007"``) to its primary-key.

    Args:
        period_label (str): A label obtained from :pyfunc:`list_periods_tool`.

    Returns:
        int: Internal identifier for the requested period.
    """
    return get_period_id(period_label)


@tool
def get_obligation_amount_tool(category_id: int, period_id: int) -> float:
    """Retrieve the monetary amount for a given *category* and *period*.

    Args:
        category_id (int): Internal id of an obligation category (see
            :pyfunc:`get_category_id_tool`).
        period_id (int): Internal id of the accounting period (see
            :pyfunc:`get_period_id_tool`).

    Returns:
        float: Amount in **millions** of U.S. dollars.
    """
    return get_obligation_amount(category_id, period_id)


@tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Format *part / whole* as a percentage string.

    Args:
        part (float): Numerator of the percentage calculation.
        whole (float): Denominator of the calculation. Must be non-zero.
        precision (int, optional): Number of digits after the decimal point. Defaults to 1.

    Returns:
        str: Percentage string, for example ``"30.3%"``.
    """
    return calculate_percentage(part, whole, precision)

# ----------------------------- Distractor tools ---------------------------

@tool
def list_suppliers_tool() -> List[str]:
    """Return the supplier names present in the (irrelevant) procurement tables.

    Returns:
        List[str]: Supplier names. Not useful for the current user question.
    """
    return list_suppliers()


@tool
def get_total_contract_value_tool(supplier_name: str) -> float:
    """Return the total *contract_value* for a supplier (decoy data).

    Args:
        supplier_name (str): Name as returned by :pyfunc:`list_suppliers_tool`.

    Returns:
        float: USD value (millions) of all contracts for that supplier.
    """
    return get_total_contract_value(supplier_name)


# ---------------------------------------------------------------------------
# AGENT CONSTRUCTION
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired with every public tool.

    Args:
        model_name (str): OpenAI / Azure model identifier (e.g. 'gpt-3.5-turbo-0613').
        api_key (str | None): API key (falls back to environment variable if ``None``).
        api_base (str | None): Optional custom endpoint (Azure, local proxy, etc.).

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    exposed_tools = [
        list_obligation_categories_tool,
        get_category_id_tool,
        list_periods_tool,
        get_period_id_tool,
        get_obligation_amount_tool,
        calculate_percentage_tool,
        # Distractors ----------------------------------------------------
        list_suppliers_tool,
        get_total_contract_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=exposed_tools,
        model=model,
        max_steps=12,          # generous limit for this simple problem
        verbosity_level=20,    # include chain-of-thought & tool logs
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the reasoning agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Where JSON with full reasoning / tool calls will be stored")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()