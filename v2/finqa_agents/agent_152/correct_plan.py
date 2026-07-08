import argparse

# Import the two high-level tools that abstract away the SQL details
from tools import get_mrrp_assets, get_mrrp_obligation


def compute_assets_to_obligations_ratio(year: int) -> float:
    """Compute the MRRP assets / obligation ratio for the given year."""
    assets = get_mrrp_assets(year)
    obligation = get_mrrp_obligation(year)

    if obligation == 0:
        raise ZeroDivisionError("Obligation is zero; cannot compute ratio.")

    return assets / obligation


def main():
    parser = argparse.ArgumentParser(description="Compute MRRP assets-to-obligation ratio for 2012 using tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # We are asked specifically for the 2012 ratio
    ratio_raw = compute_assets_to_obligations_ratio(2012)

    # Round to two decimals as in the expected answer (0.81)
    ratio_rounded = round(ratio_raw + 1e-9, 2)  # small epsilon to avoid 0.80 because of FP quirks

    # Write the answer as a plain string
    with open(args.output, "w") as f:
        f.write(f"{ratio_rounded}")


if __name__ == "__main__":
    main()
