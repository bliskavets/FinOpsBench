import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

###############################################################################
# Domain-specific helper imports (tool layer)                                 #
###############################################################################
# All business logic lives in tools_augmented.py. Here we only wrap those
# functions so that the LLM (via *smolagents*) can call them.
###############################################################################

from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_consideration_components,
    has_equity_component,
    get_equity_issuances,
    calculate_price_per_share,
)

###############################################################################
# Optional dependency on smolagents – required only for *real* LLM execution  #
###############################################################################

SMOLAGENTS_AVAILABLE = False
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    SMOLAGENTS_AVAILABLE = True
except ImportError:
    # That is perfectly fine when we run in "mock" mode (no LLM).
    pass

###############################################################################
# Tool wrappers (JSON-schema generation needs proper docstrings!)             #
###############################################################################

tool_objects: List[Any] = []  # populated only when smolagents is present

if SMOLAGENTS_AVAILABLE:

    @_tool
    def list_acquisitions_by_acquirer_tool(acquirer: str) -> List[Dict[str, Any]]:
        """Return all acquisitions carried out by the specified *acquirer*.

        Args:
            acquirer: The name of the acquiring company (case-insensitive).

        Returns:
            A list of dictionaries.  Each dictionary contains:
                • id – Primary-key identifier of the deal (int)
                • target – Name of the target company (str)
                • acquisition_date – Date the deal closed (YYYY-MM-DD, str)
        """
        return list_acquisitions_by_acquirer(acquirer)

    @_tool
    def get_consideration_components_tool(acquisition_id: int) -> List[Dict[str, Any]]:
        """Fetch the consideration buckets (cash, equity, debt, …) for a deal.

        Args:
            acquisition_id: Primary-key id of the acquisition.

        Returns:
            A list where each element is a dictionary with keys:
                • component_type – Type of consideration (str)
                • amount – Dollar value in *thousands* of USD (float)
        """
        return get_consideration_components(acquisition_id)

    @_tool
    def has_equity_component_tool(acquisition_id: int) -> bool:
        """Determine whether the deal includes any equity issuance.

        Args:
            acquisition_id: Primary-key id of the acquisition.

        Returns:
            True if an equity component exists, otherwise False.
        """
        return has_equity_component(acquisition_id)

    @_tool
    def get_equity_issuances_tool(acquisition_id: int, share_class: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return detailed rows describing any equity issuances for the deal.

        Args:
            acquisition_id: Primary-key id of the acquisition.
            share_class: Optional share-class filter (e.g., "Common").  The
                match is case-insensitive.  If *None*, all share classes are
                returned.

        Returns:
            A list of dictionaries with keys:
                • share_class – Class of shares issued (str)
                • shares_issued – Number of shares issued (int)
                • total_value – Aggregate fair value, in thousands of USD (float)
        """
        return get_equity_issuances(acquisition_id, share_class=share_class)

    @_tool
    def calculate_price_per_share_tool(total_value: float, shares: int, precision: int = 1) -> float:
        """Helper: compute *price per share*.

        Args:
            total_value: Aggregate value of the shares (thousands of USD).
            shares: Number of shares issued.
            precision: Number of decimal places to round the result to.  Default
                is **1** (e.g., 27.3).

        Returns:
            The price per share rounded to *precision* decimal places.
        """
        return calculate_price_per_share(total_value, shares, precision)

    # Register the wrappers so the agent can access them
    tool_objects = [
        list_acquisitions_by_acquirer_tool,
        get_consideration_components_tool,
        has_equity_component_tool,
        get_equity_issuances_tool,
        calculate_price_per_share_tool,
    ]

###############################################################################
# Deterministic (mock) solver – used for offline testing                      #
###############################################################################

ACQUIRER = "Hologic, Inc."
TARGET = "Biolucent, Inc."

def _deterministic_answer() -> str:
    """Compute the correct numeric answer without invoking an LLM."""
    # Step 1: locate the acquisition ID
    deals = list_acquisitions_by_acquirer(ACQUIRER)
    biolucent_id = next(d["id"] for d in deals if d["target"].lower() == TARGET.lower())

    # Step 2: grab common-stock issuance (fallback to any class if label missing)
    rows = get_equity_issuances(biolucent_id, share_class="Common")
    if not rows:
        rows = get_equity_issuances(biolucent_id)

    total_val = sum(r["total_value"] for r in rows)
    total_shares = sum(r["shares_issued"] for r in rows)

    return str(calculate_price_per_share(total_val, total_shares, precision=1))

###############################################################################
# Build the ToolCallingAgent (only in real LLM mode)                          #
###############################################################################

def _build_tool_calling_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: N802
    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents is not installed – cannot build a real agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

###############################################################################
# Main CLI                                                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Hologic-Biolucent QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="mock", help="LLM name or 'mock' for offline mode")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON trace")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # MOCK path (no LLM; deterministic computation)
    # ------------------------------------------------------------------
    if args.model_name.strip().lower() == "mock":
        answer = _deterministic_answer()
        verbose_blob = {
            "mode": "mock",
            "answer": answer,
            "reasoning": "Computed deterministically without an LLM.",
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))
        return

    # ------------------------------------------------------------------
    # Real LLM execution
    # ------------------------------------------------------------------
    if not SMOLAGENTS_AVAILABLE:
        sys.stderr.write("[ERROR] smolagents not available – install it or use --model_name mock\n")
        sys.exit(1)

    system_prompt = Path(args.system_prompt_file).read_text()
    agent = _build_tool_calling_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages]
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
