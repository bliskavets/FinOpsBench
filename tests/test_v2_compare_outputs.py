from compare_outputs import (
    compare_answers,
    compare_boolean_answers,
    compare_numeric_answers,
    extract_number_from_answer,
)


def test_extracts_last_number():
    value, precision = extract_number_from_answer("Revenue grew from 100 to 120.5 million")
    assert value == 120.5
    assert precision == 1


def test_extracts_percent_as_fraction():
    value, precision = extract_number_from_answer("The change is 12.5%")
    assert abs(value - 0.125) < 1e-9
    assert precision == 3  # one decimal place + two for the percent conversion


def test_extracts_number_with_thousands_separators():
    value, precision = extract_number_from_answer("Total: 1,234,567")
    assert value == 1234567.0
    assert precision == 0


def test_no_number_found():
    value, precision = extract_number_from_answer("It cannot be determined")
    assert value == "no answer"
    assert precision == 0


def test_numeric_comparison_tolerance_follows_ground_truth_precision():
    # GT has 2 decimal places -> tolerance is 0.6 * 10^-2 = 0.006
    assert compare_numeric_answers("The answer is 3.14159", "3.14")
    assert not compare_numeric_answers("The answer is 3.15", "3.14")


def test_numeric_comparison_rejects_wrong_answer():
    assert not compare_numeric_answers("The answer is 2.9", "3.14159")


def test_numeric_comparison_handles_missing_prediction():
    assert not compare_numeric_answers("I could not find it", "42")


def test_boolean_comparison_is_exact_after_normalisation():
    assert compare_boolean_answers("Yes", "yes")
    assert compare_boolean_answers("  TRUE  ", "yes")
    assert compare_boolean_answers("false", "no")
    assert not compare_boolean_answers("No", "yes")
    # trailing prose is not stripped, so verbose predictions do not match
    assert not compare_boolean_answers("Yes, it increased.", "yes")


def test_compare_answers_dispatches_on_ground_truth_type():
    assert compare_answers("The ratio equals 0.5", "0.5")
    assert compare_answers("Yes", "yes")
    assert not compare_answers("The ratio equals 0.7", "0.5")
