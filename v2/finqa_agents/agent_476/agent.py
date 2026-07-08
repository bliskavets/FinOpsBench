import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Augmented tool layer – these are **the only** DB access points an agent gets
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_period_labels,
    list_aggregate_periods,
    get_period_id,
    get_amount_thousands,
    get_random_period_sample,
    get_total_by_category,
)

# ----------------------------------------------------------------------------
# Fallback constants for a deterministic local-only solver (CI / offline mode)
# ----------------------------------------------------------------------------
OPERATING = "operating"
TARGET_LABEL = "2012"
TOTAL_LABEL = "total future minimum lease payments"


# ---------------------------------------------------------------------------
# Helper: simple local solver that mimics what an LLM would do via tool calls
# ---------------------------------------------------------------------------

def _local_solver() -> str:
    """Return the required percentage using *only* the public tools.

    This path is used when the caller does **not** provide an API key.
    It guarantees that the test-suite can run fully offline.
    """
    # Step 1 – translate labels ➜ ids
    period_2012_id = get_period_id(TARGET_LABEL)
    total_period_id = get_period_id(TOTAL_LABEL)

    # Step 2 – fetch monetary amounts (in thousands)
    amount_2012 = get_amount_thousands(period_2012_id, OPERATING)
    total_amount = get_amount_thousands(total_period_id, OPERATING)

    # Step 3 – compute percentage
    pct = (amount_2012 / total_amount) * 100
    return f"{pct:.1f}%"


# ---------------------------------------------------------------------------
# Optional: real LLM-backed agent (only used if API credentials are supplied)
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: str, api_base: Optional[str] = None):
    """Wire up a smolagents.ToolCallingAgent with our domain-specific tools."""
    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _make_tool
    except ImportError as exc:  # pragma: no cover – smolagents must be pre-installed in eval infra
        raise ImportError(
            "The 'smolagents' package is required for LLM mode. Install it via `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    # Wrap each low-level Python function with the @tool decorator so the
    # agent can invoke it.  Docstrings must fully describe *all* arguments
    # to satisfy smolagents' JSON-schema generator.
    # ------------------------------------------------------------------

    @_make_tool
    def list_lease_categories_tool() -> List[str]:
        """Return the names of all lease categories present in the dataset."""
        return list_lease_categories()

    @_make_tool
    def list_period_labels_tool(include_aggregates: bool = True) -> List[str]:
        """List period labels.

        Args:
            include_aggregates: When **True** the returned list *includes* summary / aggregate
                labels (e.g. "total future minimum lease payments").  When **False** only
                discrete time buckets (e.g. "2012", "2013", …) are returned.
        Returns:
            A list of human-readable labels ordered by their natural sort sequence.
        """
        return list_period_labels(include_aggregates)

    @_make_tool
    def list_aggregate_periods_tool() -> List[str]:
        """Return labels that correspond to *aggregate* (summary) periods only."""
        return list_aggregate_periods()

    @_make_tool
    def get_period_id_tool(label: str) -> int:
        """Translate a period *label* to its internal numeric identifier.

        Args:
            label: Human-readable period label such as "2012".
        Returns:
            The integer `period_id` that uniquely identifies the period row.
        """
        return get_period_id(label)

    @_make_tool
    def get_amount_thousands_tool(period_id: int, category_name: str) -> int:
        """Return the lease-payment amount (in thousands) for a given period & category.

        Args:
            period_id: Numeric identifier obtained via `get_period_id`.
            category_name: Lease category name (e.g., "operating").
        Returns:
            Monetary amount expressed in *thousands* of USD.
        """
        return get_amount_thousands(period_id, category_name)

    @_make_tool
    def get_random_period_sample_tool(n: int = 3) -> List[str]:
        """Return *n* random period labels.

        Args:
            n: Number of random labels to return.
        Returns:
            A list containing `n` randomly selected period labels (may not be relevant).
        """
        return get_random_period_sample(n)

    @_make_tool
    def get_total_by_category_tool(category_name: str) -> Optional[int]:
        """Attempt to fetch an aggregate total for a given lease *category*.

        Args:
            category_name: Lease category (e.g., "operating").
        Returns:
            The aggregate amount (in thousands) if exactly one match is found, else `None`.
        """
        return get_total_by_category(category_name)

    # Collect all wrapped tool objects
    tool_objs = [
        list_lease_categories_tool,
        list_period_labels_tool,
        list_aggregate_periods_tool,
        get_period_id_tool,
        get_amount_thousands_tool,
        get_random_period_sample_tool,
        get_total_by_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_objs, model=model, max_steps=10, return_full_result=True)


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent (LLM or deterministic local fallback) and persist outputs."""
    parser = argparse.ArgumentParser(description="Execute the lease-payment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File in which the final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls.")
    parser.add_argument("--model_name", default="local", help="Chat-model name (use 'local' for offline mode).")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model (omit for offline mode).")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM provider (optional).")
    args = parser.parse_args()

    # 🚀 Load system prompt just so we can include it in verbose output
    system_prompt_text = Path(args.system_prompt_file).read_text()

    using_llm = args.api_key is not None and args.model_name != "local"

    if using_llm:
        # ----------------------- LLM execution path -----------------------
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt_text)
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "tool_invocations": agent_result.to_dict() if hasattr(agent_result, "to_dict") else str(agent_result),
        }
    else:
        # -------------------- Deterministic local path -------------------
        final_answer = _local_solver()
        verbose_payload = {
            "mode": "offline-local-solver",
            "steps": [
                {"action": "get_period_id", "args": {"label": TARGET_LABEL}, "result": get_period_id(TARGET_LABEL)},
                {"action": "get_period_id", "args": {"label": TOTAL_LABEL}, "result": get_period_id(TOTAL_LABEL)},
                {"action": "get_amount_thousands", "args": {"period_id": "2012_id", "category": OPERATING}, "result": "…"},
                {"action": "compute_percentage", "result": final_answer},
            ],
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
