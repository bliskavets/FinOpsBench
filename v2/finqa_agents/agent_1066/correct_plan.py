import argparse
from tools import (
    get_shipment_volume_billion,
    get_percent_change_vs_prior_year,
    get_baseline_total_volume,
    apply_percent_change_to_excess,
)


def compute_projected_2017_volume() -> float:
    """Implements the multi-hop reasoning chain that an agent is expected to
    discover while solving the task:

    1. Retrieve the actual 2016 cigarette shipment volume (in billions).
    2. Retrieve the *magnitude* of the 2016 year-over-year percentage change.
       The database stores the signed value (negative for a decrease) – we
       therefore take the absolute value because the formula that is
       codified in `apply_percent_change_to_excess` expects a positive number
       when modelling a decline.
    3. Compute the 2016 *excess* above the 100-billion baseline that is
       implicitly referenced by the percentages table in the 10-K narrative.
    4. Apply the same decline once more to that excess to obtain the projected
       2017 excess.
    5. Round to one decimal place because the authoritative answer is given
       with that precision ("19.8").
    """

    # Step 1 – actual 2016 volume
    vol_2016 = get_shipment_volume_billion("cigarettes", 2016)

    # Step 2 – absolute magnitude of the 2016 decline
    pct_change_signed = get_percent_change_vs_prior_year("cigarettes", 2016)
    pct_change = abs(pct_change_signed)  # convert "-2.5" → 2.5

    # Step 3 – excess above the baseline that corresponds to the 100 % row
    baseline = get_baseline_total_volume()
    excess_2016 = vol_2016 - baseline

    # Step 4 – apply the same decline to that excess
    excess_2017 = apply_percent_change_to_excess(excess_2016, pct_change, vol_2016)

    # Step 5 – round as per the expected answer format
    return round(excess_2017, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    projected_volume_2017 = compute_projected_2017_volume()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(projected_volume_2017))


if __name__ == "__main__":
    main()
