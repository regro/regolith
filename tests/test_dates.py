import datetime
from datetime import date

import pytest

from regolith.dates import (
    convert_doc_iso_to_date,
    date_to_float,
    day_to_str_int,
    find_gaps_overlaps,
    get_dates,
    get_due_date,
    has_dates,
    has_finished,
    has_started,
    is_after,
    is_before,
    is_between,
    is_current,
    last_day,
    month_to_int,
    month_to_str_int,
)

TEST_DATE = date(2019, 6, 15)
TEST_START_DATE = date(2019, 1, 1)
TEST_END_DATE = date(2019, 2, 5)


@pytest.mark.parametrize(
    "input, expected",
    [
        # Format a month as two digits.
        # C1: Month 1 has one digit. Expect a leading zero in "01".
        pytest.param(1, "01", id="single-digit"),
        # C2: Month 10 already has two digits. Expect "10" unchanged.
        pytest.param(10, "10", id="two-digits"),
        # C3: The abbreviation Oct stands for October. Expect "10".
        pytest.param("Oct", "10", id="october"),
        # C4: The abbreviation Jan stands for January. Expect "01".
        pytest.param("Jan", "01", id="january"),
    ],
)
def test_month_to_str(input, expected):
    assert month_to_str_int(input) == expected


@pytest.mark.parametrize(
    "due_date",
    [
        # Read the same due date from either supported representation.
        # C1: The due date is the string "2020-05-01". Expect a date object for May 1, 2020.
        pytest.param("2020-05-01", id="iso-date"),
        # C2: The due date is already a date object. Expect May 1, 2020 unchanged.
        pytest.param(date(2020, 5, 1), id="date-object"),
    ],
)
def test_get_due_date(due_date):
    assert get_due_date({"due_date": due_date}) == date(2020, 5, 1)


def test_get_due_date_invalid_type():
    # C1: An integer gives only the year. Expect a RuntimeError for the unsupported due date type.
    with pytest.raises(RuntimeError, match="due date not a known type"):
        get_due_date({"due_date": 2020})


@pytest.mark.parametrize(
    "input, expected",
    [
        # Convert names and numbers to the calendar month number.
        # C1: The abbreviated name Jan is supplied. Expect month 1.
        pytest.param("Jan", 1, id="abbreviation"),
        # C2: The month is already the integer 1. Expect 1 unchanged.
        pytest.param(1, 1, id="number"),
        # C3: The full name February is supplied. Expect month 2.
        pytest.param("February", 2, id="full-name"),
    ],
)
def test_month_to_int(input, expected):
    assert month_to_int(input) == expected


@pytest.mark.parametrize(
    "input, expected",
    [
        # Encode the month and day in the fractional part of a year.
        # C1: January 15 uses a numeric month. Expect 2019.0115.
        pytest.param([2019, 1, 15], 2019.0115, id="numeric-month"),
        # C2: May is given with day zero. Expect 2019.05.
        pytest.param([2019, "May", 0], 2019.05, id="zero-day"),
        # C3: February 2 uses the full month name. Expect 2019.0202.
        pytest.param([2019, "February", 2], 2019.0202, id="named-month"),
    ],
)
def test_date_to_float(input, expected):
    assert date_to_float(input[0], input[1], d=input[2]) == expected


@pytest.mark.parametrize(
    "input, expected",
    [
        # Format the day of the month as two digits.
        # C1: Day 1 has one digit. Expect "01".
        pytest.param(1, "01", id="single-digit"),
        # C2: Day 10 already has two digits. Expect "10" unchanged.
        pytest.param(10, "10", id="two-digits"),
    ],
)
def test_day_to_str(input, expected):
    assert day_to_str_int(input) == expected


@pytest.mark.parametrize(
    "input, flag, expected",
    [
        # Check consecutive inclusive ranges, allowing overlaps only when requested.
        pytest.param(  # C1: January 31 and February 1 are consecutive. Expect continuous coverage.
            [(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 2, 1), date(2020, 2, 5))],
            False,
            True,
            id="adjacent",
        ),
        pytest.param(  # C2: The same adjacent ranges arrive in reverse order. Expect them to pass after sorting.
            [(date(2020, 2, 1), date(2020, 2, 5)), (date(2020, 1, 1), date(2020, 1, 31))],
            False,
            True,
            id="reverse-order",
        ),
        pytest.param(  # C3: The second range starts on February 2. Expect failure because February 1 is uncovered.
            [(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 2, 2), date(2020, 2, 5))],
            False,
            False,
            id="one-day-gap",
        ),
        pytest.param(  # C4: Both ranges include January 31. Expect failure when overlaps are forbidden.
            [(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 1, 31), date(2020, 2, 5))],
            False,
            False,
            id="shared-day",
        ),
        pytest.param(  # C5: Both ranges include January 31. Expect success when overlaps are allowed.
            [(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 1, 31), date(2020, 2, 5))],
            True,
            True,
            id="allowed-shared-day",
        ),
        pytest.param(  # C6: Three ranges cover January 1 through February 7 without a break. Expect success.
            [
                (date(2020, 1, 1), date(2020, 1, 31)),
                (date(2020, 2, 1), date(2020, 2, 5)),
                (date(2020, 2, 6), date(2020, 2, 7)),
            ],
            False,
            True,
            id="three-adjacent",
        ),
        pytest.param(  # C7: The last range skips February 6. Expect failure even though the first two ranges meet.
            [
                (date(2020, 1, 1), date(2020, 1, 31)),
                (date(2020, 2, 1), date(2020, 2, 5)),
                (date(2020, 2, 7), date(2020, 2, 7)),
            ],
            False,
            False,
            id="gap-before-last",
        ),
    ],
)
def test_find_gaps_overlaps(input, flag, expected):
    actual = find_gaps_overlaps(input, overlaps_ok=flag)
    assert actual == expected


@pytest.mark.parametrize(
    "next_start, overlaps_ok, expected",
    [
        # A range from January 5 to 7 sits inside a range covering all of January.
        # C1: Overlaps are allowed and the next range starts February 1. Expect no gap after January 31.
        pytest.param(date(2020, 2, 1), True, True, id="adjacent-to-outer"),
        # C2: Overlaps are allowed but the next range starts February 2. Expect a gap on February 1.
        pytest.param(date(2020, 2, 2), True, False, id="gap-after-outer"),
        # C3: Overlaps are forbidden. Expect the January 5 to 7 range to fail the check.
        pytest.param(date(2020, 2, 1), False, False, id="strict"),
    ],
)
def test_find_gaps_overlaps_nested(next_start, overlaps_ok, expected):
    ranges = [
        (date(2020, 1, 5), date(2020, 1, 7)),
        (date(2020, 1, 1), date(2020, 1, 31)),
        (next_start, date(2020, 2, 5)),
    ]
    assert find_gaps_overlaps(ranges, overlaps_ok=overlaps_ok) is expected


def test_convert_doc_iso_to_date():
    # C1: Nested containers include valid and invalid dates. Expect only valid dates to change in the copy.
    doc = {
        "dates": ["2020-02-29", ("2019-02-29", None), {"2020-03-01"}],
        "other": [1, 2.5, TEST_DATE],
    }
    converted = convert_doc_iso_to_date(doc)
    assert converted["dates"] == [date(2020, 2, 29), ("2019-02-29", None), {date(2020, 3, 1)}]
    assert converted["other"] == doc["other"]
    assert doc["dates"][0] == "2020-02-29"


@pytest.mark.parametrize(
    "input, expected",
    [
        # Derive the available dates from complete and partial records.
        pytest.param(  # C1: Only 2020 is given. Expect January 1 through December 31, 2020.
            ({"year": 2020}, None),
            {"begin_date": datetime.date(2020, 1, 1), "end_date": datetime.date(2020, 12, 31)},
            id="year",
        ),
        pytest.param(  # C2: Year 2020 and month 9 are given. Expect September 1 through 30.
            ({"year": 2020, "month": 9}, None),
            {"begin_date": datetime.date(2020, 9, 1), "end_date": datetime.date(2020, 9, 30)},
            id="numeric-month",
        ),
        # C3: The record is empty. Expect no dates.
        pytest.param(({}, None), {}, id="empty"),
        # C4: The year is undecided. Expect no dates even though the month is known.
        pytest.param(({"year": "tbd", "month": 9}, None), {}, id="unknown-year"),
        pytest.param(  # C5: The month is undecided. Expect the whole of 2019.
            ({"year": 2019, "month": "tbd"}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2019, 12, 31)},
            id="unknown-month",
        ),
        pytest.param(  # C6: The month is abbreviated as Sep. Expect September 1 through 30, 2020.
            ({"year": 2020, "month": "Sep"}, None),
            {"begin_date": datetime.date(2020, 9, 1), "end_date": datetime.date(2020, 9, 30)},
            id="abbreviated-month",
        ),
        pytest.param(  # C7: A day is given. Expect September 15, 2020 for the event and both bounds.
            ({"year": 2020, "month": "Sep", "day": 15}, None),
            {
                "begin_date": datetime.date(2020, 9, 15),
                "end_date": datetime.date(2020, 9, 15),
                "date": datetime.date(2020, 9, 15),
            },
            id="specific-day",
        ),
        # C8: Only the start year is given. Expect January 1, 2020 and no end date.
        pytest.param(({"begin_year": 2020}, None), {"begin_date": datetime.date(2020, 1, 1)}, id="begin-year"),
        pytest.param(  # C9: The start is April 2020 with no day. Expect April 1 and no end date.
            ({"begin_year": 2020, "begin_month": 4}, None),
            {"begin_date": datetime.date(2020, 4, 1)},
            id="begin-month",
        ),
        pytest.param(  # C10: All three start fields are numbers. Expect a start on April 5, 2020.
            ({"begin_year": 2020, "begin_month": 4, "begin_day": 5}, None),
            {"begin_date": datetime.date(2020, 4, 5)},
            id="begin-day",
        ),
        pytest.param(  # C11: All three start fields are strings. Expect the same start on April 5, 2020.
            ({"begin_year": "2020", "begin_month": "4", "begin_day": "5"}, None),
            {"begin_date": datetime.date(2020, 4, 5)},
            id="numeric-strings",
        ),
        pytest.param(  # C12: The years run from 2019 to 2020. Expect January 1, 2019 through December 31, 2020.
            ({"begin_year": 2019, "end_year": 2020}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 12, 31)},
            id="year-range",
        ),
        pytest.param(  # C13: The end month is February 2020 with no day. Expect the leap day as the end.
            ({"begin_year": 2019, "end_year": 2020, "end_month": "Feb"}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 2, 29)},
            id="leap-month",
        ),
        # C14: The end day is specified as 10. Expect February 10 instead of the last day of February.
        pytest.param(
            ({"begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 2, 10)},
            id="end-day",
        ),
        pytest.param(  # C15: The explicit start conflicts with 2019. Expect May 9, 2020 as the start.
            (
                {
                    "begin_date": "2020-05-09",
                    "begin_year": 2019,
                    "end_year": 2020,
                    "end_month": "Feb",
                    "end_day": 10,
                },
                None,
            ),
            {"begin_date": datetime.date(2020, 5, 9), "end_date": datetime.date(2020, 2, 10)},
            id="prefer-begin-date",
        ),
        pytest.param(  # C16: The explicit end conflicts with February. Expect May 20 as the end.
            (
                {"end_date": "2020-5-20", "begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10},
                None,
            ),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 5, 20)},
            id="prefer-end-date",
        ),
        pytest.param(  # C17: The event text falls outside the period. Expect May 20 and both bounds.
            ({"date": "2020-5-20", "begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10}, None),
            {
                "begin_date": datetime.date(2019, 1, 1),
                "end_date": datetime.date(2020, 2, 10),
                "date": datetime.date(2020, 5, 20),
            },
            id="event-text",
        ),
        pytest.param(  # C18: The event date falls outside the period. Expect it and both bounds.
            (
                {
                    "date": datetime.date(2020, 5, 20),
                    "begin_year": 2019,
                    "end_year": 2020,
                    "end_month": "Feb",
                    "end_day": 10,
                },
                None,
            ),
            {
                "begin_date": datetime.date(2019, 1, 1),
                "end_date": datetime.date(2020, 2, 10),
                "date": datetime.date(2020, 5, 20),
            },
            id="event-date",
        ),
        pytest.param(  # C19: All three dates are date objects. Expect the event date and both bounds unchanged.
            (
                {
                    "date": datetime.date(2020, 5, 20),
                    "begin_date": datetime.date(2015, 6, 8),
                    "end_date": datetime.date(2025, 10, 4),
                },
                None,
            ),
            {
                "begin_date": datetime.date(2015, 6, 8),
                "end_date": datetime.date(2025, 10, 4),
                "date": datetime.date(2020, 5, 20),
            },
            id="date-objects",
        ),
        pytest.param(  # C20: A submission day is given. Expect February 10 for all four dates.
            ({"submission_day": 10, "submission_year": 2020, "submission_month": "Feb"}, "submission"),
            {
                "begin_date": datetime.date(2020, 2, 10),
                "end_date": datetime.date(2020, 2, 10),
                "submission_date": datetime.date(2020, 2, 10),
                "date": datetime.date(2020, 2, 10),
            },
            id="submission-day",
        ),
        pytest.param(  # C21: The years differ. Expect the submission year, 2019.
            ({"year": 2020, "submission_year": 2019}, "submission"),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2019, 12, 31)},
            id="submission-year",
        ),
    ],
)
def test_get_dates(input, expected):
    actual = get_dates(input[0], input[1])
    assert actual == expected


@pytest.mark.parametrize(
    "fields, expected, warning",
    [
        # Explain ambiguous fields and identify the affected record in each warning.
        pytest.param(  # C1: Only an end year is given. Expect a warning and just the December 31 end date.
            {"end_year": 2020},
            {"end_date": date(2020, 12, 31)},
            "end_year specified without begin_year",
            id="end-only",
        ),
        # C2: Year 2020 conflicts with a 2018 start. Expect a warning and the full 2020 calendar year.
        pytest.param(
            {"year": 2020, "begin_year": 2018},
            {"begin_date": date(2020, 1, 1), "end_date": date(2020, 12, 31)},
            "both year and begin_year",
            id="prefer-year",
        ),
        pytest.param(  # C3: February 2020 conflicts with a 2018 start. Expect a warning and February 1 through 29.
            {"year": 2020, "month": "Feb", "begin_year": 2018},
            {"begin_date": date(2020, 2, 1), "end_date": date(2020, 2, 29)},
            "both year and begin_year",
            id="prefer-month",
        ),
    ],
)
def test_get_dates_warnings(fields, expected, warning, capsys):
    assert get_dates({"_id": "grant-1", **fields}) == expected
    output = capsys.readouterr().out
    assert warning in output
    assert "grant-1" in output


@pytest.mark.parametrize(
    "thing, expected_has_dates",
    [
        # Recognize both ISO date fields and older year-based records.
        # C1: An ISO start date is present. Expect the record to count as dated.
        pytest.param({"begin_date": "2020-01-01"}, True, id="iso-begin-date"),
        # C2: Only the end year and month are present. Expect the end year to count as a date.
        pytest.param({"end_year": 2020, "end_month": "Feb"}, True, id="legacy-end-year"),
        # C3: A year is present without a month or day. Expect the record to count as dated.
        pytest.param({"year": 2020}, True, id="point-year"),
        # C4: A month and day lack a year. Expect no usable date.
        pytest.param({"month": "Feb", "day": 2}, False, id="month-day-only"),
        # C5: The start date is blank and the end year is null. Expect no usable date.
        pytest.param({"begin_date": "", "end_year": None}, False, id="empty-fields"),
    ],
)
def test_has_dates(thing, expected_has_dates):
    assert has_dates(thing) == expected_has_dates


@pytest.mark.parametrize(
    "year, month, expected",
    [
        # Find the last day of February in a leap year.
        # C1: The month is given as 2 in 2020. Expect 29 days.
        pytest.param(2020, 2, 29, id="number"),
        # C2: The month is given as Feb in 2020. Expect 29 days.
        pytest.param(2020, "Feb", 29, id="abbreviation"),
    ],
)
def test_last_day(year, month, expected):
    assert last_day(year, month) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Check whether the period includes June 15, 2019, counting both endpoints.
        # C1: The period starts and ends in 2020. Expect False because the period starts in 2020.
        pytest.param({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False, id="future-period"),
        # C2: The period spans 2019 and 2020. Expect True because June 15 falls inside the period.
        pytest.param({"begin_date": "2019-01-01", "end_date": "2020-12-31"}, True, id="ongoing-period"),
        # C3: Only the January 1 start is given. Expect True because the missing end leaves it open.
        pytest.param({"begin_date": "2019-01-01"}, True, id="open-start"),
        # C4: An open-ended period starts in 2018. Expect True because coverage continues into 2019.
        pytest.param({"begin_year": 2018}, True, id="start-last-year"),
        # C5: An open-ended period starts in 2019. Expect True because the start defaults to January 1.
        pytest.param({"begin_year": 2019}, True, id="start-this-year"),
        # C6: An open-ended period starts in 2020. Expect False because the start is next year.
        pytest.param({"begin_year": 2020}, False, id="start-next-year"),
        # C7: An open-ended period starts in April 2019. Expect True because coverage began on April 1.
        pytest.param({"begin_year": 2019, "begin_month": "Apr"}, True, id="start-earlier-month"),
        # C8: An open-ended period starts in June 2019. Expect True because coverage began on June 1.
        pytest.param({"begin_year": 2019, "begin_month": "Jun"}, True, id="start-this-month"),
        # C9: An open-ended period starts in July 2019. Expect False because July 1 is still ahead.
        pytest.param({"begin_year": 2019, "begin_month": "Jul"}, False, id="start-next-month"),
        # C10: An open-ended period starts on June 14. Expect True because the period began yesterday.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, True, id="start-yesterday"),
        # C11: An open-ended period starts on June 15. Expect True because the first day is included.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, True, id="start-today"),
        # C12: An open-ended period starts on June 16. Expect False because the start is tomorrow.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False, id="start-tomorrow"),
        # C13: The record covers 2018 only. Expect False because coverage ended in December.
        pytest.param({"year": 2018}, False, id="last-year"),
        # C14: The record covers 2019 only. Expect True because June 15 falls in 2019.
        pytest.param({"year": 2019}, True, id="this-year"),
        # C15: The record covers 2020 only. Expect False because coverage starts next year.
        pytest.param({"year": 2020}, False, id="next-year"),
        # C16: The record covers April 2019 only. Expect False because April 30 has passed.
        pytest.param({"year": 2019, "month": "Apr"}, False, id="earlier-month"),
        # C17: The record covers June 2019 only. Expect True because June 15 falls within June.
        pytest.param({"year": 2019, "month": "Jun"}, True, id="this-month"),
        # C18: The record covers July 2019 only. Expect False because July has yet to begin.
        pytest.param({"year": 2019, "month": "Jul"}, False, id="next-month"),
        # C19: The record covers June 14 only. Expect False because coverage ended yesterday.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, False, id="yesterday"),
        # C20: The record covers June 15 only. Expect True because both bounds include today.
        pytest.param({"year": 2019, "month": "Jun", "day": 15}, True, id="today"),
        # C21: The record covers June 16 only. Expect False because coverage starts tomorrow.
        pytest.param({"year": 2019, "month": "Jun", "day": 16}, False, id="tomorrow"),
    ],
)
def test_is_current(thing, expected, now=TEST_DATE):
    assert is_current(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Check whether the first day is on or before June 15, 2019.
        # C1: The period starts and ends in 2020. Expect False because the first day is in 2020.
        pytest.param({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False, id="future-period"),
        # C2: The period spans 2019 and 2020. Expect True because the period began in January.
        pytest.param({"begin_date": "2019-01-01", "end_date": "2020-12-31"}, True, id="ongoing-period"),
        # C3: Only the January 1 start is given. Expect True because January 1 has passed.
        pytest.param({"begin_date": "2019-01-01"}, True, id="open-start"),
        # C4: An open-ended period starts in 2018. Expect True because the start was last year.
        pytest.param({"begin_year": 2018}, True, id="start-last-year"),
        # C5: An open-ended period starts in 2019. Expect True because the start defaults to January 1.
        pytest.param({"begin_year": 2019}, True, id="start-this-year"),
        # C6: An open-ended period starts in 2020. Expect False because the start is next year.
        pytest.param({"begin_year": 2020}, False, id="start-next-year"),
        # C7: An open-ended period starts in April 2019. Expect True because April 1 has passed.
        pytest.param({"begin_year": 2019, "begin_month": "Apr"}, True, id="start-earlier-month"),
        # C8: An open-ended period starts in June 2019. Expect True because the start defaults to June 1.
        pytest.param({"begin_year": 2019, "begin_month": "Jun"}, True, id="start-this-month"),
        # C9: An open-ended period starts in July 2019. Expect False because July 1 is still ahead.
        pytest.param({"begin_year": 2019, "begin_month": "Jul"}, False, id="start-next-month"),
        # C10: An open-ended period starts on June 14. Expect True because the period began yesterday.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, True, id="start-yesterday"),
        # C11: An open-ended period starts on June 15. Expect True because the first day counts.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, True, id="start-today"),
        # C12: An open-ended period starts on June 16. Expect False because the start is tomorrow.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False, id="start-tomorrow"),
        # C13: The record covers 2018 only. Expect True because it began in January 2018.
        pytest.param({"year": 2018}, True, id="last-year"),
        # C14: The record covers 2019 only. Expect True because it began on January 1.
        pytest.param({"year": 2019}, True, id="this-year"),
        # C15: The record covers 2020 only. Expect False because January 1, 2020 is still ahead.
        pytest.param({"year": 2020}, False, id="next-year"),
        # C16: The record covers April 2019 only. Expect True because April 1 has passed.
        pytest.param({"year": 2019, "month": "Apr"}, True, id="earlier-month"),
        # C17: The record covers June 2019 only. Expect True because it began on June 1.
        pytest.param({"year": 2019, "month": "Jun"}, True, id="this-month"),
        # C18: The record covers July 2019 only. Expect False because July 1 is still ahead.
        pytest.param({"year": 2019, "month": "Jul"}, False, id="next-month"),
        # C19: The record covers June 14 only. Expect True because it started yesterday.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, True, id="yesterday"),
        # C20: The record covers June 15 only. Expect True because today counts as the start.
        pytest.param({"year": 2019, "month": "Jun", "day": 15}, True, id="today"),
        # C21: The record covers June 16 only. Expect False because it starts tomorrow.
        pytest.param({"year": 2019, "month": "Jun", "day": 16}, False, id="tomorrow"),
    ],
)
def test_has_started(thing, expected, now=TEST_DATE):
    assert has_started(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Check whether the last day is strictly before June 15, 2019.
        # C1: The period starts and ends in 2020. Expect False because the last day is in 2020.
        pytest.param({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False, id="future-period"),
        # C2: The period ends on June 15, 2019. Expect False because June 15 still counts.
        pytest.param({"begin_date": "2019-01-01", "end_date": "2019-06-15"}, False, id="ends-today"),
        # C3: Only the January 1 start is given. Expect False because there is no end date.
        pytest.param({"begin_date": "2019-01-01"}, False, id="open-start"),
        # C4: An open-ended period starts in 2018. Expect False because there is no end date.
        pytest.param({"begin_year": 2018}, False, id="start-last-year"),
        # C5: An open-ended period starts in 2019. Expect False because there is no end date.
        pytest.param({"begin_year": 2019}, False, id="start-this-year"),
        # C6: An open-ended period starts in 2020. Expect False because the period has yet to start.
        pytest.param({"begin_year": 2020}, False, id="start-next-year"),
        # C7: An open-ended period starts in April 2019. Expect False because there is no end date.
        pytest.param({"begin_year": 2019, "begin_month": "Apr"}, False, id="start-earlier-month"),
        # C8: An open-ended period starts in June 2019. Expect False because there is no end date.
        pytest.param({"begin_year": 2019, "begin_month": "Jun"}, False, id="start-this-month"),
        # C9: An open-ended period starts in July 2019. Expect False because the period has yet to start.
        pytest.param({"begin_year": 2019, "begin_month": "Jul"}, False, id="start-next-month"),
        # C10: An open-ended period starts on June 14. Expect False because there is no end date.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, False, id="start-yesterday"),
        # C11: An open-ended period starts on June 15. Expect False because today is only the first day.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, False, id="start-today"),
        # C12: An open-ended period starts on June 16. Expect False because the period has yet to start.
        pytest.param({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False, id="start-tomorrow"),
        # C13: The record covers 2018 only. Expect True because December 31, 2018 has passed.
        pytest.param({"year": 2018}, True, id="last-year"),
        # C14: The record covers 2019 only. Expect False because December 31 is still ahead.
        pytest.param({"year": 2019}, False, id="this-year"),
        # C15: The record covers 2020 only. Expect False because it ends next year.
        pytest.param({"year": 2020}, False, id="next-year"),
        # C16: The record covers April 2019 only. Expect True because April 30 has passed.
        pytest.param({"year": 2019, "month": "Apr"}, True, id="earlier-month"),
        # C17: The record covers June 2019 only. Expect False because June 30 is still ahead.
        pytest.param({"year": 2019, "month": "Jun"}, False, id="this-month"),
        # C18: The record covers July 2019 only. Expect False because July 31 is still ahead.
        pytest.param({"year": 2019, "month": "Jul"}, False, id="next-month"),
        # C19: The record covers June 14 only. Expect True because it ended yesterday.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, True, id="yesterday"),
        # C20: The record covers June 15 only. Expect False because the last day is still included.
        pytest.param({"year": 2019, "month": "Jun", "day": 15}, False, id="today"),
        # C21: The record covers June 16 only. Expect False because its last day is tomorrow.
        pytest.param({"year": 2019, "month": "Jun", "day": 16}, False, id="tomorrow"),
    ],
)
def test_has_finished(thing, expected, now=TEST_DATE):
    assert has_finished(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Compare each event with June 15, 2019, excluding the reference day.
        # C1: The event is on June 14. Expect True because it precedes June 15.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, True, id="yesterday"),
        # C2: The event is on June 15. Expect False on the reference day.
        pytest.param({"year": 2019, "month": "Jun", "day": 15}, False, id="today"),
        # C3: The event is on June 16. Expect False because it follows June 15.
        pytest.param({"year": 2019, "month": "Jun", "day": 16}, False, id="tomorrow"),
        # C4: The ISO date is April 15. Expect True because April precedes June.
        pytest.param({"date": "2019-04-15"}, True, id="earlier-iso"),
        # C5: The ISO date is August 10. Expect False because August follows June.
        pytest.param({"date": "2019-08-10"}, False, id="later-iso"),
    ],
)
def test_is_before(thing, expected, now=TEST_DATE):
    assert is_before(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Compare each event with June 15, 2019, excluding the reference day.
        # C1: The event is on June 14. Expect False because it precedes June 15.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, False, id="yesterday"),
        # C2: The event is on June 15. Expect False on the reference day.
        pytest.param({"year": 2019, "month": "Jun", "day": 15}, False, id="today"),
        # C3: The event is on June 16. Expect True because it follows June 15.
        pytest.param({"year": 2019, "month": "Jun", "day": 16}, True, id="tomorrow"),
        # C4: The ISO date is April 15. Expect False because April precedes June.
        pytest.param({"date": "2019-04-15"}, False, id="earlier-iso"),
        # C5: The ISO date is August 10. Expect True because August follows June.
        pytest.param({"date": "2019-08-10"}, True, id="later-iso"),
    ],
)
def test_is_after(thing, expected, now=TEST_DATE):
    assert is_after(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing, expected",
    [
        # Look for dates strictly between January 1 and February 5, 2019.
        # C1: The event is on June 14. Expect False because the window closed in February.
        pytest.param({"year": 2019, "month": "Jun", "day": 14}, False, id="later-day"),
        # C2: The event is on January 15. Expect True because it falls inside the window.
        pytest.param({"year": 2019, "month": "Jan", "day": 15}, True, id="mid-january"),
        # C3: The event is on January 2. Expect True one day after the start.
        pytest.param({"year": 2019, "month": "Jan", "day": 2}, True, id="after-start"),
        # C4: The ISO date is April 15. Expect False because it follows February 5.
        pytest.param({"date": "2019-04-15"}, False, id="later-iso"),
        # C5: The ISO date is February 3. Expect True two days before the end.
        pytest.param({"date": "2019-02-03"}, True, id="inside-iso"),
    ],
)
def test_is_between(thing, expected, start=TEST_START_DATE, end=TEST_END_DATE):
    assert is_between(thing, start=start, end=end) == expected


def test_date_comparisons_default_to_today(mocker):
    clock = mocker.patch("regolith.dates.datetime", wraps=datetime)
    clock.date.today.return_value = TEST_DATE

    # C1: A period begins and ends today. Expect it to be current and started, with today still included.
    period = {"begin_date": TEST_DATE, "end_date": TEST_DATE}
    assert is_current(period)
    assert has_started(period)
    assert not has_finished(period)

    # C2: An event falls on the default comparison day. Expect all three strict comparisons to be false.
    point = {"date": TEST_DATE}
    assert not is_before(point)
    assert not is_after(point)
    assert not is_between(point)


@pytest.mark.parametrize(
    "compare, field",
    [
        # Supply only an end date. Each error must name the required field and the document.
        # C1: Checking whether the grant is current needs a start. Expect TypeError naming begin_date.
        pytest.param(is_current, "begin_date", id="current"),
        # C2: Checking whether the grant has started needs a start. Expect TypeError naming begin_date.
        pytest.param(has_started, "begin_date", id="started"),
        # C3: A strict before comparison needs an event day. Expect TypeError naming date.
        pytest.param(is_before, "date", id="before"),
        # C4: A strict after comparison needs an event day. Expect TypeError naming date.
        pytest.param(is_after, "date", id="after"),
    ],
)
def test_date_comparisons_missing_field(compare, field):
    with pytest.raises(TypeError, match=f"Cannot find {field} .*grant-1"):
        compare({"_id": "grant-1", "end_date": TEST_DATE}, now=TEST_DATE)
