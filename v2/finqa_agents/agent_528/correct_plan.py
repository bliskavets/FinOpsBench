import argparse
import re
from datetime import datetime
from typing import List

# Import tools constructed in step 3
from tools import (
    describe_available_aro_balance_labels,
    get_aro_balance_by_label,
)

#######################################################################
# Helper utilities (internal use only – NOT exposed as tools)
#######################################################################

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
    "balance at january 1 2009" -> datetime(2009, 1, 1)

    This function is purposely generic – it can parse any month name present
    in the label (case-insensitive) followed by a day number and a 4-digit
    year.  The exact wording before the date is ignored.
    """

    # Find the first occurrence of a month, day and year in the label
    # Example label: "balance at december 31 2011"
    pattern = (
        r"(?P<month>january|february|march|april|may|june|july|august|"
        r"september|october|november|december)\s+"
        r"(?P<day>[0-9]{1,2})\s+"
        r"(?P<year>[0-9]{4})"
    )
    match = re.search(pattern, label, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not parse date from label: '{label}'")

    month_name = match.group("month").lower()
    month = _MONTH_TO_NUM[month_name]
    day = int(match.group("day"))
    year = int(match.group("year"))
    return datetime(year, month, day)


def _find_open_close_labels(labels: List[str]):
    """Given a list of balance labels, determine the earliest (opening) and
    latest (closing) labels chronologically."""
    if not labels:
        raise ValueError("No balance labels available in the database – cannot continue.")

    # Create tuples (label, date) for sorting
    dated_labels = [(label, _label_to_date(label)) for label in labels]
    dated_labels.sort(key=lambda x: x[1])  # Sort ascending by date
    opening_label = dated_labels[0][0]
    closing_label = dated_labels[-1][0]
    return opening_label, closing_label

#######################################################################
# Main logic (the *correct plan*)
#######################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute the net increase in ARO during the period using provided tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # 1) Discover the available balance labels (1st hop)
    labels = describe_available_aro_balance_labels()

    # 2) Identify the opening and closing balances via date parsing (2nd hop)
    opening_label, closing_label = _find_open_close_labels(labels)

    # 3) Retrieve the numeric balances for these labels (3rd hop)
    opening_balance = get_aro_balance_by_label(opening_label)
    closing_balance = get_aro_balance_by_label(closing_label)

    if opening_balance is None or closing_balance is None:
        raise RuntimeError("Failed to retrieve opening or closing balances from tools.")

    # 4) Compute net increase
    net_increase = closing_balance - opening_balance

    # 5) Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_increase))


if __name__ == "__main__":
    main()