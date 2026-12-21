import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import habanero
import openpyxl
import pytest

from regolith.broker import load_db
from regolith.builders.mealslogbuilder import (
    ROWS_PER_FORM,
    MealsLogBuilder,
    fill_form,
    meals_by_day,
    summarize_meals,
)
from regolith.builders.presentationbuilder import PresentationBuilder, number_affiliations
from regolith.main import main

builder_map = [
    "cv",
    "review-prop",
    "annual-activity",
    "beamplan",
    "current-pending",
    "figure",
    "formalletter",
    #    "html",
    "internalhtml",
    "presentation",
    "preslist",
    "publist",
    "recent-collabs",
    "grant-report",
    "resume",
    "review-man",
    # reading-lists    need tests for this
    "reimb",
    "releaselist",
]
db_srcs = ["mongo", "fs"]

xls_check = ("B17", "B20", "B36")
recent_collabs_xlsx_check = ["A51", "B51", "C51"]


def is_same(text0: str, text1: str, ignored: list):
    """Compare the content of two text.

    If there are different words in text0 and text1 and the word in
    text0 does not contain ignored substring, return False. Else return
    True.
    """

    def should_ignore(word):
        for w in ignored:
            if w in word:
                return True
        return False

    words0, words1 = text0.split(), text1.split()
    if len(words0) != len(words1):
        return False
    for word0, word1 in zip(words0, words1):
        if not should_ignore(word0) and word0 != word1:
            return False
    return True


def prep_figure():
    # Make latex file with some jinja2 in it
    text = r"""
    \include{ {{-get_file_path(db['groups']['ergs'], 'hello')-}}}"""
    with open("figure.tex", "w") as f:
        f.write(text)
    # make file to be loaded
    os.makedirs("fig", exist_ok=True)
    with open("fig/hello.txt", "w") as f:
        f.write("hello world")
    # load the db and register the file
    db = load_db()
    print(db.get_file_path(db["groups"]["ergs"], "hello"))
    if not db.get_file_path(db["groups"]["ergs"], "hello"):
        db.add_file(db["groups"]["ergs"], "hello", "fig/hello.txt")


@pytest.mark.skipif(sys.platform == "win32", reason="does not run on windows")
@pytest.mark.parametrize("bm", builder_map)
@pytest.mark.parametrize("db_src", db_srcs)
def test_builder(bm, db_src, make_db, make_mongodb, monkeypatch):
    # FIXME: Somehow the mongo backend failed to build figure
    # FIXME: now fs is failing to build figure

    # if db_src == "mongo" and bm == "figure":
    if bm == "figure":
        return
    if db_src == "fs":
        repo = make_db
    elif db_src == "mongo":
        if make_mongodb is False:
            pytest.skip("Mongoclient failed to start")
        else:
            repo = make_mongodb
    else:
        raise ValueError("Unknown database source: {}".format(db_src))
    os.chdir(repo)
    if bm == "figure":
        prep_figure()
    if bm == "internalhtml":
        # for some reason the mocking of the crossref call doesn't work when the
        # test is run using subprocess, so skip in this case.
        # the functionality is fully tested in test_builder_python
        pytest.skip("mocking of Crossref not working with subprocess")
    if bm == "html":
        os.makedirs("templates/static", exist_ok=True)
    if bm == "reimb" or bm == "recent-collabs":
        subprocess.run(["regolith", "build", bm, "--no-pdf", "--people", "scopatz"], check=True, cwd=repo)
    elif bm == "annual-activity":
        subprocess.run(
            ["regolith", "build", bm, "--no-pdf", "--people", "sbillinge", "--from", "2017-04-01"],
            check=True,
            cwd=repo,
        )
    elif bm == "grant-report":
        main(["build", bm, "--no-pdf", "--grant", "SymPy-1.1", "--from", "2017-04-01", "--to", "2018-03-31"])
    elif bm == "publist":
        subprocess.run(["regolith", "build", bm, "--no-pdf"], check=True, cwd=repo)
        subprocess.run(
            [
                "regolith",
                "build",
                bm,
                "--no-pdf",
                "--kwargs",
                "facility:nslsii",
                "--from",
                "2016-01-01",
                "--to",
                "2018-12-01",
                "--people",
                "scopatz",
            ],
            check=True,
            cwd=repo,
        )
    else:
        subprocess.run(["regolith", "build", bm, "--no-pdf"], check=True, cwd=repo)
    repo_dir = Path(repo)
    build_dir = repo_dir / "_build" / bm
    os.chdir(build_dir)
    # find all the files in the test outputs
    test_outputs_dir = Path(__file__).parent / "outputs" / bm
    all_test_items = test_outputs_dir.rglob("*")
    test_files = [file for file in all_test_items if file.is_file()]
    # find all the files output by the function
    all_outputs = build_dir.rglob("*")
    output_files = [file for file in all_outputs if file.is_file()]
    output_filenames = [file.name for file in output_files]
    # if there is a test output file that wasn't produced by the code, fail test
    for testfile in test_files:
        if testfile.name not in output_filenames:
            print(
                f"Expected test file {testfile} not generated by the builder." f"Files generated: {output_files}"
            )
            assert False
    # for all other test output 'expected' files check they are the same as the program output
    for file in test_files:
        actual_file = build_dir / file.name
        # if they are tex or html, disregard certain formatting things
        html_tex_bool = False
        if file.name.endswith(".html") or file.name.endswith(".tex"):
            html_tex_bool = True
        if bm == "reimb":
            actual = openpyxl.load_workbook(actual_file)["T&B"]
            actual = [str(actual[b]) for b in xls_check]
        elif bm == "recent-collabs":
            if "nsf" in actual_file.name:
                sheet = "NSF COA Template"
            else:
                sheet = "Collaborators"
            actual = openpyxl.load_workbook(actual_file)[sheet]
            actual = [str(actual[cell]) for cell in recent_collabs_xlsx_check]
        elif html_tex_bool:
            with open(actual_file, "r") as f:
                actual = [line.strip() for line in f]
            actual = [string for string in actual if ".." not in string]
            actual = [string for string in actual if "Temp" not in string]
            actual = [string for string in actual if "/tmp/" not in string]
            actual = [string for string in actual if len(string) != 0]
        else:
            with open(actual_file, "r") as f:
                actual = f.read()
        if bm == "reimb":
            expected = openpyxl.load_workbook(file)["T&B"]
            expected = [str(expected[b]) for b in xls_check]
        elif bm == "recent-collabs":
            if "nsf" in file.name:
                sheet = "NSF COA Template"
            else:
                sheet = "Collaborators"
            expected = openpyxl.load_workbook(file)[sheet]
            expected = [str(expected[cell]) for cell in recent_collabs_xlsx_check]
        elif html_tex_bool:
            with open(file, "r") as f:
                expected = [line.strip() for line in f]
            expected = [string for string in expected if ".." not in string]
            expected = [string for string in expected if "Temp" not in string]
            expected = [string for string in expected if "/tmp/" not in string]
            expected = [string for string in expected if len(string) != 0]
        else:
            with open(file, "r") as f:
                expected = f.read()

        # Skip because of a date time in
        if file != "rss.xml":
            assert expected == actual


@pytest.mark.parametrize("db_src", db_srcs)
@pytest.mark.parametrize("bm", builder_map)
def test_builder_python(bm, db_src, make_db, make_mongodb, monkeypatch):
    # FIXME: Somehow the mongo backend failed to build figure
    # FIXME: now fs is failing to build figure
    # if db_src == "mongo" and bm == "figure":
    if bm == "figure":
        return
    if db_src == "fs":
        repo = make_db
    elif db_src == "mongo":
        if make_mongodb is False:
            pytest.skip("Mongoclient failed to start")
        else:
            repo = make_mongodb
    os.chdir(repo)
    if bm == "figure":
        prep_figure()
    if bm == "internalhtml":

        def mockreturn(*args, **kwargs):
            mock_article = {
                "message": {
                    "author": [{"given": "SJL", "family": "B"}],
                    "short-container-title": ["J Club Paper"],
                    "volume": 10,
                    "title": ["title"],
                    "issued": {"date-parts": [[1971]]},
                }
            }
            return mock_article

        monkeypatch.setattr(habanero.Crossref, "works", mockreturn)
    if bm == "html":
        os.makedirs("templates/static", exist_ok=True)
    if bm == "reimb" or bm == "recent-collabs":
        main(["build", bm, "--no-pdf", "--people", "scopatz"])
    elif bm == "annual-activity":
        main(["build", bm, "--no-pdf", "--people", "sbillinge", "--from", "2017-04-01"])
    elif bm == "grant-report":
        main(["build", bm, "--no-pdf", "--grant", "SymPy-1.1", "--from", "2017-04-01", "--to", "2018-03-31"])
    elif bm == "publist":
        main(["build", bm, "--no-pdf"])
        main(
            [
                "build",
                bm,
                "--no-pdf",
                "--kwargs",
                "facility:nslsii",
                "--from",
                "2016-01-01",
                "--to",
                "2018-12-01",
                "--people",
                "scopatz",
            ]
        )
    else:
        main(["build", bm, "--no-pdf"])
    repo_dir = Path(repo)
    build_dir = repo_dir / "_build" / bm
    os.chdir(build_dir)
    # find all the files in the test outputs
    test_outputs_dir = Path(__file__).parent / "outputs" / bm
    all_test_items = test_outputs_dir.rglob("*")
    test_files = [file for file in all_test_items if file.is_file()]
    # find all the files output by the function
    all_outputs = build_dir.rglob("*")
    output_files = [file for file in all_outputs if file.is_file()]
    output_filenames = [file.name for file in output_files]
    # if there is a test output file that wasn't produced by the code, fail test
    for testfile in test_files:
        if testfile.name not in output_filenames:
            print(
                f"Expected test file {testfile} not generated by the builder." f"Files generated: {output_files}"
            )
            assert False
    # for all other test output 'expected' files check they are the same as the program output
    for file in test_files:
        actual_file = build_dir / file.name
        # if they are tex or html, disregard certain formatting things
        html_tex_bool = False
        if file.name.endswith(".html") or file.name.endswith(".tex"):
            html_tex_bool = True
        if bm == "reimb":
            actual = openpyxl.load_workbook(actual_file)["T&B"]
            actual = [str(actual[b]) for b in xls_check]
        elif bm == "recent-collabs":
            if "nsf" in actual_file.name:
                sheet = "NSF COA Template"
            else:
                sheet = "Collaborators"
            actual = openpyxl.load_workbook(actual_file)[sheet]
            actual = [str(actual[cell]) for cell in recent_collabs_xlsx_check]
        elif html_tex_bool:
            with open(actual_file, "r") as f:
                actual = [line.strip() for line in f]
            actual = [string for string in actual if ".." not in string]
            actual = [string for string in actual if "Temp" not in string]
            actual = [string for string in actual if "/tmp/" not in string]
            actual = [string for string in actual if len(string) != 0]
        else:
            with open(actual_file, "r") as f:
                actual = f.read()

        if bm == "reimb":
            expected = openpyxl.load_workbook(file)["T&B"]
            expected = [str(expected[b]) for b in xls_check]
        elif bm == "recent-collabs":
            if "nsf" in file.name:
                sheet = "NSF COA Template"
            else:
                sheet = "Collaborators"
            expected = openpyxl.load_workbook(file)[sheet]
            expected = [str(expected[cell]) for cell in recent_collabs_xlsx_check]
        elif html_tex_bool:
            with open(file, "r") as f:
                expected = [line.strip() for line in f]
            expected = [string for string in expected if ".." not in string]
            expected = [string for string in expected if "Temp" not in string]
            expected = [string for string in expected if "/tmp/" not in string]
            expected = [string for string in expected if len(string) != 0]
        else:
            with open(file, "r") as f:
                expected = f.read()

        # Skip because of a date time in
        if file != "rss.xml":
            assert expected == actual


@pytest.mark.parametrize(
    "entries, presenter_name, expected_authors, expected_affiliations",
    [
        (
            # C1: Authors at three different places, expect them numbered in the order they
            # first appear
            [
                {"name": "A. One", "affiliation": "Department of Physics, Columbia University"},
                {"name": "B. Two", "affiliation": "The University of South Carolina"},
                {"name": "C. Three", "affiliation": "Department of Chemistry, Sample University"},
            ],
            "B. Two",
            [
                {"name": "A. One", "number": 1, "is_presenter": False},
                {"name": "B. Two", "number": 2, "is_presenter": True},
                {"name": "C. Three", "number": 3, "is_presenter": False},
            ],
            [
                "Department of Physics, Columbia University",
                "The University of South Carolina",
                "Department of Chemistry, Sample University",
            ],
        ),
        (
            # C2: Two authors in the same department of the same institution, expect them to
            # share a number and that affiliation to be listed once
            [
                {"name": "A. One", "affiliation": "APAM, Columbia University"},
                {"name": "B. Two", "affiliation": "APAM, Columbia University"},
                {"name": "C. Three", "affiliation": "The University of South Carolina"},
            ],
            "",
            [
                {"name": "A. One", "number": 1, "is_presenter": False},
                {"name": "B. Two", "number": 1, "is_presenter": False},
                {"name": "C. Three", "number": 2, "is_presenter": False},
            ],
            ["APAM, Columbia University", "The University of South Carolina"],
        ),
        (
            # C3: Two authors in different departments of one institution, expect distinct
            # numbers because the affiliations do not read the same
            [
                {"name": "A. One", "affiliation": "APAM, Columbia University"},
                {"name": "B. Two", "affiliation": "Department of Physics, Columbia University"},
            ],
            "A. One",
            [
                {"name": "A. One", "number": 1, "is_presenter": True},
                {"name": "B. Two", "number": 2, "is_presenter": False},
            ],
            ["APAM, Columbia University", "Department of Physics, Columbia University"],
        ),
        (
            # C4: Every author at one place, expect no numbering since there is nothing to
            # tell apart
            [
                {"name": "A. One", "affiliation": "APAM, Columbia University"},
                {"name": "B. Two", "affiliation": "APAM, Columbia University"},
            ],
            "B. Two",
            [
                {"name": "A. One", "number": None, "is_presenter": False},
                {"name": "B. Two", "number": None, "is_presenter": True},
            ],
            ["APAM, Columbia University"],
        ),
        (
            # C5: An author whose affiliation could not be found, expect them to carry no
            # number while the others keep theirs
            [
                {"name": "A. One", "affiliation": "APAM, Columbia University"},
                {"name": "B. Two", "affiliation": ""},
                {"name": "C. Three", "affiliation": "The University of South Carolina"},
            ],
            "",
            [
                {"name": "A. One", "number": 1, "is_presenter": False},
                {"name": "B. Two", "number": None, "is_presenter": False},
                {"name": "C. Three", "number": 2, "is_presenter": False},
            ],
            ["APAM, Columbia University", "The University of South Carolina"],
        ),
        (
            # C6: No authors at all, expect nothing to number
            [],
            "A. One",
            [],
            [],
        ),
    ],
)
def test_number_affiliations(entries, presenter_name, expected_authors, expected_affiliations):
    # Test that authors keep their order and that a shared affiliation is listed once
    actual_authors, actual_affiliations = number_affiliations(entries, presenter_name)
    assert actual_authors == expected_authors
    assert actual_affiliations == expected_affiliations


class FakeRc:
    """Stand in for the run control, holding only the kwargs of a
    run."""

    def __init__(self, kwargs=None):
        self.kwargs = kwargs


PRESENTATIONS = [
    {"_id": "18sb_nslsii", "talk_id": "30-graphite-rock"},
    {"_id": "18sb_kentstate", "talk_id": "30-graphite-rock"},
    {"_id": "19sb_apsmarch", "talk_id": "45-nanostructure"},
]


@pytest.mark.parametrize(
    "kwargs, expected_ids",
    [
        # Test that the kwargs of a run pick out the presentations to build
        # C1: No kwargs, expect every presentation
        (None, ["18sb_nslsii", "18sb_kentstate", "19sb_apsmarch"]),
        # C2: One presentation named, expect only that one
        (["presentation:18sb_nslsii"], ["18sb_nslsii"]),
        # C3: A talk named, expect every presentation of it, since a talk may be given more
        # than once
        (["talk:30-graphite-rock"], ["18sb_nslsii", "18sb_kentstate"]),
        # C4: A talk given once, expect the single presentation of it
        (["talk:45-nanostructure"], ["19sb_apsmarch"]),
    ],
)
def test_presentation_builder_selected(kwargs, expected_ids):
    builder = PresentationBuilder.__new__(PresentationBuilder)
    builder.rc = FakeRc(kwargs)
    actual = builder._selected(PRESENTATIONS)
    assert [presentation["_id"] for presentation in actual] == expected_ids


@pytest.mark.parametrize(
    "kwargs, expected_error",
    [
        # Test that a filter naming nothing buildable says so rather than building nothing
        # C1: An unknown key, expect the keys that are accepted to be named
        (["facility:nslsii"], "'facility' is not something the presentation builder can be filtered on"),
        # C2: A presentation id that does not exist, expect it named
        (["presentation:nosuch"], "the presentation 'nosuch' was not found"),
        # C3: A talk id that no presentation names, expect it named
        (["talk:nosuch"], "a presentation of the talk 'nosuch' was not found"),
    ],
)
def test_presentation_builder_selected_raises(kwargs, expected_error):
    builder = PresentationBuilder.__new__(PresentationBuilder)
    builder.rc = FakeRc(kwargs)
    with pytest.raises(ValueError) as excinfo:
        builder._selected(PRESENTATIONS)
    assert expected_error in str(excinfo.value)


MEALS_LOG_TEMPLATE = Path(__file__).parent.parent / "src" / "regolith" / "templates" / "ucsb-meals-log.pdf"


def _meal(date, purpose, amount):
    return {"date": date, "purpose": purpose, "unsegregated_expense": amount}


@pytest.mark.parametrize(
    "itemized, expected_rows",
    [
        # Test that the meals of an expense are collected into one row per day
        # C1: A day with all four meals, expect them on one row keyed by meal
        (
            [
                _meal(dt.date(2020, 6, 20), "breakfast", 15.0),
                _meal(dt.date(2020, 6, 20), "lunch", 22.0),
                _meal(dt.date(2020, 6, 20), "dinner", 55.0),
                _meal(dt.date(2020, 6, 20), "incidentals", 10.0),
            ],
            [(dt.date(2020, 6, 20), {"breakfast": 15.0, "lunch": 22.0, "dinner": 55.0, "incidentals": 10.0})],
        ),
        # C2: A day whose dinner was deleted because it was hosted, expect the day to
        # keep its other meals rather than being dropped
        (
            [
                _meal(dt.date(2020, 6, 20), "breakfast", 15.0),
                _meal(dt.date(2020, 6, 20), "lunch", 22.0),
            ],
            [(dt.date(2020, 6, 20), {"breakfast": 15.0, "lunch": 22.0})],
        ),
        # C3: Days given out of order alongside the other travel legs, expect only the
        # meals, ordered by date
        (
            [
                _meal(dt.date(2020, 6, 21), "breakfast", 16.0),
                {"date": dt.date(2020, 6, 20), "purpose": "flights", "unsegregated_expense": 400.0},
                _meal(dt.date(2020, 6, 20), "breakfast", 15.0),
            ],
            [
                (dt.date(2020, 6, 20), {"breakfast": 15.0}),
                (dt.date(2020, 6, 21), {"breakfast": 16.0}),
            ],
        ),
        # C4: An expense with no meals left on it at all, expect no rows
        ([{"date": dt.date(2020, 6, 20), "purpose": "hotel", "unsegregated_expense": 300.0}], []),
    ],
)
def test_meals_by_day(itemized, expected_rows):
    assert meals_by_day({"_id": "trip", "itemized_expenses": itemized}) == expected_rows


def test_fill_form_writes_the_amounts_into_the_named_fields(tmp_path):
    # Test that a filled form carries the amounts, totals each day, leaves a deleted
    # meal blank, and can still be filled in by hand afterwards
    from pypdf import PdfReader

    rows = [
        (dt.date(2020, 6, 20), {"breakfast": 15.84, "lunch": 17.82, "dinner": 50.05, "incidentals": 8.89}),
        (dt.date(2020, 6, 21), {"breakfast": 16.42, "lunch": 23.55, "incidentals": 9.10}),
    ]
    filename = tmp_path / "trip.pdf"
    fill_form(str(MEALS_LOG_TEMPLATE), rows, str(filename))
    fields = PdfReader(str(filename)).get_fields()
    assert fields["DateRow1"].get("/V") == "06/20/2020"
    assert fields["BreakfastRow1"].get("/V") == "15.84"
    assert fields["Daily TotalRow1"].get("/V") == "92.60"
    # the dinner that was deleted from the expense stays blank on the form
    assert fields["DinnerRow2"].get("/V") is None
    assert fields["Daily TotalRow2"].get("/V") == "49.07"
    # a day the trip did not reach is left alone
    assert fields["DateRow3"].get("/V") is None


def test_fill_form_keeps_the_form_fillable(tmp_path):
    # Test that the output is still the university's form, so the parts regolith does
    # not know about can be completed by hand
    from pypdf import PdfReader

    filename = tmp_path / "trip.pdf"
    fill_form(str(MEALS_LOG_TEMPLATE), [(dt.date(2020, 6, 20), {"lunch": 22.0})], str(filename))
    reader = PdfReader(str(filename))
    assert len(reader.get_fields()) == ROWS_PER_FORM * 6
    assert len(reader.pages) == 1
    # without this some viewers show the values we wrote as blank
    assert reader.trailer["/Root"]["/AcroForm"]["/NeedAppearances"]


@pytest.mark.parametrize(
    "rows, expected_summary",
    [
        # Test that a log is summed up as its last day and the total over all its days
        pytest.param(  # C1: Several days with several meals each, expect the latest date and the sum of every meal
            [
                (dt.date(2020, 6, 20), {"breakfast": 15.84, "lunch": 17.82, "dinner": 50.05, "incidentals": 8.89}),
                (dt.date(2020, 6, 21), {"breakfast": 16.42, "lunch": 23.55, "incidentals": 9.10}),
            ],
            (dt.date(2020, 6, 21), 141.67),
            id="several-days",
        ),
        pytest.param(  # C2: A log that runs over a month end, expect the date in the later month
            [
                (dt.date(2020, 6, 30), {"dinner": 55.0}),
                (dt.date(2020, 7, 1), {"breakfast": 15.0}),
            ],
            (dt.date(2020, 7, 1), 70.0),
            id="over-a-month-end",
        ),
        pytest.param(  # C3: A single day with a single meal, expect that day and that amount
            [(dt.date(2020, 6, 20), {"lunch": 22.0})],
            (dt.date(2020, 6, 20), 22.0),
            id="single-meal",
        ),
        pytest.param(  # C4: Amounts whose floating point sum is not a whole cent, expect it rounded to the cent
            [(dt.date(2020, 6, 20), {"breakfast": 0.1, "lunch": 0.2})],
            (dt.date(2020, 6, 20), 0.3),
            id="rounded-to-the-cent",
        ),
    ],
)
def test_summarize_meals(rows, expected_summary):
    assert summarize_meals(rows) == expected_summary


def test_meals_log_builder_prints_the_last_date_and_total(tmp_path, capsys):
    # Test that a build reports, once per expense, the last date and the total
    # requested over every copy of the form, since the expense report asks for both
    first_day = dt.date(2020, 6, 1)
    days = ROWS_PER_FORM + 1
    expense = {
        "_id": "2006sb_paris",
        "payee": "sbillinge",
        "status": "unsubmitted",
        "itemized_expenses": [_meal(first_day + dt.timedelta(days=day), "lunch", 10.25) for day in range(days)],
    }
    builder = MealsLogBuilder.__new__(MealsLogBuilder)
    builder.rc = FakeRc(["_id:2006sb_paris"])
    builder.gtx = {"expenses": [expense], "people": []}
    builder.bldir = str(tmp_path)
    builder.template = str(MEALS_LOG_TEMPLATE)
    builder.pdf_form()
    printed_lines = capsys.readouterr().out.splitlines()
    assert (tmp_path / "2006sb_paris_2.pdf").exists()
    assert printed_lines[-1] == "2006sb_paris: last entry 06/20/2020, total requested 205.00"
    assert len([line for line in printed_lines if "last entry" in line]) == 1


MEALS_EXPENSES = [
    {"_id": "2006as_timbuktoo", "payee": "ashaaban", "status": "unsubmitted"},
    {"_id": "2006sb_paris", "payee": "sbillinge", "status": "unsubmitted"},
    {"_id": "1906sb_oldtrip", "payee": "sbillinge", "status": "submitted"},
]


@pytest.mark.parametrize(
    "kwargs, expected_ids",
    [
        # Test that a run builds what it asks for, and otherwise what is still to submit
        # C1: No kwargs, expect only the expenses that have not been submitted, since a
        # submitted one had its log filed with it already
        (None, ["2006as_timbuktoo", "2006sb_paris"]),
        # C2: An expense named by its id, expect only that one
        (["_id:2006sb_paris"], ["2006sb_paris"]),
        # C3: A submitted expense named by its id, expect it built anyway, since naming
        # it outright says it is wanted
        (["_id:1906sb_oldtrip"], ["1906sb_oldtrip"]),
    ],
)
def test_meals_log_builder_selected(kwargs, expected_ids):
    builder = MealsLogBuilder.__new__(MealsLogBuilder)
    builder.rc = FakeRc(kwargs)
    assert [expense["_id"] for expense in builder._selected(MEALS_EXPENSES)] == expected_ids


@pytest.mark.parametrize(
    "kwargs, expected_error",
    [
        # Test that a filter naming nothing buildable says so rather than building nothing
        # C1: An unknown key, expect the key that is accepted to be named
        (["expense:2006sb_paris"], "'expense' is not something the meals log builder can be filtered on"),
        # C2: An expense id that does not exist, expect it named
        (["_id:nosuch"], "the expense 'nosuch' was not found"),
    ],
)
def test_meals_log_builder_selected_raises(kwargs, expected_error):
    builder = MealsLogBuilder.__new__(MealsLogBuilder)
    builder.rc = FakeRc(kwargs)
    with pytest.raises(ValueError) as excinfo:
        builder._selected(MEALS_EXPENSES)
    assert expected_error in str(excinfo.value)


class FakePeopleRc:
    """Stand in for the run control, holding the people of a run and the
    default user."""

    def __init__(self, people=None, default_user_id=None):
        self.people = people
        if default_user_id is not None:
            self.default_user_id = default_user_id


@pytest.mark.parametrize(
    "rc, expected_people",
    [
        # Test that a run that names nobody falls back on the user of the run control
        # C1: A person named on the command line, expect that person
        (FakePeopleRc(people=["nasker"], default_user_id="sbillinge"), ["nasker"]),
        # C2: Nobody named, expect the default user
        (FakePeopleRc(people=None, default_user_id="sbillinge"), ["sbillinge"]),
        # C3: One person named as a bare string rather than a list, expect it wrapped
        (FakePeopleRc(people="nasker", default_user_id="sbillinge"), ["nasker"]),
    ],
)
def test_meals_log_builder_people(rc, expected_people):
    builder = MealsLogBuilder.__new__(MealsLogBuilder)
    builder.rc = rc
    assert builder._people() == expected_people


def test_meals_log_builder_people_raises_without_a_default():
    # Test that a run naming nobody, with no default user to fall back on, says how to
    # fix it rather than building nothing
    builder = MealsLogBuilder.__new__(MealsLogBuilder)
    builder.rc = FakePeopleRc(people=None)
    with pytest.raises(ValueError) as excinfo:
        builder._people()
    assert "set default_user_id" in str(excinfo.value)
