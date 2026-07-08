import argparse

from tools import get_ars_fair_value_by_year


def main():
    """Compute the decrease in ARS fair value between 2009 and 2008 using the exposed tools."""
    parser = argparse.ArgumentParser(
        description="Determine the decline (in millions) in ARS fair value from 2008 to 2009."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer is written.")
    args = parser.parse_args()

    # Retrieve fair-value figures through the tool layer (indirect DB access)
    fv_2008 = get_ars_fair_value_by_year(2008)
    fv_2009 = get_ars_fair_value_by_year(2009)

    decrease = fv_2008 - fv_2009  # positive number represents a drop

    # Format: if the value is an integer (e.g., 12.0) present it without decimal part
    if decrease.is_integer():
        answer_str = str(int(decrease))
    else:
        answer_str = str(decrease)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()