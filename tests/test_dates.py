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
    "input,expected",
    [
        (1, "01"),
        (10, "10"),
        ("Oct", "10"),
        ("Jan", "01"),
    ],
)
def test_month_to_str(input, expected):
    assert month_to_str_int(input) == expected


@pytest.mark.parametrize(
    "due_date",
    [
        # C1: A date stored as ISO text, expect a parsed date
        pytest.param("2020-05-01", id="iso-date"),
        # C2: An existing date, expect the same day
        pytest.param(date(2020, 5, 1), id="date-object"),
    ],
)
def test_get_due_date(due_date):
    assert get_due_date({"due_date": due_date}) == date(2020, 5, 1)


def test_get_due_date_invalid_type():
    # A year alone does not identify a due date.
    with pytest.raises(RuntimeError, match="due date not a known type"):
        get_due_date({"due_date": 2020})


@pytest.mark.parametrize(
    "input,expected",
    [("Jan", 1), (1, 1), ("February", 2)],
)
def test_month_to_int(input, expected):
    assert month_to_int(input) == expected


@pytest.mark.parametrize(
    "input,expected",
    [([2019, 1, 15], 2019.0115), ([2019, "May", 0], 2019.05), ([2019, "February", 2], 2019.0202)],
)
def test_date_to_float(input, expected):
    assert date_to_float(input[0], input[1], d=input[2]) == expected


@pytest.mark.parametrize(
    "input,expected",
    [
        (1, "01"),
        (10, "10"),
    ],
)
def test_day_to_str(input, expected):
    assert day_to_str_int(input) == expected


@pytest.mark.parametrize(
    "input,flag,expected",
    [
        ([(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 2, 1), date(2020, 2, 5))], False, True),
        ([(date(2020, 2, 1), date(2020, 2, 5)), (date(2020, 1, 1), date(2020, 1, 31))], False, True),
        ([(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 2, 2), date(2020, 2, 5))], False, False),
        ([(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 1, 31), date(2020, 2, 5))], False, False),
        ([(date(2020, 1, 1), date(2020, 1, 31)), (date(2020, 1, 31), date(2020, 2, 5))], True, True),
        (
            [
                (date(2020, 1, 1), date(2020, 1, 31)),
                (date(2020, 2, 1), date(2020, 2, 5)),
                (date(2020, 2, 6), date(2020, 2, 7)),
            ],
            False,
            True,
        ),
        (
            [
                (date(2020, 1, 1), date(2020, 1, 31)),
                (date(2020, 2, 1), date(2020, 2, 5)),
                (date(2020, 2, 7), date(2020, 2, 7)),
            ],
            False,
            False,
        ),
    ],
)
def test_find_gaps_overlaps(input, flag, expected):
    actual = find_gaps_overlaps(input, overlaps_ok=flag)
    assert actual == expected


@pytest.mark.parametrize(
    "next_start, overlaps_ok, expected",
    [
        # C1: The outer range covers January, expect no gap
        pytest.param(date(2020, 2, 1), True, True, id="adjacent-to-outer"),
        # C2: February 1 is uncovered, expect a gap
        pytest.param(date(2020, 2, 2), True, False, id="gap-after-outer"),
        # C3: The inner range overlaps the outer one, expect rejection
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
    # Convert ISO values recursively, preserving container types and the original document.
    doc = {
        "dates": ["2020-02-29", ("2019-02-29", None), {"2020-03-01"}],
        "other": [1, 2.5, TEST_DATE],
    }
    converted = convert_doc_iso_to_date(doc)
    assert converted["dates"] == [date(2020, 2, 29), ("2019-02-29", None), {date(2020, 3, 1)}]
    assert converted["other"] == doc["other"]
    assert doc["dates"][0] == "2020-02-29"


@pytest.mark.parametrize(
    "input,expected",
    [
        (
            ({"year": 2020}, None),
            {"begin_date": datetime.date(2020, 1, 1), "end_date": datetime.date(2020, 12, 31)},
        ),
        (
            ({"year": 2020, "month": 9}, None),
            {"begin_date": datetime.date(2020, 9, 1), "end_date": datetime.date(2020, 9, 30)},
        ),
        (({}, None), {}),
        (({"year": "tbd", "month": 9}, None), {}),
        (
            ({"year": 2019, "month": "tbd"}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2019, 12, 31)},
        ),
        (
            ({"year": 2020, "month": 9}, None),
            {"begin_date": datetime.date(2020, 9, 1), "end_date": datetime.date(2020, 9, 30)},
        ),
        (
            ({"year": 2020, "month": "Sep", "day": 15}, None),
            {
                "begin_date": datetime.date(2020, 9, 15),
                "end_date": datetime.date(2020, 9, 15),
                "date": datetime.date(2020, 9, 15),
            },
        ),
        (({"begin_year": 2020}, None), {"begin_date": datetime.date(2020, 1, 1)}),
        (({"begin_year": 2020, "begin_month": 4}, None), {"begin_date": datetime.date(2020, 4, 1)}),
        (
            ({"begin_year": 2020, "begin_month": 4, "begin_day": 5}, None),
            {"begin_date": datetime.date(2020, 4, 5)},
        ),
        (
            ({"begin_year": "2020", "begin_month": "4", "begin_day": "5"}, None),
            {"begin_date": datetime.date(2020, 4, 5)},
        ),
        (
            ({"begin_year": 2019, "end_year": 2020}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 12, 31)},
        ),
        (
            ({"begin_year": 2019, "end_year": 2020, "end_month": "Feb"}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 2, 29)},
        ),
        (
            ({"begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10}, None),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 2, 10)},
        ),
        (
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
        ),
        (
            (
                {"end_date": "2020-5-20", "begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10},
                None,
            ),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2020, 5, 20)},
        ),
        (
            ({"date": "2020-5-20", "begin_year": 2019, "end_year": 2020, "end_month": "Feb", "end_day": 10}, None),
            {
                "begin_date": datetime.date(2019, 1, 1),
                "end_date": datetime.date(2020, 2, 10),
                "date": datetime.date(2020, 5, 20),
            },
        ),
        (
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
        ),
        (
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
        ),
        (
            ({"submission_day": 10, "submission_year": 2020, "submission_month": "Feb"}, "submission"),
            {
                "begin_date": datetime.date(2020, 2, 10),
                "end_date": datetime.date(2020, 2, 10),
                "submission_date": datetime.date(2020, 2, 10),
                "date": datetime.date(2020, 2, 10),
            },
        ),
        (
            ({"year": 2020, "submission_year": 2019}, "submission"),
            {"begin_date": datetime.date(2019, 1, 1), "end_date": datetime.date(2019, 12, 31)},
        ),
    ],
)
def test_get_dates(input, expected):
    actual = get_dates(input[0], input[1])
    assert actual == expected


@pytest.mark.parametrize(
    "fields, expected, warning",
    [
        pytest.param(  # C1: No beginning, expect only the end
            {"end_year": 2020},
            {"end_date": date(2020, 12, 31)},
            "end_year specified without begin_year",
            id="end-only",
        ),
        pytest.param(  # C2: A year overrides the start, expect a full year
            {"year": 2020, "begin_year": 2018},
            {"begin_date": date(2020, 1, 1), "end_date": date(2020, 12, 31)},
            "both year and begin_year",
            id="prefer-year",
        ),
        pytest.param(  # C3: A month narrows the year, expect all of February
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


# Test detection of date information in either the ISO or the legacy style
@pytest.mark.parametrize(
    "thing, expected_has_dates",
    [
        # C1: an ISO begin_date, expect True
        pytest.param({"begin_date": "2020-01-01"}, True, id="iso-begin-date"),
        # C2: a legacy end_year, expect True
        pytest.param({"end_year": 2020, "end_month": "Feb"}, True, id="legacy-end-year"),
        # C3: a point-in-time year, expect True
        pytest.param({"year": 2020}, True, id="point-year"),
        # C4: only a month and day with no year or date, expect False
        pytest.param({"month": "Feb", "day": 2}, False, id="month-day-only"),
        # C5: date fields present but empty, expect False
        pytest.param({"begin_date": "", "end_year": None}, False, id="empty-fields"),
    ],
)
def test_has_dates(thing, expected_has_dates):
    assert has_dates(thing) == expected_has_dates


@pytest.mark.parametrize("year,month,expected", [(2020, 2, 29), (2020, "Feb", 29)])
def test_last_day(year, month, expected):
    assert last_day(year, month) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False),
        ({"begin_date": "2019-01-01", "end_date": "2020-12-31"}, True),
        ({"begin_date": "2019-01-01"}, True),
        ({"begin_year": 2018}, True),
        ({"begin_year": 2019}, True),
        ({"begin_year": 2020}, False),
        ({"begin_year": 2019, "begin_month": "Apr"}, True),
        ({"begin_year": 2019, "begin_month": "Jun"}, True),
        ({"begin_year": 2019, "begin_month": "Jul"}, False),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, True),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, True),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False),
        ({"year": 2018}, False),
        ({"year": 2019}, True),
        ({"year": 2020}, False),
        ({"year": 2019, "month": "Apr"}, False),
        ({"year": 2019, "month": "Jun"}, True),
        ({"year": 2019, "month": "Jul"}, False),
        ({"year": 2019, "month": "Jun", "day": 14}, False),
        ({"year": 2019, "month": "Jun", "day": 15}, True),
        ({"year": 2019, "month": "Jun", "day": 16}, False),
    ],
)
def test_is_current(thing, expected, now=TEST_DATE):
    assert is_current(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False),
        ({"begin_date": "2019-01-01", "end_date": "2020-12-31"}, True),
        ({"begin_date": "2019-01-01"}, True),
        ({"begin_year": 2018}, True),
        ({"begin_year": 2019}, True),
        ({"begin_year": 2020}, False),
        ({"begin_year": 2019, "begin_month": "Apr"}, True),
        ({"begin_year": 2019, "begin_month": "Jun"}, True),
        ({"begin_year": 2019, "begin_month": "Jul"}, False),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, True),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, True),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False),
        ({"year": 2018}, True),
        ({"year": 2019}, True),
        ({"year": 2020}, False),
        ({"year": 2019, "month": "Apr"}, True),
        ({"year": 2019, "month": "Jun"}, True),
        ({"year": 2019, "month": "Jul"}, False),
        ({"year": 2019, "month": "Jun", "day": 14}, True),
        ({"year": 2019, "month": "Jun", "day": 15}, True),
        ({"year": 2019, "month": "Jun", "day": 16}, False),
    ],
)
def test_has_started(thing, expected, now=TEST_DATE):
    assert has_started(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"begin_date": "2020-01-01", "end_date": "2020-12-31"}, False),
        ({"begin_date": "2019-01-01", "end_date": "2019-06-15"}, False),
        ({"begin_date": "2019-01-01"}, False),
        ({"begin_year": 2018}, False),
        ({"begin_year": 2019}, False),
        ({"begin_year": 2020}, False),
        ({"begin_year": 2019, "begin_month": "Apr"}, False),
        ({"begin_year": 2019, "begin_month": "Jun"}, False),
        ({"begin_year": 2019, "begin_month": "Jul"}, False),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 14}, False),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 15}, False),
        ({"begin_year": 2019, "begin_month": "Jun", "begin_day": 16}, False),
        ({"year": 2018}, True),
        ({"year": 2019}, False),
        ({"year": 2020}, False),
        ({"year": 2019, "month": "Apr"}, True),
        ({"year": 2019, "month": "Jun"}, False),
        ({"year": 2019, "month": "Jul"}, False),
        ({"year": 2019, "month": "Jun", "day": 14}, True),
        ({"year": 2019, "month": "Jun", "day": 15}, False),
        ({"year": 2019, "month": "Jun", "day": 16}, False),
    ],
)
def test_has_finished(thing, expected, now=TEST_DATE):
    assert has_finished(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"year": 2019, "month": "Jun", "day": 14}, True),
        ({"year": 2019, "month": "Jun", "day": 15}, False),
        ({"year": 2019, "month": "Jun", "day": 16}, False),
        ({"date": "2019-04-15"}, True),
        ({"date": "2019-08-10"}, False),
    ],
)
def test_is_before(thing, expected, now=TEST_DATE):
    assert is_before(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"year": 2019, "month": "Jun", "day": 14}, False),
        ({"year": 2019, "month": "Jun", "day": 15}, False),
        ({"year": 2019, "month": "Jun", "day": 16}, True),
        ({"date": "2019-04-15"}, False),
        ({"date": "2019-08-10"}, True),
    ],
)
def test_is_after(thing, expected, now=TEST_DATE):
    assert is_after(thing, now=now) == expected


@pytest.mark.parametrize(
    "thing,expected",
    [
        ({"year": 2019, "month": "Jun", "day": 14}, False),
        ({"year": 2019, "month": "Jan", "day": 15}, True),
        ({"year": 2019, "month": "Jan", "day": 2}, True),
        ({"date": "2019-04-15"}, False),
        ({"date": "2019-02-03"}, True),
    ],
)
def test_is_between(thing, expected, start=TEST_START_DATE, end=TEST_END_DATE):
    assert is_between(thing, start=start, end=end) == expected


def test_date_comparisons_default_to_today(mocker):
    # Exercise the inclusive start and end, and strict point-in-time comparisons.
    clock = mocker.patch("regolith.dates.datetime", wraps=datetime)
    clock.date.today.return_value = TEST_DATE
    period = {"begin_date": TEST_DATE, "end_date": TEST_DATE}
    point = {"date": TEST_DATE}
    assert is_current(period)
    assert has_started(period)
    assert not has_finished(period)
    assert not is_before(point)
    assert not is_after(point)
    assert not is_between(point)


@pytest.mark.parametrize(
    "compare, field",
    [
        # C1: Current status requires a start, expect the missing start
        pytest.param(is_current, "begin_date", id="current"),
        # C2: Start status requires a start, expect the missing start
        pytest.param(has_started, "begin_date", id="started"),
        # C3: A before comparison requires a day, expect the missing date
        pytest.param(is_before, "date", id="before"),
        # C4: An after comparison requires a day, expect the missing date
        pytest.param(is_after, "date", id="after"),
    ],
)
def test_date_comparisons_missing_field(compare, field):
    with pytest.raises(TypeError, match=f"Cannot find {field} .*grant-1"):
        compare({"_id": "grant-1", "end_date": TEST_DATE}, now=TEST_DATE)
