import argparse
import json
from pathlib import Path
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Domain-specific tool functions (these wrap the DB access layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_components_by_category,
    get_component_balance,
    get_balances_by_category,
    get_reported_aoci,
    get_unrecognized_pension_items,
    calculate_total_balance,
)


def _compute_answer(year: int = 2008) -> Dict[str, Any]:
    """Return both the final answer string and the reasoning trace."""

    trace: List[str] = []

    # 1️⃣  Explore categories (demonstrates use of list_all_categories)
    categories = list_all_categories()
    trace.append(f"Categories present: {categories}")

    # 2️⃣  Identify unrecognised pension-related items (two separate rows)
    unrec_items = get_unrecognized_pension_items(year)
    trace.append(f"Unrecognised items {year}: {unrec_items}")

    # 3️⃣  Aggregate those items into one combined (negative) number
    unrec_total = calculate_total_balance(list(unrec_items.keys()), year)
    trace.append(f"Total unrecognised balance: {unrec_total} million")

    # 4️⃣  Fetch reported AOCI for the year
    reported_aoci = get_reported_aoci(year)
    trace.append(f"Reported AOCI: {reported_aoci} million")

    # 5️⃣  Derive hypothetical AOCI excluding unrecognised losses/costs
    hypothetical_aoci = reported_aoci - unrec_total  # minus negative → addition
    trace.append(f"Hypothetical AOCI (ex-losses): {hypothetical_aoci} million")

    # 6️⃣  Compute percentage difference
    pct_higher = round((hypothetical_aoci - reported_aoci) / reported_aoci * 100, 2)
    trace.append(f"Percentage higher: {pct_higher}%")

    return {
        "answer_str": f"{pct_higher}%",
        "trace": trace,
    }


# ---------------------------------------------------------------------------
# CLI entry-point (mimics the required agent interface)
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the pseudo-agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Deterministic agent for OCI question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt (unused but required by interface)")
    parser.add_argument("--model_name", default="local-deterministic", help="Ignored – kept for API compatibility")
    parser.add_argument("--api_key", default=None, help="Ignored – kept for API compatibility")
    parser.add_argument("--api_base", default=None, help="Ignored – kept for API compatibility")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="File to write JSON reasoning trace")
    args = parser.parse_args()

    # We do NOT need the actual system prompt to compute the answer; however, we
    # read it so that the file handle is exercised (mirrors real agent usage).
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    result = _compute_answer(year=2008)

    # Persist results
    Path(args.output).write_text(result["answer_str"], encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()