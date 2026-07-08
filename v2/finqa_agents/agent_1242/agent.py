import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_buckets,
    bucket_label_to_id,
    get_sponsorship_payment,
    get_total_minimum_sponsorship_payments,
    # Distractors – imported intentionally but *not* required for the solution
    get_incentive_payment,                 # noqa: F401 – decoy
    list_all_contracts,                    # noqa: F401 – decoy
    get_total_incentive_sponsorship_payments,  # noqa: F401 – decoy
)

###############################################################################
# 1.  Deterministic branch ("mock" model)                                     #
###############################################################################

def _deterministic_answer() -> str:
    """Return the correct answer without any LLM calls.

    This mirrors the multi-hop reasoning path an LLM agent is expected to
    follow, but executes it directly in Python so that the environment can be
    tested without API calls when ``--model_name mock`` is used.
    """

    # 1️⃣  Discover bucket labels
    labels = list_payment_buckets()

    # 2️⃣  Keep labels that are exactly four-digit years, sort ascending, then
    #      take the earliest three → these are the "next three years".
    years_sorted = sorted(int(lbl) for lbl in labels if lbl.isdigit() and len(lbl) == 4)
    if len(years_sorted) < 3:
        raise RuntimeError("Database must contain at least three single-year buckets")
    target_years = years_sorted[:3]

    # 3️⃣  Sum minimum sponsorship payments for those years (numerator)
    numerator = 0
    for year in target_years:
        bid = bucket_label_to_id(str(year))
        numerator += get_sponsorship_payment(bid, payment_type="minimum")

    # 4️⃣  Denominator – grand total of minimum sponsorship payments
    denominator = get_total_minimum_sponsorship_payments()

    # 5️⃣  Percentage with one decimal place
    pct = round((numerator / denominator) * 100, 1)
    return f"{pct}%"

###############################################################################
# 2.  LLM branch (huggingface *smolagents*)                                   #
###############################################################################

try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – smolagents is available in eval env
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    def _make_tool(f):  # type: ignore
        return f

# ---------------------------------------------------------------------------
# Tool wrappers – rich docstrings so *smolagents* can autogenerate JSON schema
# ---------------------------------------------------------------------------

@_make_tool
def list_payment_buckets_tool() -> List[str]:
    """Return every time-bucket label stored in the database (e.g., "2017")."""
    return list_payment_buckets()


@_make_tool
def bucket_label_to_id_tool(bucket_label: str) -> int:
    """Translate a bucket *label* into its internal integer ID.

    Args:
        bucket_label: Human-readable label of the bucket (e.g., "2018").

    Returns:
        The database's internal numeric identifier for the given bucket.
    """
    return bucket_label_to_id(bucket_label)


@_make_tool
def get_sponsorship_payment_tool(bucket_id: int, payment_type: str = "minimum") -> int:
    """Return the sponsorship-payment amount for a bucket / payment-type pair.

    Args:
        bucket_id: The internal numeric identifier of the bucket.
        payment_type: Type of payment to retrieve ("minimum" or "incentive").

    Returns:
        Monetary amount *in thousands of U.S. dollars* for the specified pair.
    """
    return get_sponsorship_payment(bucket_id, payment_type)


@_make_tool
def get_total_minimum_sponsorship_payments_tool() -> int:
    """Return the grand total of minimum sponsorship payments (thousands USD)."""
    return get_total_minimum_sponsorship_payments()

# ---- Distractor tools -----------------------------------------------------

@_make_tool
def get_incentive_payment_tool(bucket_label: str) -> int:  # noqa: D401
    """Return the *incentive* payment amount for the specified bucket label.

    Args:
        bucket_label: Human-readable bucket label (e.g., "2020").

    Returns:
        Incentive-type payment amount in thousands of U.S. dollars.
    """
    return get_incentive_payment(bucket_label)


@_make_tool
def list_all_contracts_tool() -> List[dict]:  # noqa: D401
    """Return all (fictional) endorsement contracts stored in the database."""
    return list_all_contracts()


@_make_tool
def get_total_incentive_sponsorship_payments_tool() -> int:  # noqa: D401
    """Return the grand total of *incentive* sponsorship payments (decoy)."""
    return get_total_incentive_sponsorship_payments()


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent when a real LLM should be used
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None or OpenAIModel is None:
        raise ImportError("The 'smolagents' package is required for LLM execution.")

    tools = [
        list_payment_buckets_tool,
        bucket_label_to_id_tool,
        get_sponsorship_payment_tool,
        get_total_minimum_sponsorship_payments_tool,
        # Distractors intentionally included
        get_incentive_payment_tool,
        list_all_contracts_tool,
        get_total_incentive_sponsorship_payments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
    return ToolCallingAgent(tools=tools, model=model, max_steps=10, verbosity_level=20, return_full_result=True)

###############################################################################
# 3.  Utility – serialise chat messages for verbose logging                   #
###############################################################################

def _serialise_messages(raw_messages) -> List[Dict[str, Any]]:
    """Convert ChatMessage objects into JSON-serialisable dictionaries."""
    serialisable: List[Dict[str, Any]] = []
    for msg in raw_messages:
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        serialisable.append({"role": role or "unknown", "content": content or str(msg)})
    return serialisable

###############################################################################
# 4.  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401
    """Run either the deterministic solver or the LLM-powered agent."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed run info")
    parser.add_argument("--model_name", default="mock", help="LLM identifier – use 'mock' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if applicable)")
    args = parser.parse_args()

    # Read system prompt – useful for logging / LLM execution
    system_prompt_text = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # MOCK branch – fast & dependency-free
    # ------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        answer = _deterministic_answer()
        verbose: Dict[str, Any] = {
            "mode": "mock",
            "answer": answer,
            "system_prompt_excerpt": system_prompt_text[:200],
        }

    # ------------------------------------------------------------------
    # LLM branch – ToolCallingAgent + chosen model
    # ------------------------------------------------------------------
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        run_res = agent.run(system_prompt_text)
        answer = run_res.output.strip() if isinstance(run_res.output, str) else str(run_res.output)
        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": _serialise_messages(getattr(run_res, "messages", [])),
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
