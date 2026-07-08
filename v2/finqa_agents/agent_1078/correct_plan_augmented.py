import argparse

from tools_augmented import (
    list_entities_with_commercial_paper,
    get_commercial_paper_amount,
    sum_commercial_paper,
    calculate_percentage,
)


def derive_bank_cp_percentage(report_date: str) -> str:
    """Multi-hop derivation of bank-subsidiary share of commercial paper.

    1. Discover every entity that has any outstanding commercial paper on the
       given date (first hop).
    2. Aggregate the total outstanding amount across *all* those entities
       (second hop).
    3. Fetch the amount attributable specifically to the bank subsidiaries
       (third hop).
    4. Compute bank / total * 100 and round to the nearest whole percent.
    """

    # 1) Identify relevant entities (hop-1) – intentionally dynamic so the
    #    code does *not* rely on a hard-coded "total_citigroup" figure.
    entities = list_entities_with_commercial_paper(report_date, min_amount=0.0)

    if not entities:
        raise RuntimeError(f"No commercial-paper data found for {report_date} – database broken?")

    # 2) Sum across those entities to reconstruct the grand total (hop-2).
    total_cp = sum_commercial_paper(report_date, entities)

    # 3) Retrieve the bank-subsidiary slice (hop-3).
    bank_cp = get_commercial_paper_amount(report_date, "bank")

    # 4) Compute percentage.
    return calculate_percentage(bank_cp, total_cp, rounded=True)


def main():
    parser = argparse.ArgumentParser(description="Compute bank share of commercial paper (augmented version).")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written.")
    args = parser.parse_args()

    REPORT_DATE = "2010-12-31"
    answer = derive_bank_cp_percentage(REPORT_DATE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
