import argparse
from tools_augmented import (
    get_annual_shipment_units_million,
    convert_million_to_billion,
    get_baseline_total_volume,
    compute_excess_above_baseline,
    get_yoy_percent_change,
    apply_percent_change_to_excess,
)


def project_cigarette_volume_2017() -> float:
    """Replicates the official multi-hop reasoning path using the **augmented**
    toolset.  The chain intentionally mirrors the conceptual steps an agent
    is expected to discover:

    1. Pull the 2016 shipment *million*-unit figure from the DB.
    2. Convert that figure to billions (the unit used in the question).
    3. Compute the excess above the implicit 100-billion baseline.
    4. Fetch the absolute magnitude of the 2016 YoY percentage decline.
    5. Apply the same decline once more to the excess to obtain the 2017
       projection.
    6. Round to one decimal place because the ground-truth answer (“19.8”)
       is expressed with that precision.
    """

    # Step 1 – raw data (million units)
    units_million_2016 = get_annual_shipment_units_million("cigarettes", 2016)

    # Step 2 – unit conversion
    volume_billion_2016 = convert_million_to_billion(units_million_2016)

    # Step 3 – compute excess over baseline
    baseline = get_baseline_total_volume()
    excess_2016 = compute_excess_above_baseline(volume_billion_2016, baseline)

    # Step 4 – obtain YoY change magnitude (absolute value)
    pct_change_signed = get_yoy_percent_change("cigarettes", 2016)
    pct_change_abs = abs(pct_change_signed)

    # Step 5 – apply the same decline to the excess
    excess_2017 = apply_percent_change_to_excess(excess_2016, pct_change_abs, volume_billion_2016)

    # Step 6 – final formatting
    return round(excess_2017, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = project_cigarette_volume_2017()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
