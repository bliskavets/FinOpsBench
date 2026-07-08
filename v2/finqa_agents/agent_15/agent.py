import argparse
import json
from pathlib import Path
from typing import List, Optional, Any, Dict

# ---------------------------------------------------------------------------
# External dependency (smolagents) ------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – ensured in evaluation image
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n"
        "    pip install smolagents\n"
        "before executing agent.py."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in tools_augmented.py) ----
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_types,
    list_reorganization_components,
    get_component_amount_millions,
    get_reorganization_total_millions,
    get_interest_expense_total_millions,  # ← intentional distractor
)

###############################################################################
# Tool wrappers – each is exposed to the LLM via the @tool decorator          #
###############################################################################


@tool
def list_statement_types_tool(year: int) -> List[str]:
    """Return every statement type that exists for *year*.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A list of statement-type strings such as ``[\"reorganization_items\",\n        \"interest_expense\"]``.
    """

    return list_statement_types(year)


@tool
def list_reorganization_components_tool(year: int) -> List[str]:
    """List components that comprise the *reorganization_items* statement.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A list of component descriptions (strings) that appear within the
        airline’s *reorganization_items* statement for the supplied year.
    """

    return list_reorganization_components(year)


@tool
def get_component_amount_millions_tool(year: int, statement_type: str, component_keyword: str) -> Optional[float]:
    """Fetch the amount (in millions of USD) booked for a given component.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).
        statement_type: Statement category, e.g. ``"reorganization_items"``.
        component_keyword: Sub-string (case-insensitive) appearing in the full
            component description – for example ``"labor-related deemed"``.

    Returns:
        The numeric amount recorded for the component (float, *millions* of
        USD), or ``None`` if the component cannot be found.
    """

    return get_component_amount_millions(year, statement_type, component_keyword)


@tool
def get_reorganization_total_millions_tool(year: int) -> Optional[float]:
    """Return the *total* of the *reorganization_items* statement.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        Float representing the total amount (in millions of USD) or ``None`` if
        the statement does not exist.
    """

    return get_reorganization_total_millions(year)


@tool
def get_interest_expense_total_millions_tool(year: int) -> Optional[float]:
    """(Decoy) Return the total of the *interest_expense* statement.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Float of the interest-expense total (in millions of USD) or ``None`` if
        the statement does not exist for the given year.  This information is
        *not required* to answer the target question.
    """

    return get_interest_expense_total_millions(year)


###############################################################################
# Helper: build a configured ToolCallingAgent                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a tool-calling LLM agent.

    Args:
        model_name: OpenAI / compatible chat-model identifier.
        api_key: Optional API key passed through to the model wrapper.
        api_base: Optional alternate base URL for self-hosted endpoints.

    Returns:
        A *smolagents* ``ToolCallingAgent`` wired to the finance-specific tools.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=[
            list_statement_types_tool,
            list_reorganization_components_tool,
            get_component_amount_millions_tool,
            get_reorganization_total_millions_tool,
            get_interest_expense_total_millions_tool,  # distractor
        ],
        model=model,
        max_steps=12,          # ample yet finite reasoning budget
        verbosity_level=2,     # keep logs readable
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main():  # noqa: D401 – imperative form appropriate for scripts
    """Execute the agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
