import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – handled at runtime
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (real logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents
    list_period_ids_for_fiscal_year,
    get_period_start_date,
    sum_public_shares_in_period,
    list_public_program_ids,
    get_purchase_price_per_share,
)

###############################################################################
# Wrapped tool functions – **the only interface** visible to the LLM agent.
# Each wrapper contains a docstring with explicit *Args* / *Returns* sections so
# that `smolagents` can auto-generate JSON schemas without errors.
###############################################################################


@_make_tool
def list_period_ids_for_fiscal_year_tool(year: int) -> List[int]:
    """Return the IDs of calendar periods that belong to *year*.

    Args:
        year: Fiscal year for which to retrieve period IDs (e.g., ``2006``).

    Returns:
        A list of integer IDs, ordered chronologically by their start date.
    """
    return list_period_ids_for_fiscal_year(year)


@_make_tool
def get_period_start_date_tool(period_id: int) -> str:
    """Return the ISO start-date (YYYY-MM-DD) of a calendar period.

    Args:
        period_id: Integer identifier of the calendar period.

    Returns:
        The start date as a string in ``YYYY-MM-DD`` format.
    """
    return get_period_start_date(period_id)


@_make_tool
def sum_public_shares_in_period_tool(period_id: int) -> int:
    """Return shares repurchased via *publicly announced* programmes in a period.

    Args:
        period_id: Calendar-period ID for which to aggregate shares.

    Returns:
        Total number of shares (integer) purchased under publicly announced
        programmes during the specified period.
    """
    return sum_public_shares_in_period(period_id)


###############################################################################
# 🪤  Supplementary / distraction tools – NOT required for optimal reasoning
###############################################################################


@_make_tool
def list_public_program_ids_tool() -> List[int]:
    """Return the IDs of every repurchase programme that was publicly announced.

    Returns:
        A list of integer programme IDs.
    """
    return list_public_program_ids()


@_make_tool
def get_purchase_price_per_share_tool(purchase_id: int) -> Optional[float]:
    """Return the execution price per share for a given purchase (noise).

    Args:
        purchase_id: Identifier of the individual purchase record.

    Returns:
        Price per share as a float, or ``None`` if not available.
    """
    return get_purchase_price_per_share(purchase_id)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to our wrappers.

    Args:
        model_name: OpenAI chat-model name (default ``gpt-3.5-turbo-0613``).
        api_key:    OpenAI API key.
        api_base:   Optional custom base URL for the OpenAI-compatible endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to answer the task.
    """

    tool_objects: List[Tool] = [
        list_period_ids_for_fiscal_year_tool,
        get_period_start_date_tool,
        sum_public_shares_in_period_tool,
        # decoys
        list_public_program_ids_tool,
        get_purchase_price_per_share_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Keep detailed logs for grading/debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – mirrors the spec in the task description
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-enabled agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the Motorola buy-back QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and execute
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
