import argparse
from tools_augmented import (
    search_companies,
    get_company_id,
    get_metric_value,
    compute_percentage_change,
)


def main():
    """Reference solution that operates **only** via the augmented public tools."""
    parser = argparse.ArgumentParser(
        description="Compute the percent change in Net Revenue from 2016 to 2017 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    parser.add_argument(
        "--db_path",
        default="synthetic_finance.db",
        help="Optional override for the SQLite DB path (passed through to tools).",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # (1) Identify the company of interest via a **search** step so that
    #     the solution follows a multi-hop path instead of hard-coding
    #     the exact company name or ID.
    # ------------------------------------------------------------------
    matches = search_companies("Entergy", db_path=args.db_path)
    if not matches:
        raise RuntimeError("Company containing keyword 'Entergy' not found in DB.")

    # Assume the first match is the desired one; real agents could be
    # more sophisticated.
    company_name = matches[0]

    # ------------------------------------------------------------------
    # (2) Resolve the *numeric* company ID – required for metric calls.
    # ------------------------------------------------------------------
    company_id = get_company_id(company_name, db_path=args.db_path)

    # ------------------------------------------------------------------
    # (3) Pull the Net Revenue figures for the two comparison years.
    # ------------------------------------------------------------------
    rev_2016 = get_metric_value(company_id, "Net Revenue", 2016, db_path=args.db_path)
    rev_2017 = get_metric_value(company_id, "Net Revenue", 2017, db_path=args.db_path)

    # ------------------------------------------------------------------
    # (4) Compute the percentage change via the dedicated helper tool.
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(rev_2016, rev_2017)

    # ------------------------------------------------------------------
    # (5) Format and persist the answer.
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"  # e.g., "2.3%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
