import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # --- Extracted figures from the 2013 re-organization table (in millions USD) ---
    professional_fees = 199  # Professional fees in 2013
    total_reorg_costs = 2640  # Total re-organization items net in 2013

    # Compute the percentage that professional fees represent of the total
    percent = (professional_fees / total_reorg_costs) * 100  # raw percentage value

    # Format to one decimal place followed by a percent sign, e.g. "7.5%"
    formatted_answer = f"{percent:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(formatted_answer)


if __name__ == "__main__":
    main()