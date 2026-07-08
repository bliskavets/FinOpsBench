import argparse
from tools import list_reinsurance_agreements_for_year, total_coverage_from_agreements


def main():
    """Implements the *reference* (ground-truth) reasoning chain for the
    environment using only the public tools shipped in ``tools.py``.  No hidden
    knowledge or hard-coded constants – every number comes from the database
    exposed via the tools layer.

    Logical steps:
      1. Ask for every reinsurance agreement that was executed in 2014.
      2. Sum their individual coverage limits (the figures are already stored
         in *thousands* of dollars, so the resulting number is directly the
         amount requested by the question).
      3. Persist the answer to the location specified by the runner.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer must be written")
    args = parser.parse_args()

    # Step 1 – fetch all 2014 deals.
    agreements_2014 = list_reinsurance_agreements_for_year(2014)

    # Step 2 – compute the combined coverage.
    total_coverage_thousand = total_coverage_from_agreements(agreements_2014)

    # Step 3 – write the plain numeric answer.
    with open(args.output, "w") as f:
        f.write(str(total_coverage_thousand))


if __name__ == "__main__":
    main()
