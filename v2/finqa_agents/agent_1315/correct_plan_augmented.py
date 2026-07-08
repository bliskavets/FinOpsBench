import argparse
from typing import List

from tools_augmented import (
    list_companies,
    get_company_id,
    search_metrics,
    get_metric_id,
    get_cash_flow_amount,
    calculate_percentage_change,
)


def select_company(target_name: str) -> int:
    """Return the company_id for *target_name* (case–insensitive)."""
    companies: List[str] = list_companies()
    for name in companies:
        if name.lower() == target_name.lower():
            cid = get_company_id(name)
            if cid is not None:
                return cid
    raise ValueError(f"Company '{target_name}' not found in DB.")


def select_metric(keyword: str, exact_phrase: str) -> int:
    """Locate the metric id that **exactly** matches *exact_phrase* using a keyword search first."""
    candidates: List[str] = search_metrics(keyword)
    for m in candidates:
        if m.lower() == exact_phrase.lower():
            mid = get_metric_id(m)
            if mid is not None:
                return mid
    raise ValueError(f"Metric '{exact_phrase}' not found via keyword '{keyword}'.")


def main(output_path: str):
    # ------------------------------------------------------------------
    # 1. Resolve company identifier for Intel
    # ------------------------------------------------------------------
    company_name = "Intel"
    company_id = select_company(company_name)

    # ------------------------------------------------------------------
    # 2. Resolve metric identifier for "net cash provided by operating activities"
    #    We purposefully take a two-step route: (a) keyword search, (b) exact pick.
    # ------------------------------------------------------------------
    metric_keyword = "operating activities"
    metric_full    = "net cash provided by operating activities"
    metric_id = select_metric(metric_keyword, metric_full)

    # ------------------------------------------------------------------
    # 3. Fetch the cash-flow amounts for 2012 and 2013
    # ------------------------------------------------------------------
    amount_2012 = get_cash_flow_amount(company_id, 2012, metric_id)
    amount_2013 = get_cash_flow_amount(company_id, 2013, metric_id)

    if amount_2012 is None or amount_2013 is None:
        raise ValueError("Required cash-flow data missing from the database.")

    # ------------------------------------------------------------------
    # 4. Compute the percentage change and format the answer
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(amount_2013, amount_2012)
    pct_int = int(round(pct_change))
    answer = f"{pct_int}%"

    # ------------------------------------------------------------------
    # 5. Persist the answer
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
