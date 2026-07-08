import argparse
from tools_augmented import (
    list_available_clauses,
    summarise_clause_description,
    get_clause_metrics,
    get_metric_amount,
    calculate_effective_tax_rate,
)


TARGET_KEY_PHRASE = "increased earnings from continuing operations"


def locate_relevant_clause() -> str:
    """Heuristic: among all clause descriptions, pick the first that explicitly
    mentions that it *increased* earnings from continuing operations.  In the
    underlying synthetic data this is clause "a", however we discover that
    information programmatically so that the logic remains sound even if the
    dataset changes.
    """
    for cid in list_available_clauses():
        desc = summarise_clause_description(cid).lower()
        if TARGET_KEY_PHRASE in desc:
            return cid
    raise RuntimeError("Could not locate a clause that matches the heuristic.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the effective tax rate from the augmented synthetic DB via tool calls.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the clause whose figures the MD&A question refers to.
    # ------------------------------------------------------------------
    clause_id = locate_relevant_clause()  # discovery step (tool calls inside)

    # ------------------------------------------------------------------
    # 2. Ensure that before/after-tax metrics exist for that clause.
    # ------------------------------------------------------------------
    metrics = get_clause_metrics(clause_id)  # another hop
    if "before_tax" not in metrics or "after_tax" not in metrics:
        raise RuntimeError(f"Required metrics missing for clause '{clause_id}'.")

    # ------------------------------------------------------------------
    # 3. Retrieve the numeric values.
    # ------------------------------------------------------------------
    before_tax = get_metric_amount(clause_id, "before_tax")  # hop
    after_tax = get_metric_amount(clause_id, "after_tax")    # hop

    # ------------------------------------------------------------------
    # 4. Convert to the effective tax percentage.
    # ------------------------------------------------------------------
    tax_pct = calculate_effective_tax_rate(before_tax, after_tax)

    answer = f"{tax_pct}%"  # Expected format: "34.7%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
