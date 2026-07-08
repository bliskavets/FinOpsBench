import argparse

from tools_augmented import (
    search_metric_names,
    resolve_canonical_metric_name,
    get_metric_value,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Locate potential metric identifiers (could be canonical names or aliases)
    matches = search_metric_names(
        "net earnings including earnings attributable"
    )
    if not matches:
        raise RuntimeError("Target metric not found via keyword search.")

    # 2. Convert the first match (alias or canonical) into its canonical name
    canonical_name = resolve_canonical_metric_name(matches[0])

    # 3. Retrieve metric values for the two years of interest
    val_2018 = get_metric_value(canonical_name, 2018)
    val_2017 = get_metric_value(canonical_name, 2017)

    # 4. Compute percentage change
    pct_change = calculate_percentage_change(val_2017, val_2018)

    # 5. Format answer to one decimal place with percent sign
    answer = f"{pct_change:.1f}%"

    # 6. Persist
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()