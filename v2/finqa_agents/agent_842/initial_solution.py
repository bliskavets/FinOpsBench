import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Data extracted from the contractual-obligations table contained in the scenario description.
    # (dollars in millions)
    contractual_obligations_table = {
        "long_term_debt": 5342,
        "operating_leases": 536,
        "purchase_obligations": 746,
        "total": 6624,
    }

    purchase_obligations = contractual_obligations_table["purchase_obligations"]
    total_obligations = contractual_obligations_table["total"]

    # Calculate the percentage (rounded to the nearest whole percent as is common in narrative financial discussion).
    percentage = round((purchase_obligations / total_obligations) * 100)

    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()