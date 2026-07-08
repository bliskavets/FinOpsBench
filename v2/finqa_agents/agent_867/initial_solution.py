import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # Hard-coded representation of the table that appears in the scenario description.
    # Each entry contains the cumulative total return (assuming $100 invested on 12/31/05) at each year-end.
    table = {
        "cme group inc.": {
            2006: 139.48,
            2007: 188.81,
            2008: 58.66,
            2009: 96.37,
            2010: 93.73,
        },
        "s&p 500": {
            2006: 115.80,
            2007: 122.16,
            2008: 76.96,
            2009: 97.33,
            2010: 111.99,
        },
        "old peer group": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 87.61,
        },
        "new peer group": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 87.61,
        },
    }

    # According to the scenario description, the five-year performance comparison question boils down to
    # comparing the cumulative value on 12/31/2010 that started from $100 on 12/31/2005.
    cme_final = table["cme group inc."][2010]
    new_peer_final = table["new peer group"][2010]

    answer = "yes" if cme_final > new_peer_final else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()