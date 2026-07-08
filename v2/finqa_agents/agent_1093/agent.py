import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (LLM + agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the evaluation harness is expected to have smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent.py. Install via `pip install smolagents`.\n"
        + str(exc)
    )

# ---------------------------------------------------------------------------
# Business-domain helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_long_term_periods,
    map_period_label_to_code,
    get_long_term_commitment_amount,
    get_commitments_total,
    get_yearly_commitment,
    list_vendor_names,
    get_fx_rate,
)

###############################################################################
#  Wrap the concrete Python functions with the `@tool` decorator so the agent  #
#  can call them.  Each docstring **must** provide an "Args:" section listing  #
#  every parameter; otherwise smolagents cannot derive a JSON schema.          #
###############################################################################

@make_tool
def list_long_term_periods_tool() -> List[str]:
    """Return all human-readable labels that identify long-term commitment buckets.

    Returns:
        A list of strings such as `["thereafter", "beyond_2030", ...]`.
    """
    return list_long_term_periods()


@make_tool
def map_period_label_to_code_tool(label: str) -> str:
    """Translate a human-readable period label to the internal code.

    Args:
        label: The human-readable period label (for example, ``"thereafter"``).

    Returns:
        The internal ``period_code`` string used inside the database (for example, ``"LT1"``).
    """
    return map_period_label_to_code(label)


@make_tool
def get_long_term_commitment_amount_tool(period_code: str) -> float:
    """Return the dollar amount of purchase commitments for a long-term bucket.

    Args:
        period_code: The internal period code obtained from ``map_period_label_to_code_tool``.

    Returns:
        Commitment amount expressed in **millions** of U.S. dollars.
    """
    return get_long_term_commitment_amount(period_code)


@make_tool
def get_commitments_total_tool(category: str = "enforceable_total") -> float:
    """Return the aggregate total of enforceable purchase commitments.

    Args:
        category: Disclosure category for which the total is requested.  Defaults to
            ``"enforceable_total"`` which corresponds to the grand total in the SEC filing.

    Returns:
        Grand-total amount expressed in **millions** of U.S. dollars.
    """
    return get_commitments_total(category)


# ---------------------------------------------------------------------------
#  Supplementary / distraction tools (also listed in the system prompt)
# ---------------------------------------------------------------------------

@make_tool
def get_yearly_commitment_tool(year: int) -> float:
    """Return the commitment amount allocated to a specific fiscal year (2016-2020).

    Args:
        year: Four-digit fiscal year (e.g., ``2018``).

    Returns:
        Commitment amount for the requested year, in millions of U.S. dollars.
    """
    return get_yearly_commitment(year)


@make_tool
def list_vendor_names_tool() -> List[str]:
    """List the names of all vendors contained in the database (noise tool).

    Returns:
        A list with supplier names.
    """
    return list_vendor_names()


@make_tool
def get_fx_rate_tool(date: str, currency: str) -> float:
    """Retrieve a historical FX rate (noise tool).

    Args:
        date: Calendar date in ISO ``YYYY-MM-DD`` format (e.g., ``"2015-06-30"``).
        currency: ISO 3-letter currency code (e.g., ``"EUR"``).

    Returns:
        The FX rate as a floating-point number.
    """
    return get_fx_rate(date, currency)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all wrapped tools."""

    tool_objects = [
        list_long_term_periods_tool,
        map_period_label_to_code_tool,
        get_long_term_commitment_amount_tool,
        get_commitments_total_tool,
        get_yearly_commitment_tool,
        list_vendor_names_tool,
        get_fx_rate_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # ensures tool traces appear in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – adheres to the contract defined in the task description.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the purchase-commitments QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if set in env)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="Plain-text file that will contain the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # result is an AgentFinish
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert message objects (pydantic) to plain dicts for JSON serialisation
    messages_serialised = [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages]
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": messages_serialised}, indent=2))


if __name__ == "__main__":
    main()
