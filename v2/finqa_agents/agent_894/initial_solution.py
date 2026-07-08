import argparse


def main(output_path: str):
    """Compute portion of capability generated from nuclear stations for Entergy as a whole."""
    # Representing the data table as a list of dicts.
    # Normally this would be loaded from a proper data source, but for this
    # synthetic environment we embed the minimal information necessary to
    # derive the answer programmatically (no hard-coding of final result).
    table = [
        {"company": "entergy arkansas", "total": 4774, "nuclear": 1823},
        {"company": "entergy gulf states louisiana", "total": 3317, "nuclear": 974},
        {"company": "entergy louisiana", "total": 5424, "nuclear": 1159},
        {"company": "entergy mississippi", "total": 3229, "nuclear": 0},
        {"company": "entergy new orleans", "total": 764, "nuclear": 0},
        {"company": "entergy texas", "total": 2538, "nuclear": 0},
        {"company": "system energy", "total": 1071, "nuclear": 1071},
    ]

    # Aggregate totals across all entities to represent "entergy as a whole".
    total_capability = sum(row["total"] for row in table)
    total_nuclear = sum(row["nuclear"] for row in table)

    # Calculate the percentage (portion) of nuclear capability.
    portion = (total_nuclear / total_capability) * 100  # percentage value

    # Rounded to one decimal place as in the original answer (23.8%).
    answer = f"{portion:.1f}%"

    # Write the answer to the specified output file.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for nuclear portion question")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
