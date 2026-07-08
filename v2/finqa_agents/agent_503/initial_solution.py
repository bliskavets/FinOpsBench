import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of noncancelable operating leases in total obligations.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Values obtained from the contractual obligations table in the scenario description.
    noncancelable_operating_leases_total = 185  # in millions of dollars
    total_contractual_obligations = 345         # in millions of dollars

    # Compute the percentage contribution of non-cancelable operating leases to the total.
    percentage = int((noncancelable_operating_leases_total / total_contractual_obligations) * 100)

    answer = f"{percentage}%"

    # Write the answer to the provided output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()