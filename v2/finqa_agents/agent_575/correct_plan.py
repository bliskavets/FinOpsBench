import argparse
from pathlib import Path

# Import the public-facing tools the future agent will also have access to
from tools import (
    list_available_years,
    get_ceded_premiums,
    get_assumed_premiums,
    describe_metric,  # not strictly required but we will use it to showcase multi-hop reasoning
)


def compute_difference_for_year(target_year: int) -> int:
    """Return ceded – assumed premiums for the requested fiscal year."""
    # 1) First make sure the requested year exists in the dataset.
    available_years = list_available_years()
    if target_year not in available_years:
        raise ValueError(
            f"Year {target_year} is not present in the re-insurance premium records."
        )

    # 2) Retrieve the two separate metrics via their dedicated tools.
    ceded_amount = get_ceded_premiums(target_year)
    assumed_amount = get_assumed_premiums(target_year)

    # 3) The problem statement asks for the *difference* between the two figures.
    # We interpret this as: ceded – assumed.
    return ceded_amount - assumed_amount


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that employs the same public tools an agent will use."
    )
    parser.add_argument("--output", required=True, help="File where the answer is stored.")
    args = parser.parse_args()

    # The concrete question we need to solve.
    target_year = 2010

    # Optional: demonstrate the availability of the describe_metric tool (multi-hop step).
    # This information is not used in the numerical result but shows that an agent could
    # fetch human-readable explanations prior to computation.
    _ = describe_metric("ceded")
    _ = describe_metric("assumed")

    result = compute_difference_for_year(target_year)

    # Persist the answer as plain text
    output_path = Path(args.output)
    output_path.write_text(str(result), encoding="utf-8")


if __name__ == "__main__":
    main()
