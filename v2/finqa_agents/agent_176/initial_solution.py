import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Data reconstructed from the provided table in the scenario description
    table = {
        "compensation and benefits": {"2012": 4685, "2011": 4681},
        "fuel": {"2012": 3608, "2011": 3581},
        "purchased services and materials": {"2012": 2143, "2011": 2005},
        "depreciation": {"2012": 1760, "2011": 1617},
        "equipment and other rents": {"2012": 1197, "2011": 1167},
        "other": {"2012": 788, "2011": 782},
        "total": {"2012": 14181, "2011": 13833},
    }

    # Calculate the dollar change for the target line item
    equip_change = table["equipment and other rents"]["2012"] - table["equipment and other rents"]["2011"]

    # Calculate the total operating expense change 2012 vs 2011
    total_change = table["total"]["2012"] - table["total"]["2011"]

    # Guard against division by zero
    if total_change == 0:
        raise ValueError("Total change is zero, cannot compute percentage.")

    percent = (equip_change / total_change) * 100

    # Format to one decimal place as in the expected answer "8.6%"
    answer = f"{percent:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()