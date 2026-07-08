import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided at evaluation time
    raise ImportError(
        "The 'smolagents' package is required for running the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_company_id,
    get_declared_amount,
    list_payment_batches,
    get_batch_tranche_amounts,
    sum_numbers,
    calculate_ratio,
    ratio_to_percentage,
    format_percentage,
    get_latest_equity_issuance,  # distraction / noisy tool
)

###############################################################################
# Tool wrappers – *every* wrapper has a fully-specified Google-style docstring
# so that smolagents can derive a correct JSON schema for function calling.  #
###############################################################################


@make_tool
def resolve_company_id_tool(company_name: str) -> int:
    """Return the numeric identifier used internally for a company name.

    Args:
        company_name: The exact name of the company (e.g., "The Hartford").

    Returns:
        The integer ``company_id`` that uniquely identifies the company in the
        database.
    """
    return resolve_company_id(company_name)


@make_tool
def get_declared_amount_tool(company_id: int, year: int) -> float:
    """Fetch the total dividends *declared* by a company in a given fiscal year.

    Args:
        company_id: The internal numeric identifier of the company.
        year: Four-digit calendar year (e.g., 2004).

    Returns:
        The amount of dividends declared (in USD millions).
    """
    return get_declared_amount(company_id, year)


@make_tool
def list_payment_batches_tool(company_id: int, year: int) -> List[int]:
    """List every payment-batch ID for the specified company and fiscal year.

    Args:
        company_id: Internal numeric identifier of the company.
        year: Four-digit calendar year that the dividend relates to.

    Returns:
        A list of integer IDs, one per payment batch.
    """
    return list_payment_batches(company_id, year)


@make_tool
def get_batch_tranche_amounts_tool(batch_id: int) -> List[float]:
    """Retrieve the tranche amounts inside a particular payment batch.

    Args:
        batch_id: Primary-key ID of the payment batch.

    Returns:
        A list of floats – each element is the amount paid in that tranche.
    """
    return get_batch_tranche_amounts(batch_id)


@make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Sum up numeric values.

    Args:
        values: A list of floats.

    Returns:
        The arithmetic sum of all values in the list.
    """
    return sum_numbers(values)


@make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute a ratio given a numerator and a denominator.

    Args:
        numerator: The dividend of the division.
        denominator: The divisor (must be non-zero).

    Returns:
        ``numerator / denominator`` as a float.
    """
    return calculate_ratio(numerator, denominator)


@make_tool
def ratio_to_percentage_tool(ratio: float) -> float:
    """Convert a ratio (e.g., 0.982) into a percentage value (e.g., 98.2).

    Args:
        ratio: Numeric ratio between 0 and 1 (or more, theoretically).

    Returns:
        The percentage value on a 0–100 scale.
    """
    return ratio_to_percentage(ratio)


@make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage as a string with one decimal place.

    Args:
        value: The percentage value to format, e.g., 98.2.

    Returns:
        A human-readable string, e.g., "98.2%".
    """
    return format_percentage(value)


# -------------------------- noisy / decoy tool ---------------------------
@make_tool
def get_latest_equity_issuance_tool(company_id: int) -> Dict[str, Any]:
    """Return information about the company's most recent equity issuance.

    This tool exists only as a distraction – it is *not* needed to solve the
    dividend question.

    Args:
        company_id: Internal numeric identifier of the company.

    Returns:
        A dictionary with keys ``issue_date``, ``shares`` and ``price``.
    """
    return get_latest_equity_issuance(company_id)


###############################################################################
# Utility – build the ToolCallingAgent                                       #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent instance wired to the full tool registry.

    Args:
        model_name: Chat-model identifier to use (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (OpenAI-compatible).
        api_base:   Optional custom API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run.
    """

    tool_registry = [
        resolve_company_id_tool,
        get_declared_amount_tool,
        list_payment_batches_tool,
        get_batch_tranche_amounts_tool,
        sum_numbers_tool,
        calculate_ratio_tool,
        ratio_to_percentage_tool,
        format_percentage_tool,
        get_latest_equity_issuance_tool,  # distraction tool
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:
    """Execute the agent with the provided system prompt and CLI arguments."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)  # ToolAgentResult when return_full_result=True
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs for the grader / debugging
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
