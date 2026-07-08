import argparse
import json

# The scenario description includes a table that lists, among other things,
# cost basis and fair value for several equity investments as of year-end 2012.
# We reproduce the relevant structured information from that table below so it
# can be processed programmatically.  (In a production setting this structure
# would be obtained by parsing the disclosure text/table rather than being
# manually typed.)

table_rows = [
    {
        "investment": "bm&fbovespa s.a .",
        "cost_basis_millions": 262.9,
        "fair_value_millions": 690.6,
        "carrying_value_millions": 690.6,
        "unrealized_gain_net_of_tax_millions": 271.4,
    },
    {
        "investment": "bolsa mexicana de valores s.a.b . de c.v .",
        "cost_basis_millions": 17.3,
        "fair_value_millions": 29.3,
        "carrying_value_millions": 29.3,
        "unrealized_gain_net_of_tax_millions": 7.6,
    },
    {
        "investment": "imarex asa",
        "cost_basis_millions": 1.8,
        "fair_value_millions": 1.8,
        "carrying_value_millions": 1.8,
        "unrealized_gain_net_of_tax_millions": 1.1,
    },
]


def compute_ratio(investment_name: str) -> float:
    """Return the ratio of fair value to cost basis for the chosen investment."""
    for row in table_rows:
        if row["investment"].lower().strip() == investment_name.lower().strip():
            fair_value = row["fair_value_millions"]
            cost_basis = row["cost_basis_millions"]
            if cost_basis == 0:
                raise ValueError("Cost basis is zero; cannot compute ratio.")
            return fair_value / cost_basis
    raise ValueError(f"Investment '{investment_name}' not found in the table.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # We are asked: "in 2012 what was the ratio of the bm&fbovespa s.a . fair value to the cost basis"
    ratio = compute_ratio("bm&fbovespa s.a .")

    # The disclosure values are given in millions, so ratio is unit-less.
    # Round to two decimal places to match the expected presentation (2.63)
    answer_str = f"{ratio:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()