import argparse
from tools import get_matching_contribution, add_two_numbers

def main():
    # Obtain the individual matching contributions for the two years of
    # interest through the database-backed tool abstraction.
    contrib_2016 = get_matching_contribution(2016)
    contrib_2015 = get_matching_contribution(2015)

    # Combine the two figures using the dedicated arithmetic tool.  This keeps
    # the reasoning path multi-hop (two retrievals + one arithmetic step).
    total = add_two_numbers(contrib_2016, contrib_2015)
    return str(total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
