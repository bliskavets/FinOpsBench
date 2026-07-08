import argparse


def main(output_path: str):
    """Compute the total amount difference between bond authorized amounts and amounts drawn.

    The data are taken from the scenario's table. Each record provides the authorized
    amount (in millions) and the amount actually drawn (in millions).  The task is to
    find the total short-fall (i.e., amount lost) across all bonds.
    """

    # Table extracted from the scenario description (values are in millions)
    bonds = [
        {
            "location": "franklin kentucky distribution center",
            "authorized": 54.0,
            "drawn": 51.8,
        },
        {
            "location": "macon georgia distribution center",
            "authorized": 58.0,
            "drawn": 49.9,
        },
        {
            "location": "brentwood tennessee store support center",
            "authorized": 78.0,
            "drawn": 75.3,
        },
    ]

    # Calculate total difference
    total_difference = sum(bond["authorized"] - bond["drawn"] for bond in bonds)

    # Format the answer exactly as expected
    answer = f"$ {int(round(total_difference))} million"

    # Write result
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute total loss from bond authorization to amount drawn.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
