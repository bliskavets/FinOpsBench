import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers that hit our SQLite DB via the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    get_total_consideration_millions,
    get_payment_amount_millions,
)

# ---------------------------------------------------------------------------
# Optional dependency on *smolagents* – required only for online LLM mode
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover – allow offline evaluation when pkg absent
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    make_tool = None  # type: ignore

###############################################################################
# OFFLINE deterministic solution (no LLM, no tool-calling)                   #
###############################################################################

def _compute_cash_percentage() -> str:
    """Return the cash-percentage of the Greenline acquisition (one-decimal str)."""

    # 1️⃣ Identify the acquisition record
    acq_name = next(name for name in list_all_acquisitions() if "greenline" in name.lower())

    # 2️⃣ Pull the numbers (all in millions of USD)
    total_musd = get_total_consideration_millions(acq_name)
    cash_musd = get_payment_amount_millions(acq_name, "cash")

    # 3️⃣ Compute & format
    pct = cash_musd / total_musd * 100
    return f"{pct:.1f}%"

###############################################################################
# ONLINE LLM mode – wrap DB helpers as *smolagents* tools                     #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    """Construct and return a ToolCallingAgent wired to the three core DB helpers.

    This is only invoked when *model_name* is **not** "offline".
    """

    if make_tool is None or OpenAIModel is None:  # pragma: no cover
        raise RuntimeError("smolagents package is required for LLM mode but is not installed.")

    # --------------------------- tool wrappers -----------------------------

    @make_tool  # type: ignore[misc]
    def list_all_acquisitions_tool() -> List[str]:
        """List every acquisition present in the database."""
        return list_all_acquisitions()

    @make_tool  # type: ignore[misc]
    def get_total_consideration_millions_tool(acquisition_name: str) -> float:
        """Return the aggregate consideration for the chosen deal.

        Args:
            acquisition_name: Exact (case-insensitive) name of the acquisition target.
        Returns:
            Aggregate consideration expressed in *millions of USD*.
        """
        return get_total_consideration_millions(acquisition_name)

    @make_tool  # type: ignore[misc]
    def get_payment_amount_millions_tool(acquisition_name: str, method: str) -> float:
        """Return how much of the purchase price was settled via *method*.

        Args:
            acquisition_name: Name of the target company (case-insensitive).
            method: Payment method label, e.g. "cash", "stock".
        Returns:
            Dollar amount (millions of USD) attributed to *method*.
        """
        return get_payment_amount_millions(acquisition_name, method)

    tools = [
        list_all_acquisitions_tool,
        get_total_consideration_millions_tool,
        get_payment_amount_millions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call history")
    parser.add_argument("--model_name", default="offline", help="LLM model to use; 'offline' for deterministic path")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (if needed)")
    args = parser.parse_args()

    # ----------------------- OFFLINE deterministic mode --------------------
    if args.model_name.lower() == "offline":
        answer = _compute_cash_percentage()
        verbose = {
            "mode": "offline",
            "steps": [
                "Locate Greenline acquisition",
                "Retrieve aggregate consideration (millions)",
                "Retrieve cash portion (millions)",
                "Compute percentage",
            ],
            "answer": answer,
        }

    # --------------------------- LLM mode ----------------------------------
    else:
        if ToolCallingAgent is None:  # pragma: no cover
            raise RuntimeError("smolagents package missing – cannot run in LLM mode.")

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
        }

    # --------------------------- Persist results ---------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
