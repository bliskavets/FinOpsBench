import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Ensure that the augmented SQLite DB exists before *any* tool is invoked.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db

def _ensure_database_exists() -> None:
    """Create the augmented finance DB in the repo root if it does not exist."""
    db_path = Path(__file__).parent / "synthetic_finance.db"
    if not db_path.exists():
        build_augmented_db(db_path)

_ensure_database_exists()

# ---------------------------------------------------------------------------
# Import domain tools and expose them through *smolagents* wrappers.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # decorator that registers a callable tool
from tools_augmented import (
    search_acquisition_by_name,
    get_final_purchase_price,
    get_allocation_for_category,
    list_categories_for_acquisition,
    calculate_percentage,
    get_synergy_npv,
    get_total_earnout_max_payout,
)

###############################################################################
#                             T O O L   W R A P P E R S                      #
###############################################################################
# NOTE: smolagents parses the *Google-style* "Args:" block to build the JSON
#       schema.  Each parameter *must* have its own description line.
###############################################################################

@_make_tool
def search_acquisition_by_name_tool(partial_name: str) -> List[Dict[str, Any]]:
    """Find acquisitions whose target name contains *partial_name*.

    Args:
        partial_name: Sub-string to look for (case-insensitive match).

    Returns:
        A list of dictionaries sorted by name.  Each dictionary has keys
        ``id`` (int) and ``name`` (str).
    """
    return search_acquisition_by_name(partial_name)


@_make_tool
def get_final_purchase_price_tool(acquisition_id: int) -> float:
    """Return the **final purchase price** for one acquisition (kUSD).

    Args:
        acquisition_id: Primary-key identifier obtained from the search tool.

    Returns:
        Final purchase price in *thousands* of US dollars.
    """
    return get_final_purchase_price(acquisition_id)


@_make_tool
def get_allocation_for_category_tool(acquisition_id: int, category_name: str) -> float:
    """Amount allocated to *category_name* within one acquisition.

    Args:
        acquisition_id: Primary-key identifier for the chosen acquisition.
        category_name: Exact purchase-price allocation label (case-insensitive).

    Returns:
        Monetary amount assigned to that category (kUSD).
    """
    return get_allocation_for_category(acquisition_id, category_name)


@_make_tool
def list_categories_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """List every purchase-price allocation line-item for an acquisition.

    Args:
        acquisition_id: Primary-key identifier for the acquisition.

    Returns:
        A list of dictionaries with keys ``category`` (str) and ``amount`` (float).
    """
    return list_categories_for_acquisition(acquisition_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to round to (default **1**).

    Returns:
        A string such as "16.8%".
    """
    return calculate_percentage(part, whole, decimals)

# ------------------------------ Distractor tools ---------------------------

@_make_tool
def get_synergy_npv_tool(acquisition_name: str) -> float:
    """Fetch synergy NPV for an acquisition (decoy).

    Args:
        acquisition_name: Exact acquisition target name.

    Returns:
        Net present value of projected synergies (kUSD).
    """
    return get_synergy_npv(acquisition_name)


@_make_tool
def get_total_earnout_max_payout_tool(acquisition_name: str) -> float:
    """Return the maximum earn-out payout for an acquisition (decoy).

    Args:
        acquisition_name: Exact acquisition target name.

    Returns:
        Maximum earn-out payable (kUSD).
    """
    return get_total_earnout_max_payout(acquisition_name)

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent instance.
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent bound to wrappers."""

    tool_funcs = [
        search_acquisition_by_name_tool,
        get_final_purchase_price_tool,
        get_allocation_for_category_tool,
        list_categories_for_acquisition_tool,
        calculate_percentage_tool,
        get_synergy_npv_tool,              # distractor
        get_total_earnout_max_payout_tool, # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_funcs,
        model=model,
        max_steps=15,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# JSON-serialisation helper
# ---------------------------------------------------------------------------

def _json_serialisable(obj: Any):
    """Fallback converter so *any* object can be dumped to JSON."""
    return str(obj)


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – script entry-point
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output if hasattr(result, "output") else str(result)

    # Convert messages to plain dicts for easier debugging
    messages_serialisable: List[Dict[str, Any]] = []
    if hasattr(result, "messages") and result.messages:
        for msg in result.messages:
            try:
                messages_serialisable.append(msg.model_dump())  # type: ignore[attr-defined]
            except Exception:
                messages_serialisable.append({"role": getattr(msg, "role", ""), "content": str(msg)})

    verbose_payload = {
        "output": final_answer,
        "messages": messages_serialisable,
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=_json_serialisable))


if __name__ == "__main__":
    main()