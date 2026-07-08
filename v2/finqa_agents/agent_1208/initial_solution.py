import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Hard-coded snapshot of the numerical information embedded in the disclosure
    # (values are expressed in thousands as presented in the table)
    financials_2006 = {
        "men": 255_681,           # Net sales from Men’s product category in 2006 (in thousands)
        "total_net_revenues": 430_689  # Total net revenues in 2006 (in thousands)
    }

    men_sales = financials_2006["men"]
    total_revenues = financials_2006["total_net_revenues"]

    # Compute the share of men’s sales in total net revenues (percentage with one decimal place)
    percent = round(men_sales / total_revenues * 100, 1)
    answer = f"{percent}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()