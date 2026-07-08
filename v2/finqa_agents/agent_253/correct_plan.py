import argparse
from tools import list_projected_payments, calculate_average_annual


def compute_avg_international_2025_2029():
    """Return the average yearly international projected benefit payment for 2025-2029."""
    # 1) Pull all international projected-payment records via the abstraction layer.
    payments = list_projected_payments("International")

    # 2) Find the record that covers the 2025-2029 span.
    target = None
    for entry in payments:
        if entry["start_year"] == 2025 and entry["end_year"] == 2029:
            target = entry
            break

    if target is None:
        raise RuntimeError("Could not locate the 2025-2029 international projection in DB")

    # 3) Compute the average annual projection using the dedicated tool.
    avg = calculate_average_annual(
        amount=target["amount"],
        start_year=target["start_year"],
        end_year=target["end_year"],
    )
    return avg


def main(output_path: str):
    avg_value = compute_avg_international_2025_2029()
    with open(output_path, "w") as f:
        f.write(str(avg_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    main(args.output)
