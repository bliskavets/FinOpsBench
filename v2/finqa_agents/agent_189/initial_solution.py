import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute portion of total contractual obligations related to long-term debt.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Data extracted from the scenario's table (amounts are in millions)
    contractual_obligations = {
        "long_term_debt": 4385.5,
        "total": 6097.1,
    }

    # Portion (%) of total contractual obligations attributable to long-term debt
    portion = (contractual_obligations["long_term_debt"] / contractual_obligations["total"]) * 100

    # Round to one decimal place as shown in the answer (71.9%)
    answer = f"{portion:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()