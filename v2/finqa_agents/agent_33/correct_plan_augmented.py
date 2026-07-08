import argparse
from tools_augmented import (
    search_expense_items,
    get_expense_value,
)


def find_precise_item_names() -> tuple[str, str]:
    """Locate the *exact* database item names for the two line-items that
    appear in the question.  Because the wording could slightly differ from
    what the caller passes in, we first run a fuzzy search using the shared
    keyword **"defined benefit plan"** and then pick out the two elements we
    really need.

    Returns
    -------
    (income_item_name, loss_item_name)
    """
    # One hop: discover all expense items that contain the keyword.
    candidates = [name.lower() for name in search_expense_items("defined benefit plan")]

    income_item = None
    loss_item = None
    for item in candidates:
        if "income" in item and income_item is None:
            income_item = item
        elif "recognition of actuarial losses" in item and loss_item is None:
            loss_item = item

    if income_item is None or loss_item is None:
        raise ValueError("Could not uniquely identify the required expense items.")

    return income_item, loss_item


def compute_required_ratio(year: int = 2015) -> str:
    """Calculate the ratio for *year* and format it to two decimal places."""
    income_item, loss_item = find_precise_item_names()

    # Second & third hops: fetch the numeric values for each line item.
    income_val = get_expense_value(income_item, year)
    loss_val = get_expense_value(loss_item, year)

    if loss_val == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")

    ratio = income_val / abs(loss_val)
    return f"{ratio:.2f}"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of defined benefit plan income to the recognition of actuarial losses for 2015 using the augmented tool-set.")
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    answer = compute_required_ratio(2015)

    # Persist the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)

    return answer


if __name__ == "__main__":
    main()
