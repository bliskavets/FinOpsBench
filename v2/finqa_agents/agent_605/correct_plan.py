import argparse
from pathlib import Path

# Import the public tools produced in step-3
from tools import (
    list_countries_with_experience_loss,
    get_experience_loss_for_country,
    get_unit_of_measure,
)


def compute_total_combined_experience_loss() -> int:
    """Core logic that walks through the available tools to obtain the answer.

    Steps
    -----
    1. Ask the database (through the abstraction layer) for the list of all
       countries/regions that have a recorded combined experience loss.
    2. For each country returned, ask for the specific loss figure.
    3. Sum the individual figures to get the *total* combined experience loss.

    Returns
    -------
    int
        Total loss expressed in the unit returned by :pyfunc:`get_unit_of_measure`.
    """
    countries = list_countries_with_experience_loss()

    # Defensive programming – ensure we actually received data
    if not countries:
        raise RuntimeError("No countries returned by list_countries_with_experience_loss()")

    losses = [get_experience_loss_for_country(c) for c in countries]
    total_loss = sum(losses)

    # The unit is not required for the numeric answer but we call the tool so
    # that the execution trace shows the intented multi-hop path.
    _ = get_unit_of_measure()

    return total_loss


def main():
    parser = argparse.ArgumentParser(
        description="Calculate total combined experience loss using the provided tools and write it to file."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the answer will be written.",
    )
    args = parser.parse_args()

    total_loss = compute_total_combined_experience_loss()

    # Write the answer as plain text (no extra whitespace or formatting)
    output_path = Path(args.output)
    output_path.write_text(str(total_loss), encoding="utf-8")


if __name__ == "__main__":
    main()