import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# smolagents imports (the evaluation environment is expected to have them)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    describe_quarter_by_end_date as _describe_quarter_by_end_date,
    list_months_for_quarter as _list_months_for_quarter,
    total_shares_repurcased_for_month as _total_shares_repurcased_for_month,
    total_shares_repurcased_for_quarter as _total_shares_repurcased_for_quarter,
    floor_average as _floor_average,
    list_dividend_payments_between as _list_dividend_payments_between,
)

###############################################################################
#                       Thin wrappers exposed as *Tools*                     #
###############################################################################
# NOTE:  smolagents automatically inspects each function's docstring to build
#        the JSON schema that the model must follow.  Therefore each parameter
#        **must** be documented in an "Args:" section (Google-style) so that
#        the library can parse it successfully.
###############################################################################


@make_tool
def describe_quarter_by_end_date(end_date: str) -> Dict[str, Any]:
    """Look up a fiscal quarter that ends on the given date.

    Args:
        end_date: Quarter end-date in ISO format (YYYY-MM-DD), e.g. "2016-12-31".

    Returns:
        A dictionary with keys ``id``, ``label``, ``start_date``, ``end_date``
        describing the quarter, or *None* if no match exists.
    """
    return _describe_quarter_by_end_date(end_date)


@make_tool
def list_months_for_quarter(quarter_id: int) -> List[Dict[str, Any]]:
    """List the fiscal months that compose a quarter.

    Args:
        quarter_id: Primary-key identifier of the fiscal quarter (obtained from
            ``describe_quarter_by_end_date``).

    Returns:
        A chronologically ordered list where each element is a dict with keys
        ``id``, ``label``, ``start_date``, ``end_date``.
    """
    return _list_months_for_quarter(quarter_id)


@make_tool
def total_shares_repurcased_for_month(month_id: int) -> int:
    """Return total shares repurchased during a fiscal month.

    Args:
        month_id: Primary-key id of the fiscal month.

    Returns:
        Total number of shares repurchased in that month.  If no transactions
        exist the function returns 0.
    """
    return _total_shares_repurcased_for_month(month_id)


@make_tool
def total_shares_repurcased_for_quarter(quarter_id: int) -> int:
    """Return aggregate repurchases for an entire quarter.

    Args:
        quarter_id: Primary-key id of the fiscal quarter.

    Returns:
        Total number of shares repurchased across all months in the quarter.
    """
    return _total_shares_repurcased_for_quarter(quarter_id)


@make_tool
def floor_average(int_list: List[int]) -> Optional[int]:
    """Compute the *floor-division* average of the supplied integers.

    Args:
        int_list: A list of integers.

    Returns:
        The integer result of ``sum(int_list) // len(int_list)`` or *None* if
        the list is empty.
    """
    return _floor_average(int_list)


# Distractor tool -------------------------------------------------------------
@make_tool
def list_dividend_payments_between(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Return dividend-payment information (irrelevant to the target question).

    Args:
        start_date: Inclusive *record_date* lower bound (YYYY-MM-DD).
        end_date:   Inclusive *record_date* upper bound (YYYY-MM-DD).

    Returns:
        A list of dicts – each with keys ``record_date``, ``payment_date``,
        ``cash_amount`` – for payments whose record date falls in the range.
    """
    return _list_dividend_payments_between(start_date, end_date)


###############################################################################
#                           Build the ToolCallingAgent                        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the LLM agent wired to our domain tools.

    Args:
        model_name:  Model identifier understood by ``smolagents`` (e.g. GPT-3.5).
        api_key:     API key for the model provider, if required.
        api_base:    Alternative base URL for the API, if applicable.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """
    tool_registry = [
        describe_quarter_by_end_date,
        list_months_for_quarter,
        total_shares_repurcased_for_month,
        total_shares_repurcased_for_quarter,
        floor_average,
        list_dividend_payments_between,  # intentional distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the full reasoning transcript")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
