import argparse

from tools import (
    fetch_volume_weather_variance,
    fetch_transmission_equalization_variance,
)


def calculate_ratio() -> int:
    """Compute the ratio between the volume/weather variance and the
    transmission-equalization variance.

    Returns
    -------
    int
        The ratio as an integer. The expected value for the scenario is –1.
    """
    volume_weather = fetch_volume_weather_variance()
    transmission_eq = fetch_transmission_equalization_variance()

    if transmission_eq == 0:
        raise ZeroDivisionError(
            "Transmission equalization variance is zero; cannot compute ratio."
        )

    ratio = volume_weather / transmission_eq

    # In this scenario the ratio is exactly –1.  If the division yields an
    # integer value, cast it to int for a cleaner answer; otherwise return the
    # float as-is.
    return int(ratio) if ratio.is_integer() else ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer should be written.",
    )
    args = parser.parse_args()

    answer = calculate_ratio()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
