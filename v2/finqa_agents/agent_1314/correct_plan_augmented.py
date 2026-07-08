import argparse
from pathlib import Path

# Import the *augmented* tool set (these wrap every DB interaction).
from tools_augmented import (
    list_disclosure_document_ids,
    get_inventory_note_ids,
    get_metric_amount,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
#                      HELPER ROUTINE FOR ONE FISCAL YEAR
# ---------------------------------------------------------------------------

def _fetch_excess_current_over_lifo(year: int) -> float:
    """Retrieve the disclosed amount (in millions of USD) for a given year.

    We purposefully chain *three* separate tool calls so that any reasoning
    agent must execute a multi-hop plan:

        1.   list_disclosure_document_ids  – find the 10-K document for the year
        2.   get_inventory_note_ids        – jump from document → note
        3.   get_metric_amount             – extract the target metric
    """
    # 1️⃣ Locate the (first) 10-K filing for the requested fiscal year.
    doc_ids = list_disclosure_document_ids(year, doc_type="10-K")
    if not doc_ids:
        raise ValueError(f"No 10-K disclosure document found for fiscal year {year}.")

    # Deterministically pick the first document ID (data generator orders them).
    document_id = doc_ids[0]

    # 2️⃣ Lookup the inventory note(s) linked to that document.
    note_ids = get_inventory_note_ids(document_id)
    if not note_ids:
        raise ValueError(f"No inventory note linked to document_id {document_id} (FY{year}).")

    note_id = note_ids[0]  # again deterministic

    # 3️⃣ Pull the metric value itself.
    amount_mn = get_metric_amount(note_id, "excess_current_over_lifo")
    return amount_mn


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Correct plan (augmented DB): compute FY09 vs FY08 percentage change.")
    parser.add_argument("--output", required=True, help="File path where the final answer string is written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-by-step execution of the reasoning path.
    # ------------------------------------------------------------------
    value_2009 = _fetch_excess_current_over_lifo(2009)
    value_2008 = _fetch_excess_current_over_lifo(2008)

    answer = calculate_percentage_change(value_2009, value_2008)  # returns e.g. "720%"

    # Persist answer for the evaluator
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
