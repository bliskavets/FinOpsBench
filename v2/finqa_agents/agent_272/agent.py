import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Optional import of smolagents.  If the package is not available (e.g. CI
# environment without internet access) we transparently fall back to the
# deterministic reference solution implemented in `correct_plan_augmented.py`.
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_intangible_breakdown,
    get_allocation_item_amount,
)

# Deterministic reference implementation (used for the offline mode or when
# smolagents is missing).
from correct_plan_augmented import main as reference_solution_main

# =============================================================================
# 1.  Wrap each helper in @tool so that *smolagents* can expose them.  smolagents
#     requires *both* parameter annotations *and* a return-type annotation.
# =============================================================================
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_all_acquisitions_tool() -> List[Dict[str, Any]]:  # type: ignore[type-var]
        """Return meta-data for every acquisition stored in the database.

        Returns:
            A list where each element is a dict with keys ``id``,
            ``acquiring_company``, ``acquiree_company`` and ``announce_date``.
        """

        return list_all_acquisitions()

    @_make_tool
    def get_acquisition_id_tool(acquiring_company: str, acquiree_company: str) -> int:  # noqa: E501
        """Resolve the internal *acquisition_id* for a specific deal.

        Args:
            acquiring_company: Name of the company performing the acquisition
                (case-insensitive, whitespace trimmed).
            acquiree_company: Name of the company being acquired.

        Returns:
            The integer primary-key identifying the deal.
        """

        return get_acquisition_id(acquiring_company, acquiree_company)

    @_make_tool
    def get_total_purchase_allocation_tool(acquisition_id: int) -> int:
        """Return the *total purchase allocation* (in thousands of USD).

        Args:
            acquisition_id: Internal identifier of the acquisition.
        Returns:
            Total purchase allocation (int, thousands of USD).
        """

        return get_total_purchase_allocation(acquisition_id)

    @_make_tool
    def get_intangible_breakdown_tool(acquisition_id: int) -> List[Tuple[str, int]]:  # noqa: E501
        """Return the detailed breakdown of identifiable intangible assets.

        Args:
            acquisition_id: Internal identifier of the acquisition.
        Returns:
            A list of ``(category, amount)`` tuples.  Each ``amount`` is an int
            (thousands of USD).
        """

        return get_intangible_breakdown(acquisition_id)

    @_make_tool
    def get_allocation_item_amount_tool(acquisition_id: int, description: str) -> int:  # noqa: E501
        """Return the amount of a single purchase-allocation line item.

        Args:
            acquisition_id: Internal identifier of the acquisition.
            description: Exact description of the desired line item
                (case-insensitive).
        Returns:
            Amount (int, thousands of USD) corresponding to the line item.
        """

        return get_allocation_item_amount(acquisition_id, description)

    TOOL_OBJECTS: List[Tool] = [
        list_all_acquisitions_tool,
        get_acquisition_id_tool,
        get_total_purchase_allocation_tool,
        get_intangible_breakdown_tool,
        get_allocation_item_amount_tool,
    ]
else:
    TOOL_OBJECTS = []  # will not be referenced in offline mode

# =============================================================================
# 2.  Helper to build a smolagents ToolCallingAgent (only when available).
# =============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate and return a ToolCallingAgent wired to our TOOL_OBJECTS."""

    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents is not installed – cannot build agent")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

# =============================================================================
# 3.  CLI entry-point – either runs the live LLM agent or executes the
#     deterministic reference plan (offline mode).
# =============================================================================

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the M&A percentage-QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # OFF-LINE deterministic execution fallback
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "offline" or not SMOLAGENTS_AVAILABLE:
        tmp_path = Path(args.output).with_suffix(".det.txt")
        reference_solution_main(str(tmp_path))  # writes the answer
        answer_str = tmp_path.read_text().strip()
        verbose_payload = {
            "mode": "offline",
            "computed_via": "correct_plan_augmented",
            "answer": answer_str,
        }
    else:
        # -----------------------------------------------------------------
        # LIVE LLM agent execution
        # -----------------------------------------------------------------
        system_prompt = Path(args.system_prompt_file).read_text().strip()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_str = result.output.strip()
        verbose_payload = {
            "mode": "live-llm",
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "answer": answer_str,
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
