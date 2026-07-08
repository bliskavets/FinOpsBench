import argparse
import re
from datetime import datetime
from typing import List

# Import augmented tools
from tools_augmented import (
    list_all_company_names,
    get_company_id_by_name,
    list_aro_balance_labels_for_company,
    get_aro_balance_for_company_by_label,
)

###############################################################################
# Helper utilities (internal use only)
###############################################################################

_MONTH_TO_NUM = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

def _label_to_date(label: str) -> datetime:
    """Convert a balance *label* such as
    "balance at december 31 2011" -> datetime(2011, 12, 31)
    The function is case-insensitive and ignores words before the date.
    """
    pattern = (
        r"(?P<month>january|february|march|april|may|june|july|august|"
        r"september|october|november|december)\s+"
        r"(?P<day>[0-9]{1,2})\s+"
        r"(?P<year>[0-9]{4})"
    )
    match = re.search(pattern, label, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not parse date from label: '{label}'")
    month = _MONTH_TO_NUM[match.group("month").lower()]
    day = int(match.group("day"))
    year = int(match.group("year"))
    return datetime(year, month, day)

def _find_earliest_and_latest(labels: List[str]):
    if not labels:
        raise ValueError("No labels provided to determine period boundaries.")
    dated = [(lbl, _label_to_date(lbl)) for lbl in labels]
    dated.sort(key=lambda x: x[1])
    return dated[0][0], dated[-1][0]

###############################################################################
# Main plan                                                                   #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute net ARO increase using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # 1. Discover companies and pick the one described in the scenario.
    company_names = list_all_company_names()
    target_name = None
    for name in company_names:
        if name.lower() == "sampleco":
            target_name = name
            break
    if target_name is None:
        raise RuntimeError("Could not find 'SampleCo' in company list.")

    # 2. Resolve company_id.
    company_id = get_company_id_by_name(target_name)
    if company_id is None:
        raise RuntimeError("Failed to resolve company_id for SampleCo.")

    # 3. Retrieve all balance labels for that company.
    labels = list_aro_balance_labels_for_company(company_id)

    # 4. Identify opening & closing labels (earliest & latest).
    opening_label, closing_label = _find_earliest_and_latest(labels)

    # 5. Retrieve balances for those labels.
    opening_balance = get_aro_balance_for_company_by_label(company_id, opening_label)
    closing_balance = get_aro_balance_for_company_by_label(company_id, closing_label)

    if opening_balance is None or closing_balance is None:
        raise RuntimeError("Could not fetch opening or closing balances.")

    # 6. Compute net increase.
    net_increase = closing_balance - opening_balance

    # 7. Write answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_increase))


if __name__ == "__main__":
    main()