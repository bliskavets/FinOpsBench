import argparse

# Import only the public, agent-facing tools
from tools import (
    list_employee_compensation_balance_periods,
    get_employee_compensation_balance,
)


def choose_balance_labels():
    """Pick the *start* and *end* balance labels we need for the 2011 net change.

    We do not hard-code the exact text of the labels; instead we inspect all balance
    labels returned by the helper tool and select the ones that correspond to
    year-end 2010 and year-end 2011.  This keeps the logic data-driven and avoids
    leaking table knowledge into the code.
    """
    periods = list_employee_compensation_balance_periods()

    # Normalise to lower case for robust matching.
    lower_periods = {p.lower(): p for p in periods}

    start_label = None  # balance at 31-Dec-2010
    end_label = None    # balance at 31-Dec-2011

    for low, original in lower_periods.items():
        if "december 31 2010" in low:
            start_label = original
        elif "december 31 2011" in low:
            end_label = original

    if start_label is None or end_label is None:
        raise RuntimeError("Could not locate required balance rows in the DB via tools.")

    return start_label, end_label


def compute_net_change() -> int:
    """Compute the year-over-year change in the employee-compensation liability."""
    start_label, end_label = choose_balance_labels()
    start_balance = get_employee_compensation_balance(start_label)
    end_balance = get_employee_compensation_balance(end_label)

    return end_balance - start_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer_int = compute_net_change()
    # The specification wants the answer as a *string*
    answer_str = str(answer_int)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
