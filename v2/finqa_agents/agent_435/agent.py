import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it via\n"
        "      pip install smolagents\n"
        "before running."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_repurchase_programs,
    get_transactions_for_program,
    calculate_cash_for_transactions,
    dollars_to_millions,
    # --- decoys ------------------------------------------------------------
    get_warrant_exercises_between,
    get_program_remaining_authorization,
)

###############################################################################
# 1.  Wrap the Python functions with @smol_tool so that *smolagents* can      #
#     expose them to the language model.  Each wrapper must contain          #
#     docstrings that explicitly document **all** parameters, because        #
#     smolagents parses the docstring to build a JSON schema for the tool.   #
###############################################################################


@smol_tool
def find_repurchase_programs_tool(start_announcement: str, end_announcement: str) -> List[Dict]:
    """Retrieve share-repurchase programmes announced inside a date window.

    Args:
        start_announcement: Inclusive lower-bound for the announcement date
            (accepts ISO ``YYYY-MM-DD`` or US ``MM/DD/YY``).
        end_announcement: Inclusive upper-bound for the announcement date
            (same accepted formats as *start_announcement*).

    Returns:
        A list of dictionaries, one per matching programme.  Each dict has
        at least the keys ``program_id``, ``announcement_date``,
        ``authorization_amount_mm`` and ``description``.
    """
    return find_repurchase_programs(start_announcement, end_announcement)


@smol_tool
def get_transactions_for_program_tool(program_id: int, start_date: str, end_date: str) -> List[Dict]:
    """Return individual share-repurchase transactions for a programme.

    Args:
        program_id: The identifier of the repurchase programme returned by
            :pyfunc:`find_repurchase_programs_tool`.
        start_date: Inclusive start of the window for transaction *trade_date*.
        end_date: Inclusive end of the window for transaction *trade_date*.

    Returns:
        A list of dictionaries where each element contains ``trade_date``,
        ``shares_purchased`` and ``price_per_share``.
    """
    return get_transactions_for_program(program_id, start_date, end_date)


@smol_tool
def calculate_cash_for_transactions_tool(txns: List[Dict]) -> float:
    """Aggregate *txns* (list of transaction dicts) into total cash outlay.

    Args:
        txns: A list obtained from
            :pyfunc:`get_transactions_for_program_tool`.  Each item must have
            ``shares_purchased`` and ``price_per_share``.

    Returns:
        The total cash spent (plain USD) for the provided transactions.
    """
    return calculate_cash_for_transactions(txns)


@smol_tool
def dollars_to_millions_tool(amount_dollars: float, ndigits: int = 1) -> float:
    """Convert a dollar amount into millions.

    Args:
        amount_dollars: The amount in plain USD.
        ndigits: The number of decimal places to keep in the result (default
            is **1**, e.g., 23.0).

    Returns:
        The *amount_dollars* expressed in millions, rounded to *ndigits*.
    """
    return dollars_to_millions(amount_dollars, ndigits)

# ------------------------------  Decoy tools  ------------------------------ #


@smol_tool
def get_warrant_exercises_between_tool(start_date: str, end_date: str) -> List[Dict]:
    """Return warrant-exercise data inside the specified date window.

    Args:
        start_date: Inclusive lower date bound.
        end_date: Inclusive upper date bound.

    Returns:
        A list of warrant-exercise dictionaries.  ***This tool is irrelevant
        for answering the target question; it is included to increase the
        branching factor.***
    """
    return get_warrant_exercises_between(start_date, end_date)


@smol_tool
def get_program_remaining_authorization_tool(program_id: int) -> float:
    """Return remaining authorisation capacity for *program_id* (millions).

    Args:
        program_id: Identifier of a share-repurchase programme.

    Returns:
        The unused portion of the programme's authorisation, in millions of
        USD.  This information is a decoy for the current task.
    """
    return get_program_remaining_authorization(program_id)


###############################################################################
# 2. Helper – build a ToolCallingAgent                                       #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: The chat-model identifier understood by *OpenAIModel*.
        api_key: OpenAI API key.  If ``None``, *smolagents* will look for the
            ``OPENAI_API_KEY`` environment variable.
        api_base: Optional override for the OpenAI API base URL.

    Returns:
        A configured :class:`smolagents.ToolCallingAgent` instance.
    """
    tool_objs = [
        find_repurchase_programs_tool,
        get_transactions_for_program_tool,
        calculate_cash_for_transactions_tool,
        dollars_to_millions_tool,
        # ---- decoys ------------------------------------------------------
        get_warrant_exercises_between_tool,
        get_program_remaining_authorization_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# 3. CLI entry-point                                                         #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the stock-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # ------------------------------------------------------------------
    # Persist the plain answer
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # ------------------------------------------------------------------
    # Persist a verbose JSON with reasoning / tool-call history
    # ------------------------------------------------------------------
    verbose_payload: Dict[str, Any] = {"output": run_result.output}
    if hasattr(run_result, "steps"):
        verbose_payload["steps"] = run_result.steps  # type: ignore[attr-defined]
    if hasattr(run_result, "messages"):
        verbose_payload["messages"] = [str(m) for m in run_result.messages]  # type: ignore[attr-defined]

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()