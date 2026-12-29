"""Date based tools."""

import calendar
import datetime

from dateutil import parser as date_parser

MONTHS = {
    "jan": 1,
    "jan.": 1,
    "january": 1,
    "feb": 2,
    "feb.": 2,
    "february": 2,
    "mar": 3,
    "mar.": 3,
    "march": 3,
    "apr": 4,
    "apr.": 4,
    "april": 4,
    "may": 5,
    "may.": 5,
    "jun": 6,
    "jun.": 6,
    "june": 6,
    "jul": 7,
    "jul.": 7,
    "july": 7,
    "aug": 8,
    "aug.": 8,
    "august": 8,
    "sep": 9,
    "sep.": 9,
    "sept": 9,
    "sept.": 9,
    "september": 9,
    "oct": 10,
    "oct.": 10,
    "october": 10,
    "nov": 11,
    "nov.": 11,
    "november": 11,
    "dec": 12,
    "dec.": 12,
    "december": 12,
    "": 1,
    "tbd": 12,
}


def month_to_int(m):
    """Converts a month to an integer."""
    try:
        m = int(m)
    except ValueError:
        m = MONTHS[m.lower()]
    return m


def month_to_str_int(m):
    """Converts a month to an int form, str type, with a leading
    zero."""
    mi = month_to_int(m)
    if mi < 10:
        ms = "0{}".format(mi)
    else:
        ms = str(mi)
    return ms


def day_to_str_int(d):
    """Converts a day to an int form, str type, with a leading zero."""
    if d < 10:
        ds = "0{}".format(d)
    else:
        ds = str(d)
    return ds


def date_to_float(y, m, d=0):
    """Converts years / months / days to a float, eg 2015.0818 is August
    18th 2015."""
    y = int(y)
    m = month_to_int(m)
    d = int(d)
    return y + (m / 100.0) + (d / 10000.0)


def find_gaps_overlaps(dateslist, overlaps_ok=False):
    """Check whether inclusive date ranges cover every day without a gap.

    Parameters
    ----------
    dateslist : list
        The inclusive ranges as pairs of ``datetime.date`` objects.
        The list is sorted in place by start date.
    overlaps_ok : bool
        The flag that permits a day to appear in more than one range.
        By default, a shared day counts as an overlap and fails the check.

    Returns
    -------
    bool
        The result is True for uninterrupted coverage. By default,
        each day must be covered exactly once. An empty list or a
        single range passes the check.

    Examples
    --------
    When overlaps are allowed, a range within January leaves the
    whole month covered. A range starting on February 1 continues
    that coverage. Starting on February 2 leaves one day uncovered.

    >>> from datetime import date
    >>> january = (date(2020, 1, 1), date(2020, 1, 31))
    >>> nested = (date(2020, 1, 5), date(2020, 1, 7))
    >>> february = (date(2020, 2, 1), date(2020, 2, 5))
    >>> find_gaps_overlaps([january, nested, february], overlaps_ok=True)
    True
    >>> later = (date(2020, 2, 2), date(2020, 2, 5))
    >>> find_gaps_overlaps([january, nested, later], overlaps_ok=True)
    False
    """
    dateslist.sort(key=lambda x: x[0])
    covered_until = None
    for start, end in dateslist:
        if covered_until is not None:
            if not overlaps_ok and start <= covered_until:
                return False
            if (start - covered_until).days > 1:
                return False
        # A nested interval cannot shorten the span already covered.
        if covered_until is None or end > covered_until:
            covered_until = end
    return True


def last_day(year, month):
    """Returns the last day of the month for the month given.

    Parameters
    ----------
    year: integer
      the year that the month is in
    month: integer or string
      the month.  if a string should be resolvable using regolith month_to_int

    Returns
    -------
    The last day of that month
    """
    return calendar.monthrange(year, month_to_int(month))[1]


def convert_doc_iso_to_date(doc):
    def convert_date(obj):
        """Recursively goes through the dictionary obj and converts date
        from iso to datetime.date."""
        if isinstance(obj, str):
            try:
                date = datetime.datetime.strptime(obj, "%Y-%m-%d").date()
            except ValueError:
                return obj
            else:
                return date
        if isinstance(obj, (int, float)):
            return obj
        if isinstance(obj, dict):
            new = obj.__class__()
            for k, v in obj.items():
                new[k] = convert_date(v)
        elif isinstance(obj, (list, set, tuple)):
            new = obj.__class__(convert_date(v) for v in obj)
        else:
            return obj
        return new

    return convert_date(doc)


def get_dates(thing, date_field_prefix=None):
    """Given a dict like thing, return the date items.

    Parameters
    ----------
    thing: dict
      the dict that contains the dates
    date_field_prefix : str
      The optional prefix for date fields. With ``"submission"``, the
      function looks for ``submission_day``, ``submission_year`` and
      the other submission fields. The default is no prefix.

    Returns
    -------
       dict containing datetime.date objects for valid begin_date end_date and date, and
       prefix_date if a prefix string was passed.  Missing and empty dates and
       date items that contain the string 'tbd' are not returned.  If no valid
       date items are found, an empty dict is returned

    Description
    -----------
    If "begin_date", "end_date" or "date" values are found, if these are are in
    an ISO format string they will be converted to datetime.date objects and
    returned in the dictionary under keys of the same name.  A specified date
    will override any date built from year/month/day data.

    If they are not found the function will look for begin_year, end_year and
    year.

    If "year", "month" and "day" are found the function will return these in the
    "date" field and begin_date and end_date will match the "date" field. If only
    a "year" is found, then the date attribute will be none but the begin and end
    dates will be the first and last day of that respective year.

    If year is found but no month or day are found the function will return
    begin_date and end_date with the beginning and the end of the given year/month.
    The returned date will be None.

    If end_year is found, the end month and end day are missing they are set to
    12 and 31, respectively

    If begin_year is found, the begin month and begin day are missing they are set to
    1 and 1, respectively

    If a date field prefix is passed in this function will search for prefix_year as
    well as prefix_month, prefix_day, and prefix_date. For example, if the prefix string
    passed in is "submitted" then this function will look for submitted_date instead of
    just date.

    Examples
    --------
    With a submission prefix, a complete day supplies both date
    fields and both endpoints.

    >>> record = {"submission_day": 10, "submission_year": 2020,
    ...           "submission_month": "Feb"}
    >>> dates = get_dates(record, "submission")
    >>> sorted(dates)
    ['begin_date', 'date', 'end_date', 'submission_date']
    >>> dates["submission_date"]
    datetime.date(2020, 2, 10)
    >>> all(day == dates["submission_date"] for day in dates.values())
    True

    An end month without a day defaults to its last day, including
    February 29 in a leap year.

    >>> period = get_dates({"begin_year": 2019, "end_year": 2020,
    ...                     "end_month": "Feb"})
    >>> period["begin_date"], period["end_date"]
    (datetime.date(2019, 1, 1), datetime.date(2020, 2, 29))
    """
    datenames = ["day", "month", "year", "date"]
    if date_field_prefix:
        datenames = [f"{date_field_prefix}_{datename}" for datename in datenames]

    minimal_set = ["end_year", "begin_year", "year", "begin_date", "end_date", "date"]
    minimal_things = (
        list(set([thing.get(i) for i in datenames]))
        if date_field_prefix
        else list(set([thing.get(i) for i in minimal_set]))
    )
    if len(minimal_things) == 1 and not minimal_things[0]:
        print(f"WARNING: cannot find any dates in {thing.get('_id', '(no id)')}")
        dates = {}
        return dates
    for key, value in thing.items():
        if key in minimal_set or key in ["month", "day", "begin_day", "begin_month"]:
            if isinstance(value, str):
                if value.strip().lower() == "tbd":
                    thing[key] = None
                else:
                    try:
                        thing[key] = int(value)
                    except ValueError:
                        pass
    if thing.get("end_year") and not thing.get("begin_year"):
        print(f"WARNING: end_year specified without begin_year {thing.get('_id', '(no id)')}")
    begin_date, end_date, date = None, None, None
    if thing.get("begin_year"):
        if not thing.get("begin_month"):
            thing["begin_month"] = 1
        if not thing.get("begin_day"):
            thing["begin_day"] = 1
        begin_date = datetime.date(thing["begin_year"], month_to_int(thing["begin_month"]), thing["begin_day"])
    if thing.get("end_year"):
        if not thing.get("end_month"):
            thing["end_month"] = 12
        if not thing.get("end_day"):
            thing["end_day"] = last_day(thing["end_year"], thing["end_month"])
        end_date = datetime.date(thing["end_year"], month_to_int(thing["end_month"]), thing["end_day"])
    if thing.get(datenames[2]):  # prefix_year
        if not thing.get(datenames[1]):  # prefix_month
            if thing.get("begin_year"):
                print(
                    f"WARNING: both year and begin_year specified in {thing.get('_id', '(no id)')}. "
                    "Year info will be used"
                )
            begin_date = datetime.date(thing[datenames[2]], 1, 1)
            end_date = datetime.date(thing[datenames[2]], 12, 31)
        elif not thing.get(datenames[0]):  # prfix_day
            if thing.get("begin_year"):
                print(
                    f"WARNING: both year and begin_year specified in {thing.get('_id', '(no id)')}. "
                    "Year info will be used"
                )
            begin_date = datetime.date(thing[datenames[2]], month_to_int(thing[datenames[1]]), 1)
            end_date = datetime.date(
                thing[datenames[2]],
                month_to_int(thing[datenames[1]]),
                last_day(thing[datenames[2]], thing[datenames[1]]),
            )
        else:
            date = datetime.date(thing[datenames[2]], month_to_int(thing[datenames[1]]), int(thing[datenames[0]]))
            begin_date = datetime.date(
                int(thing[datenames[2]]), month_to_int(thing[datenames[1]]), int(thing[datenames[0]])
            )
            end_date = datetime.date(
                int(thing[datenames[2]]), month_to_int(thing[datenames[1]]), int(thing[datenames[0]])
            )
    if thing.get("begin_date"):
        if isinstance(thing.get("begin_date"), str):
            begin_date = date_parser.parse(thing.get("begin_date")).date()
        else:
            begin_date = thing.get("begin_date")
    if thing.get("end_date"):
        if isinstance(thing.get("end_date"), str):
            end_date = date_parser.parse(thing.get("end_date")).date()
        else:
            end_date = thing.get("end_date")
    if thing.get(datenames[3]):
        if isinstance(thing.get(datenames[3]), str):
            date = date_parser.parse(thing.get(datenames[3])).date()
        else:
            date = thing.get(datenames[3])

    if date_field_prefix:
        dates = {"begin_date": begin_date, "end_date": end_date, datenames[3]: date, "date": date}
    else:
        dates = {"begin_date": begin_date, "end_date": end_date, "date": date}
    dates_no_nones = {k: v for k, v in dates.items() if v is not None}
    return dates_no_nones


DATE_FIELDS = ("date", "year", "begin_date", "begin_year", "end_date", "end_year")


def has_dates(thing):
    """Return True when a dict-like thing carries any date information.

    Dates may be given as ISO ``begin_date``/``end_date``/``date`` values
    or in the legacy ``begin_year``/``end_year``/``year`` style.

    Parameters
    ----------
    thing : dict
        The document to inspect.

    Returns
    -------
    bool
        The answer to whether any date field holds a value.
    """
    return any(thing.get(field) for field in DATE_FIELDS)


def get_due_date(thing):
    """

    Parameters
    ----------
    thing: dict
      gets the field named 'due_date' from doc and ensurese it is a
      datetime.date object

    Returns
    -------
    The due date as a datetime.date object

    """
    due_date = thing.get("due_date")
    if isinstance(due_date, str):
        due_date = date_parser.parse(due_date).date()
    elif isinstance(due_date, datetime.date):
        pass
    else:
        raise RuntimeError("due date not a known type")
    return due_date


def _require_date(thing, dates, field):
    if field not in dates:
        document = thing.get("_id", "(no id)")
        message = f"Cannot find {field} in document {document}."
        raise TypeError(f"{message} Please provide {field} or its year, month and day.")
    value = dates[field]
    return value


def is_current(thing, now=None):
    """Check whether a period includes the reference day.

    Parameters
    ----------
    thing : dict
        The document with a start date and an optional end date.
        See ``get_dates`` for the supported date fields.
    now : ``datetime.date``
        The reference day. The default is today.

    Returns
    -------
    bool
        The result is True from the start date through the end date,
        including both days. The default end date is ``5000-12-31``.

    Raises
    ------
    TypeError
        If the start date is missing. The message names ``begin_date``
        and includes the document's ``_id`` when available.
    """
    if now is None:
        now = datetime.date.today()
    dates = get_dates(thing)
    begin_date = _require_date(thing, dates, "begin_date")
    end_date = dates.get("end_date") or datetime.date(5000, 12, 31)
    current = begin_date <= now <= end_date
    return current


def has_started(thing, now=None):
    """Check whether a period has begun by the reference day.

    Parameters
    ----------
    thing : dict
        The document with a start date in a form accepted by ``get_dates``.
    now : ``datetime.date``
        The reference day. The default is today.

    Returns
    -------
    bool
        The result is True on or after the start date.

    Raises
    ------
    TypeError
        If the start date is missing. The message names ``begin_date``
        and includes the document's ``_id`` when available.
    """
    if not now:
        now = datetime.date.today()
    dates = get_dates(thing)
    started = _require_date(thing, dates, "begin_date") <= now
    return started


def has_finished(thing, now=None):
    """Given a thing with dates, returns true if the thing has finished.

    Parameters
    ----------
    thing: dict
      the thing that we want to know whether or not it has finished
    now: datetime.date object
      a date for now.  If it is None it uses the current date.  Default is None

    Returns
    -------
    True if the thing has finished and false otherwise
    """
    if not now:
        now = datetime.date.today()
    dates = get_dates(thing)
    finished = False
    if not dates.get("end_date"):
        dates["end_date"] = datetime.date(5000, 12, 31)
    if dates.get("end_date") < now:
        finished = True
    return finished


def is_before(thing, now=None):
    """Check whether an event falls before the reference day.

    Parameters
    ----------
    thing : dict
        The document with an event date specified by ``date`` or by
        ``year``, ``month`` and ``day`` together.
    now : ``datetime.date``
        The reference day. The default is today.

    Returns
    -------
    bool
        The result is True only if the event falls strictly earlier
        than the reference day.

    Raises
    ------
    TypeError
        If the event day is missing. The message names ``date`` and
        includes the document's ``_id`` when available.
    """
    if not now:
        now = datetime.date.today()
    dates = get_dates(thing)
    before = _require_date(thing, dates, "date") < now
    return before


def is_after(thing, now=None):
    """Check whether an event falls after the reference day.

    Parameters
    ----------
    thing : dict
        The document with an event date specified by ``date`` or by
        ``year``, ``month`` and ``day`` together.
    now : ``datetime.date``
        The reference day. The default is today.

    Returns
    -------
    bool
        The result is True only if the event falls strictly later
        than the reference day.

    Raises
    ------
    TypeError
        If the event day is missing. The message names ``date`` and
        includes the document's ``_id`` when available.
    """
    if not now:
        now = datetime.date.today()
    dates = get_dates(thing)
    after = now < _require_date(thing, dates, "date")
    return after


def is_between(thing, start=None, end=None):
    """Given a thing with a date, returns true if the thing is between
    the start and end date.

    Parameters
    ----------
    thing: dict
      the thing that we want to know whether or not is after a date
    start: datetime.date object
      a date for the start.  If it is None it uses the current date.  Default is None
    end: datetime.date object
      a date for the end.  If it is None it uses the current date.  Default is None

    Returns
    -------
    True if the thing is between the start and end
    """
    if not start:
        start = datetime.date.today()
    if not end:
        end = datetime.date.today()
    between = False
    if is_after(thing, start) and is_before(thing, end):
        between = True
    return between
