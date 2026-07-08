import argparse
from tools import get_operating_lease_payment, get_total_future_lease_payments


def compute_2016_lease_percentage() -> str:
    """Compute what portion (in %) the 2016 operating-lease payment is of the
    total minimum future lease payments.

    Returns
    -------
    str
        Percentage formatted with one decimal place followed by a percent sign,
        e.g. "12.1%".
    """

    payment_2016 = get_operating_lease_payment("2016")  # in thousands
    if payment_2016 is None:
        raise ValueError("No operating-lease payment found for 2016")

    total_payments = get_total_future_lease_payments()  # in thousands
    if total_payments == 0:
        raise ValueError("Total future lease payments is zero, cannot divide")

    percent = (payment_2016 / total_payments) * 100.0
    return f"{round(percent, 1)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_2016_lease_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
