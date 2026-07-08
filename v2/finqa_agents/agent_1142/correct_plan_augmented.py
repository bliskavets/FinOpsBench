import argparse
from tools_augmented import (
    list_agreements_for_year,
    filter_agreements,
    get_coverage_layers_for_agreement,
    total_coverage_from_layers,
)


def compute_total_secured_coverage_2014() -> int:
    """Reference logic for the augmented environment.

    High-level reasoning chain:
        1. Pull every agreement signed in 2014.
        2. Keep only those whose *status* is «secured» (the others – «pending»,
           «executed», etc. – must NOT be counted because the question asks for
           coverage that was **secured** in 2014).
        3. For each remaining agreement fetch its coverage layers and sum the
           monetary limits contained therein.
        4. Return the grand total expressed in *thousands* of dollars – the
           unit already stored in the DB.
    """
    # Step 1 – fetch all 2014 agreements (could be multiple statuses).
    agreements_2014 = list_agreements_for_year(2014)

    # Step 2 – retain only the *secured* ones.
    secured_agreements = filter_agreements(agreements_2014, status="secured")

    # Step 3 – walk through each secured agreement, collect its layers and sum.
    grand_total = 0
    for agr in secured_agreements:
        layers = get_coverage_layers_for_agreement(agr["id"])
        grand_total += total_coverage_from_layers(layers)

    return grand_total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer_value = compute_total_secured_coverage_2014()

    # Persist as plain text (no extra formatting/newlines requirements stated).
    with open(args.output, "w") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()
