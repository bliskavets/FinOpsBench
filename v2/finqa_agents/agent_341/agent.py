import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Ensure it is installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_periods,
    get_amount_for_category_period,
    filter_categories_by_kind,
    get_debt_issuances,
)

###############################################################################
#                                TOOL WRAPPERS                               #
###############################################################################


@_make_tool
def list_categories_tool() -> List[Dict[str, Any]]:
    """Return every contractual-obligation category that exists in the database.

    Returns:
        list[dict]: Each element contains the keys ``id``, ``name`` and ``kind``.
    """
    return list_categories()


@_make_tool
def list_periods_tool() -> List[Dict[str, Any]]:
    """Return the timing buckets used in the disclosure table.

    Returns:
        list[dict]: Each element contains ``id``, ``label``, ``start_year`` and
            ``end_year``.
    """
    return list_periods()


@_make_tool
def get_amount_for_category_period_tool(category_id: int, period_id: int) -> float:
    """Return the monetary amount (in millions USD) for a table cell.

    Args:
        category_id (int): Primary-key identifier of the contractual-obligation
            category (see :func:`list_categories_tool`).
        period_id (int): Primary-key identifier of the period bucket (see
            :func:`list_periods_tool`).

    Returns:
        float: Dollar amount, expressed in **millions** of USD, stored at the
        specified ``<category, period>`` cell.
    """
    return get_amount_for_category_period(category_id, period_id)


# ---------------------------- Supplementary tools ----------------------------


@_make_tool
def filter_categories_by_kind_tool(kind: str) -> List[Dict[str, Any]]:
    """Utility helper that filters categories by their ``kind`` column.

    Args:
        kind (str): Filter string (e.g., ``"debt"``).

    Returns:
        list[dict]: Each element has keys ``id`` and ``name`` for the matching
        categories.
    """
    return filter_categories_by_kind(kind)


@_make_tool
def get_debt_issuances_tool(limit: int = 10) -> List[Dict[str, Any]]:
    """Return recent debt-issuance records (primarily a distractor).

    Args:
        limit (int, optional): Maximum number of records to return. Defaults to
            10.

    Returns:
        list[dict]: Each dict contains ``issue_date``, ``principal``,
        ``coupon_rate`` and ``maturity_year``.
    """
    return get_debt_issuances(limit)

###############################################################################
#                              AGENT CREATION                                #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a :class:`ToolCallingAgent` wired to the wrappers."""

    tools = [
        list_categories_tool,
        list_periods_tool,
        get_amount_for_category_period_tool,
        filter_categories_by_kind_tool,
        get_debt_issuances_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,       # generous yet bounded
        verbosity_level=20, # include reasoning chain for debugging
        return_full_result=True,
    )

###############################################################################
#                              CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key.")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom OpenAI base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    run_result = agent.run(system_prompt)

    # The smolagents API may return either a plain string or a RunResult object.
    if hasattr(run_result, "output"):
        final_answer = str(run_result.output).strip()
        messages = getattr(run_result, "messages", None)
        tool_calls = getattr(run_result, "tool_calls", None)
    else:
        final_answer = str(run_result).strip()
        messages = None
        tool_calls = None

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {"answer": final_answer}
    if messages is not None:
        verbose_payload["messages"] = messages
    if tool_calls is not None:
        verbose_payload["tool_calls"] = tool_calls

    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
