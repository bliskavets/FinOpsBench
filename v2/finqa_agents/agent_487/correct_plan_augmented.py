import argparse

from tools_augmented import (
    fetch_quarterly_revenue,
    aggregate_revenue,
    compute_percentage,
)


def main(output_path: str):
    """Derive the 2003 share of Treasury Services in total TSS revenue using the
    augmented tool chain. The solution must follow a multi-hop trajectory:

    1. Obtain quarterly revenue for Treasury Services (2003).
    2. Aggregate those quarters into an annual figure.
    3. Do the same for the combined reporting line ― Total Treasury & Securities Services.
    4. Compute the percentage share of step-2 in step-3.
    """

    # --- Step 1 & 2: Treasury Services annual revenue ---
    ts_quarters = fetch_quarterly_revenue("treasury services", 2003)
    ts_annual   = aggregate_revenue(ts_quarters)

    # --- Step 3: Total TSS annual revenue ---
    tss_quarters = fetch_quarterly_revenue("total treasury & securities services", 2003)
    tss_annual   = aggregate_revenue(tss_quarters)

    # --- Step 4: Compute treasury-services share ---
    answer = compute_percentage(ts_annual, tss_annual, decimals=1)

    # Persist the answer for the evaluation harness
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute answer for JPMorgan TSS percentage question using augmented tools",
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
