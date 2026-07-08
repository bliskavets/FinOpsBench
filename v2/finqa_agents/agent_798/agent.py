import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_obligation_id,
    get_obligation_master_data,
    get_repayment_schedule,
    get_bucket_amount,
    list_obligations_by_category,
    get_market_sentiment,
)

# ─────────────────────────────────────────────────────────────────────────────
#  Wrap helper functions as *smolagents* Tool objects
# ─────────────────────────────────────────────────────────────────────────────


@_tool
def find_obligation_id_tool(obligation_name: str) -> int:  # noqa: D401
    """Return the numeric obligation_id for a named obligation.

    Args:
        obligation_name: Human-readable obligation name (e.g., "long-term debt").

    Returns:
        Internal integer identifier representing the obligation inside the DB.
    """
    return find_obligation_id(obligation_name)


@_tool
def get_obligation_master_data_tool(obligation_id: int) -> Dict[str, Any]:  # noqa: D401
    """Fetch master data (name, category, total amount) for an obligation.

    Args:
        obligation_id: ID returned by *find_obligation_id_tool*.

    Returns:
        Dict with keys ``name`` (str), ``category`` (str), ``total_amt`` (int).
    """
    return get_obligation_master_data(obligation_id)


@_tool
def get_repayment_schedule_tool(obligation_id: int) -> Dict[str, int]:  # noqa: D401
    """Return the bucketed repayment schedule for an obligation.

    Args:
        obligation_id: Obligation ID.

    Returns:
        Mapping ``bucket_label -> amount`` (int, thousands USD).
    """
    return get_repayment_schedule(obligation_id)


@_tool
def get_bucket_amount_tool(obligation_id: int, bucket_label: str) -> int:  # noqa: D401
    """Return the amount in a single repayment bucket.

    Args:
        obligation_id: Obligation ID.
        bucket_label: Bucket identifier (e.g., "LT1Y").

    Returns:
        Amount scheduled in the specified bucket (int, thousands USD).
    """
    return get_bucket_amount(obligation_id, bucket_label)


# Supplementary / distraction tools --------------------------------------------------

@_tool
def list_obligations_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List obligation names that belong to a given category.

    Args:
        category: Category like ``debt`` or ``lease``.

    Returns:
        List of obligation names.
    """
    return list_obligations_by_category(category)


@_tool
def get_market_sentiment_tool(as_of: str) -> float:  # noqa: D401
    """Return a sentiment index for the given date (decoy information).

    Args:
        as_of: Date in ``YYYY-MM-DD`` format.

    Returns:
        Sentiment index (float).
    """
    return get_market_sentiment(as_of)


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to all defined tools."""

    tool_objects = [
        find_obligation_id_tool,
        get_obligation_master_data_tool,
        get_repayment_schedule_tool,
        get_bucket_amount_tool,
        list_obligations_by_category_tool,
        get_market_sentiment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity aids debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script, not a tutorial
    parser = argparse.ArgumentParser(description="Run the contractual-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var if omitted)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and invoke the LLM
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # Ensure we have a string for persistence / comparison
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()