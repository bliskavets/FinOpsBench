import argparse

from tools import get_pretax_loss_millions, million_to_dollar


def compute_discontinued_loss_improvement(year_newer: int, year_older: int) -> int:
    """Return how much the discontinued–operations pretax loss *improved* from
    *year_older* to *year_newer*.

    The function fetches the pretax-loss figures (expressed in millions of
    dollars) for the two years via the dedicated tools, computes the absolute
    difference between them, and finally converts the delta from millions to
    plain dollars.
    """
    loss_newer_m = get_pretax_loss_millions(year_newer)
    loss_older_m = get_pretax_loss_millions(year_older)

    # An "improvement" is simply the numeric reduction in loss.  We take the
    # absolute value so the sign does not matter.
    delta_m = abs(loss_newer_m - loss_older_m)
    return million_to_dollar(delta_m)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # The question specifically asks about the change in 2001 relative to 2000.
    answer_dollars = compute_discontinued_loss_improvement(2001, 2000)

    with open(args.output, "w") as f:
        f.write(str(answer_dollars))


if __name__ == "__main__":
    main()
