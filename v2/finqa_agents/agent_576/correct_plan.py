import argparse
from tools import list_available_periods, get_payment_component


def compute_percentage(period: str = "2010") -> str:
    """Compute percentage of operating leases over total future minimum payments."""
    # Ensure the requested period exists – this also forces a tools usage step
    available = list_available_periods()
    if period not in available:
        raise ValueError(f"Period {period} not present in database. Available: {available}")

    total_amount = get_payment_component(period, "total")
    operating_amount = get_payment_component(period, "operating_leases")

    percentage = operating_amount / total_amount * 100
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()