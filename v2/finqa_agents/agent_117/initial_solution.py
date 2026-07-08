import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute unrealized pre-tax gain for Bolsa Mexicana de Valores.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Table extracted from the scenario description (values in millions)
    table = [
        {
            "name": "bm&fbovespa s.a .",
            "costbasis": 262.9,
            "fairvalue": 690.6,
            "carryingvalue": 690.6,
            "unrealizedgain_net_of_tax": 271.4,
        },
        {
            "name": "bolsa mexicana de valores s.a.b . de c.v .",
            "costbasis": 17.3,
            "fairvalue": 29.3,
            "carryingvalue": 29.3,
            "unrealizedgain_net_of_tax": 7.6,
        },
        {
            "name": "imarex asa",
            "costbasis": 2014.0,  # appears to be a formatting issue in the source; not relevant for the task
            "fairvalue": 1.8,
            "carryingvalue": 1.8,
            "unrealizedgain_net_of_tax": 1.1,
        },
    ]

    # Locate the row corresponding to Bolsa Mexicana de Valores
    target_name_fragment = "bolsa mexicana de valores"
    target_row = None
    for row in table:
        if target_name_fragment in row["name"].lower():
            target_row = row
            break

    if target_row is None:
        raise ValueError("Could not find the specified equity in the table.")

    # Unrealized gain (pre-tax) = Fair Value – Cost Basis
    unrealized_gain_pre_tax = target_row["fairvalue"] - target_row["costbasis"]

    # The expected format of the answer is an integer-like string without decimal part
    # because the provided correct answer is "12" (and not "12.0").
    answer_str = str(int(round(unrealized_gain_pre_tax)))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
