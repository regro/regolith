"""Tests for rendering the mission control documents."""

import datetime as dt
from types import SimpleNamespace

import pytest

from regolith.builders.missioncontrolbuilder import (
    MissionControlBuilder,
    ids_in_document,
    in_document_order,
    keys_in_document,
    mark_read,
    number_key,
)
from regolith.mc import WIDTH, as_a_date, by_heading, meeting_day, parse_document, target_date

PROJECTS = [
    {
        "_id": "p-pdf",
        "name": "Nanoparticle structure from the PDF",
        "project_deliverable": "Submit the paper",
        "collaborators": ["ascopatz", "afriend"],
        "lead": "pliu",
        "status": "active",
    },
    {"_id": "p-orphan", "name": "GPU solver", "status": "proposed"},
]

GOALS = [
    {
        "_id": "g-converge",
        "project": "p-pdf",
        "period": "2026Q3",
        "first_period": "2026Q2",
        "text": "Get the fits converging",
        "status": "active",
    },
    {
        "_id": "g-methods",
        "project": "p-pdf",
        "period": "2026Q3",
        "first_period": "2026Q3",
        "text": "Draft the methods section",
        "status": "active",
    },
    {
        "_id": "g-gpu",
        "project": "p-pdf",
        "period": "2026Q3",
        "first_period": "2026Q3",
        "text": "Port the solver to GPU",
        "status": "wishlist",
    },
    {
        "_id": "g-tutorial",
        "project": "p-pdf",
        "period": "2026Q3",
        "first_period": "2026Q3",
        "text": "A tutorial notebook",
        "status": "wishlist",
    },
    {
        "_id": "g-repro",
        "project": "p-pdf",
        "period": "2026Q2",
        "first_period": "2026Q2",
        "text": "Reproduce the 2019 result",
        "status": "finished",
        "end_date": "2026-06-30",
    },
]

TASKS = [
    {
        "_id": "t-bg",
        "goal": "g-converge",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-04",
        "text": "Re-run the fits",
        "status": "active",
    },
    {
        "_id": "t-plot",
        "goal": "g-converge",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-11",
        "text": "Send the convergence plot",
        "status": "finished",
    },
    {
        "_id": "t-outline",
        "goal": "g-methods",
        "due_date": "2026-09-04",
        "first_due_date": "2026-09-04",
        "text": "Outline the methods section",
        "status": "finished",
    },
]


@pytest.fixture
def documents():
    """Return the rendered documents, keyed by the person they are
    for."""
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS}
    return {person: "\n".join(lines) for person, lines in builder.documents().items()}


@pytest.mark.parametrize(
    "today, day, expected_target",
    [
        # Test the date a task given out today is due by.  It is the first
        # meeting day at least a week away, so nothing is due in two days
        # C1: a group that meets on Wednesday,
        # 1. given out on the Wednesday of a meeting, expect the next one
        pytest.param(dt.date(2026, 12, 2), "wednesday", dt.date(2026, 12, 9), id="at-the-meeting"),
        # 2. given out on the Monday before a meeting, expect the one after it
        pytest.param(dt.date(2026, 11, 30), "wednesday", dt.date(2026, 12, 9), id="monday-before"),
        # 3. given out on the Tuesday before a meeting, expect the one after it
        pytest.param(dt.date(2026, 12, 1), "wednesday", dt.date(2026, 12, 9), id="tuesday-before"),
        # 4. given out the Thursday after a meeting, expect the one after next
        pytest.param(dt.date(2026, 12, 3), "wednesday", dt.date(2026, 12, 16), id="thursday-after"),
        # C2: a group that has not said, expect a Monday at least a week away
        pytest.param(dt.date(2026, 12, 2), None, dt.date(2026, 12, 14), id="default-monday"),
        # C3: the day written with a capital, as somebody types it, expect it read
        pytest.param(dt.date(2026, 12, 2), "Wednesday", dt.date(2026, 12, 9), id="capitalized-day"),
    ],
)
def test_target_date_is_a_meeting_at_least_a_week_away(today, day, expected_target):
    assert target_date(today, day) == expected_target


def test_a_meeting_day_that_is_not_a_day_is_refused():
    # Test a meeting day that is mistyped in regolithrc.json.  Expect an
    # error saying which setting to fix, rather than targets set anywhere
    with pytest.raises(ValueError, match="mission_control_meeting_day"):
        target_date(dt.date(2026, 10, 21), "weds-ish")


@pytest.mark.parametrize(
    "settings, expected_day",
    [
        # Test which runcontrol setting names the day a group meets
        # C1: the meeting day set, expect it
        pytest.param({"mission_control_meeting_day": "wednesday"}, "wednesday", id="meeting-day"),
        # C2: only the old week start set, expect it still read
        pytest.param({"mission_control_week_start": "thursday"}, "thursday", id="old-week-start"),
        # C3: both set, expect the meeting day
        pytest.param(
            {"mission_control_meeting_day": "wednesday", "mission_control_week_start": "thursday"},
            "wednesday",
            id="both-set",
        ),
        # C4: neither set, expect None, which is the default
        pytest.param({}, None, id="neither-set"),
    ],
)
def test_meeting_day_is_read_from_the_runcontrol(settings, expected_day):
    assert meeting_day(SimpleNamespace(**settings)) == expected_day


@pytest.mark.parametrize(
    "value, expected",
    [
        # Test reading a date from a collection, which stores them as dates on
        # the filesystem backend and as iso strings on mongo
        # C1: an iso string, as mongo returns
        ("2026-09-11", dt.date(2026, 9, 11)),
        # C2: a date, as the filesystem returns
        (dt.date(2026, 9, 11), dt.date(2026, 9, 11)),
        # C3: nothing, expect nothing rather than an error
        (None, None),
    ],
)
def test_as_a_date_reads_either_backend(value, expected):
    assert as_a_date(value) == expected


def test_a_project_with_no_lead_goes_to_the_unassigned_document(documents):
    # Test that an unled project is an orphan, which is how they are found and
    # assigned
    assert "GPU solver" in documents["unassigned"]
    assert "GPU solver" not in documents["pliu"]


@pytest.mark.parametrize(
    "heading, expected_goal",
    [
        # Test that each goal is rendered under the heading its status puts it
        # under, so the document follows the meeting
        # C1: an open goal in the current period, expect the goals section
        ("## Goals — 2026Q3", "Get the fits converging"),
        # C2: a goal held back, expect the wishlist
        ("## Wishlist goals", "Port the solver to GPU"),
        ("## Wishlist goals", "A tutorial notebook"),
        # C4: a goal from a past period, expect the archive
        ("### Goals — 2026Q2", "Reproduce the 2019 result"),
    ],
)
def test_a_goal_is_rendered_under_its_status(heading, expected_goal, documents):
    doc = documents["pliu"]
    section = doc.split(heading)[1].split("\n##")[0]
    assert expected_goal in section


def test_a_held_goal_carries_its_breakdown():
    # Test that a wishlist entry written as a list with a list under it comes
    # back that way.  A piece of a goal is written under it, unnumbered and
    # with a box, since the number says which project a goal is of and a piece
    # is of whatever its goal is
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    held = dict(GOALS[0], _id="g-wish", text="Relaunch with these", status="wishlist", first_period="2026Q3")
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead="pliu")],
        "mc_goals": [
            held,
            dict(held, _id="g-one", text="XANESCalculator", parent="g-wish"),
            dict(held, _id="g-two", text="LJCalculator", parent="g-wish", status="finished"),
        ],
        "mc_tasks": [],
        "people": [],
    }
    document = "\n".join(builder.documents()["pliu"])
    wishlist = document.split("## Wishlist goals")[1]
    assert "- 1.1  Relaunch with these  ^g-wish" in wishlist
    assert "  - [ ] XANESCalculator  ^g-one" in wishlist
    assert "  - [x] ~~LJCalculator~~  ^g-two" in wishlist


@pytest.mark.parametrize(
    "expected_line",
    [
        # Test the notes that make a rolled goal legible without a second
        # record, since a goal that moves period is one record that moved
        # C1: in the current period, expect how long it has been carried
        "Get the fits converging  ^g-converge  (carried since 2026Q2)",
        # C2: in the period it came from, expect it struck through and where
        # it went, since that period is done with it
        "~~Get the fits converging~~  ^g-converge  (→ rolled to 2026Q3)",
        # C3: a goal that closed, expect it struck through and dated
        "~~Reproduce the 2019 result~~  ^g-repro  (finished 2026-06-30)",
    ],
)
def test_a_carried_goal_says_so_in_both_periods(expected_line, documents):
    assert expected_line in documents["pliu"]


def test_a_period_typed_in_another_case_is_the_same_period():
    # Test a goal stored under a period typed by hand, 2026Summer, beside one
    # the build wrote as 2026summer.  Expect one summer section in the archive
    # holding both, and the fall goal under the current heading, rather than
    # the capitalised spelling sorting as a later period and taking over
    typed = dict(GOALS[4], _id="g-typed", period="2026Summer", first_period="2026Summer", text="Typed by hand")
    built = dict(
        GOALS[4], _id="g-built", period="2026summer", first_period="2026summer", text="Written by a build"
    )
    this_period = dict(GOALS[1], period="2026fall", first_period="2026fall")
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": [typed, built, this_period], "mc_tasks": []}
    document = "\n".join(builder.documents()["pliu"])
    assert "## Goals — 2026fall" in document
    assert "2026Summer" not in document
    assert document.count("### Goals — 2026summer") == 1
    assert "~~Typed by hand~~" in document
    assert "~~Written by a build~~" in document


@pytest.mark.parametrize(
    "expected_line",
    [
        # Test that a task carries its checkbox state and its stable id, and is
        # numbered against the goal it belongs to
        # C1: an unfinished task, expect an empty box
        "- [ ] 1.1.1  Re-run the fits  ^t-bg",
        # C2: a finished task, expect a ticked box and a strike through it,
        # since that is how the group marks something off
        "- [x] 1.1.2  ~~Send the convergence plot~~  ^t-plot",
    ],
)
def test_a_task_is_rendered_with_its_state_and_id(expected_line, documents):
    assert expected_line in documents["pliu"]


def test_targets_run_backwards_from_the_latest(documents):
    # Test that the latest target is nearest the top, which is the order the
    # meeting reads in
    doc = documents["pliu"]
    assert doc.index("## By Fri 2026-09-11") < doc.index("## By Fri 2026-09-04")


def test_a_task_is_under_the_date_it_is_due_by():
    # Test a group that meets on Wednesday, with tasks due on a Friday, as
    # when somebody has changed a heading's date by hand.  Expect them under
    # that Friday, not moved to a meeting day
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS}
    builder.meeting_day = "wednesday"
    doc = "\n".join(builder.documents()["pliu"])
    assert "## By Fri 2026-09-11" in doc
    assert "## By Wed 2026-09-09" not in doc


def test_nobody_has_to_type_the_numbers_or_the_ids(documents):
    # Test that every goal and task line carries the id it will be matched back
    # by, since the numbers beside them are positional and get rewritten
    doc = documents["pliu"]
    for _id in ["g-converge", "g-methods", "g-gpu", "g-tutorial", "t-bg", "t-plot"]:
        assert f"^{_id}" in doc


@pytest.mark.parametrize(
    "text, expected_ids",
    [
        # Test reading the ids a document carries, which is how a render keeps
        # an order somebody chose in a meeting
        # C1: ids in the order they appear, expect that order
        ("- one ^g-b\n- two ^g-a\n", ["g-b", "g-a"]),
        # C2: an id repeated, as a rolled goal is, expect it once
        ("- one ^g-b\n- again ^g-b\n- two ^g-a\n", ["g-b", "g-a"]),
        # C3: nothing to read, expect nothing
        ("# Mission control — pliu\n", []),
    ],
)
def test_ids_in_document_reads_the_order(text, expected_ids):
    assert ids_in_document(text) == expected_ids


@pytest.mark.parametrize(
    "order, expected_ids",
    [
        # Test the ordering rule: the document wins for what it mentions, and
        # anything else follows it
        # C1: the document names both, expect its order rather than the default
        (["p-orphan", "p-pdf"], ["p-orphan", "p-pdf"]),
        # C2: the document names one, expect it first and the rest after
        (["p-orphan"], ["p-orphan", "p-pdf"]),
        # C3: the document names none, expect the fallback order
        ([], ["p-orphan", "p-pdf"]),
        # C4: the document names something that is gone, expect it ignored
        (["p-deleted", "p-pdf"], ["p-pdf", "p-orphan"]),
    ],
)
def test_in_document_order_puts_the_document_first(order, expected_ids):
    ordered = in_document_order(PROJECTS, order, lambda p: p["_id"])
    assert [p["_id"] for p in ordered] == expected_ids


def test_moving_a_project_renumbers_everything_under_it():
    # Test the meeting workflow: somebody cuts a project and pastes it above
    # another, and everything follows.  The numbers are positional, so the
    # projects, their goals and the tasks of the week all renumber, and none
    # of it touches the collections
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(p, lead="pliu") for p in PROJECTS],
        "mc_goals": GOALS,
        "mc_tasks": TASKS,
        "people": [],
    }
    first = "\n".join(builder.documents({"pliu": ["p-pdf", "p-orphan"]})["pliu"])
    assert "1. **Nanoparticle structure from the PDF**" in first
    assert "- 1.1  Get the fits converging" in first

    moved = "\n".join(builder.documents({"pliu": ["p-orphan", "p-pdf"]})["pliu"])
    assert "1. **GPU solver**" in moved
    assert "2. **Nanoparticle structure from the PDF**" in moved
    assert "- 2.1  Get the fits converging" in moved
    assert "- [ ] 2.1.1  Re-run the fits" in moved


@pytest.mark.parametrize(
    "numbers, expected_order",
    [
        # Test that numbers order the way they are read aloud rather than the
        # way their text sorts.  A person with ten goals of one project had
        # the week of 1.10 written above the week of 1.2.
        # C1: past the first nine, where text and number part company
        (["1.2", "1.10", "1.9"], ["1.2", "1.9", "1.10"]),
        # C2: three deep, as a task of a goal of a project is
        (["1.2.10", "1.2.2", "1.10.1"], ["1.2.2", "1.2.10", "1.10.1"]),
    ],
)
def test_numbers_order_as_numbers(numbers, expected_order):
    assert sorted(numbers, key=number_key) == expected_order


def test_a_render_keeps_the_order_the_document_chose():
    # Test the whole rule through a render: a person who has reordered their
    # projects keeps that order, and a new project joins the end
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS}
    both = [dict(p, lead="pliu") for p in PROJECTS]
    builder.gtx["mc_projects"] = both
    reordered = builder.documents({"pliu": ["p-orphan"]})["pliu"]
    projects = [line for line in reordered if line.startswith(("1. ", "2. "))]
    assert projects[0].endswith("^p-orphan")
    assert projects[1].endswith("^p-pdf")


def test_a_goal_finished_this_period_is_still_shown():
    # Test that closing a goal does not make it disappear.  The goals section
    # used to show only open ones and the archive only past periods, so a goal
    # finished in the current period appeared nowhere, and reviewing the period
    # is most of what the meeting is for.
    finished_now = dict(GOALS[1], status="finished", end_date="2026-09-11")
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": [GOALS[0], finished_now], "mc_tasks": []}
    doc = "\n".join(builder.documents()["pliu"])
    section = doc.split("## Goals — 2026Q3")[1].split("\n##")[0]
    assert "Draft the methods section" in section
    assert "(finished 2026-09-11)" in section


@pytest.mark.parametrize(
    "people, expected_name, expected_heading",
    [
        # Test what a document is called and headed.  It is for a person to
        # open, so it carries their name rather than their id.
        # C1: the people collection knows them, expect their first name
        ([{"_id": "pliu", "name": "Pei Liu"}], "pei", "Pei Liu"),
        # C2: it does not know them, expect the id, so a document is still written
        ([], "pliu", "pliu"),
    ],
)
def test_a_document_is_named_for_the_person(people, expected_name, expected_heading):
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS, "people": people}
    assert builder.document_name("pliu") == expected_name
    assert builder.documents()["pliu"][0] == f"# Mission control — {expected_heading}"


def test_the_unassigned_document_is_not_named_for_a_person():
    # Test that the orphans document keeps its own name, since no person owns it
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS, "people": []}
    assert builder.document_name("unassigned") == "unassigned"


SUB_TASKS = [
    {
        "_id": "t-bg",
        "goal": "g-converge",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-11",
        "text": "Re-run the fits",
        "status": "active",
    },
    {
        "_id": "t-sub1",
        "goal": "g-converge",
        "parent": "t-bg",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-11",
        "text": "Rebuild the background model",
        "status": "finished",
    },
    {
        "_id": "t-sub2",
        "goal": "g-converge",
        "parent": "t-bg",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-11",
        "text": "Check it against the standard",
        "status": "active",
    },
    {
        "_id": "t-subsub",
        "goal": "g-converge",
        "parent": "t-sub2",
        "due_date": "2026-09-11",
        "first_due_date": "2026-09-11",
        "text": "Fetch the standard from the archive",
        "status": "active",
    },
]


@pytest.fixture
def nested():
    """Return a document whose tasks are nested two deep."""
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": SUB_TASKS}
    return "\n".join(builder.documents()["pliu"])


@pytest.mark.parametrize(
    "expected_line",
    [
        # Test that sub tasks are written under the task they belong to, as
        # deep as they go, since a meeting wanders into sub sub tasks
        # C1: the task itself, at the top level
        "- [ ] 1.1.1  Re-run the fits  ^t-bg",
        # C2: a sub task, indented once and not numbered, since a number says
        # which goal and which of its tasks and a sub task is neither
        "  - [x] ~~Rebuild the background model~~  ^t-sub1",
        # C3: another sub task alongside it
        "  - [ ] Check it against the standard  ^t-sub2",
        # C4: a sub sub task, indented twice and still not numbered
        "    - [ ] Fetch the standard from the archive  ^t-subsub",
    ],
)
def test_a_task_carries_the_tasks_under_it(expected_line, nested):
    assert expected_line in nested


def test_a_sub_task_is_not_listed_as_a_task_of_its_own(nested):
    # Test that a sub task appears once, under its parent, rather than also as
    # one of the week's tasks
    assert nested.count("^t-sub1") == 1
    assert "1.1.2" not in nested


@pytest.mark.parametrize(
    "expected_line",
    [
        # Test that the archive strikes through everything a past period is
        # done with, which is what finished in it and what rolled out of it
        # C1: a goal that finished in that period
        "- 1.4  ~~Reproduce the 2019 result~~  ^g-repro  (finished 2026-06-30)",
        # C2: a goal that rolled out of it, which that period is equally done
        # with even though the goal itself is still going
        "- 1.1  ~~Get the fits converging~~  ^g-converge  (→ rolled to 2026Q3)",
    ],
)
def test_the_archive_strikes_through_what_left_the_period(expected_line, documents):
    assert expected_line in documents["pliu"]


def test_a_rolled_goal_is_not_struck_in_the_period_it_moved_to(documents):
    # Test that striking it in the archive does not strike it where it is now,
    # since it is still to be done
    current = documents["pliu"].split("## Goals — 2026Q3")[1].split("\n##")[0]
    assert "- 1.1  Get the fits converging  ^g-converge  (carried since 2026Q2)" in current


def test_a_project_lists_who_is_on_it(documents):
    # Test that the people on a project are written under it, as a reminder
    # when talking about it
    assert "   with: ascopatz, afriend" in documents["pliu"]


def test_a_project_with_nobody_on_it_says_nothing(documents):
    # Test that an empty list leaves the line out rather than writing a bare
    # heading with nothing after it
    assert "   with: \n" not in documents["unassigned"]
    assert "with:" not in documents["unassigned"]


def test_what_a_project_is_about_is_written_under_it():
    # Test that the description goes back into the document, so that reading
    # one and writing it again does not lose the paragraph somebody typed
    described = dict(PROJECTS[0], project_description="what this project is about")
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": [described], "mc_goals": [], "mc_tasks": []}
    document = "\n".join(builder.documents()["pliu"])
    assert "   what this project is about" in document


@pytest.mark.parametrize(
    "collection, dropped_id, gone, kept",
    [
        # Test that a thing somebody deleted from their document does not come
        # back the next time the document is built.  Deleting a line is how a
        # thing is deleted, and the sync marks it dropped rather than removing
        # it, so the render is what has to honour the deletion.
        # C1: a project was dropped, expect the document without it
        ("mc_projects", "p-orphan", "^p-orphan", "^p-pdf"),
        # C2: a goal was dropped, expect the document without it
        ("mc_goals", "g-methods", "^g-methods", "^g-converge"),
        # C3: a task was dropped, expect the document without it
        ("mc_tasks", "t-bg", "^t-bg", "^t-plot"),
    ],
)
def test_a_dropped_thing_does_not_come_back(collection, dropped_id, gone, kept):
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    records = {
        "mc_projects": [dict(p, lead="pliu") for p in PROJECTS],
        "mc_goals": GOALS,
        "mc_tasks": TASKS,
    }
    builder.gtx = {
        name: [dict(r, status="dropped") if r["_id"] == dropped_id else r for r in rs]
        for name, rs in records.items()
    }
    document = "\n".join(builder.documents()["pliu"])
    assert gone not in document
    assert kept in document


def test_a_sub_task_outlives_the_task_it_hung_off():
    # Test that deleting a task does not silently take an unrelated sub task
    # with it.  A sub task with no task above it is shown in its own right,
    # numbered like any other, rather than disappearing from the document
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": PROJECTS,
        "mc_goals": GOALS,
        "mc_tasks": [dict(t, status="dropped") if t["_id"] == "t-bg" else t for t in SUB_TASKS],
    }
    document = "\n".join(builder.documents()["pliu"])
    assert "^t-bg" not in document
    assert "\n- [x] 1.1.1  ~~Rebuild the background model~~  ^t-sub1" in document


def test_a_project_is_written_as_paragraphs_markdown_can_render():
    # Test that what is written under a project is separated by blank lines.
    # Markdown runs consecutive lines into one paragraph, so without them a
    # project reads as a single block wherever the document is rendered
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    described = dict(PROJECTS[0], project_description="what this project is about")
    builder.gtx = {"mc_projects": [described], "mc_goals": [], "mc_tasks": []}
    document = "\n".join(builder.documents()["pliu"])
    assert "^p-pdf\n\n   deliverable: Submit the paper\n\n   with: " in document
    assert "ascopatz, afriend\n\n   what this project is about\n" in document


LONG = (
    "build an AI campaign using simple models such as random forest to predict "
    "which of the samples in the matrix are worth measuring at the beamline"
)


def test_a_wrapped_document_reads_back_the_same():
    # Test the two halves against each other over text long enough to be
    # broken several times: a project's description, a goal, a task and the sub
    # task under it all come back whole, and no line is wider than the width
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], project_description=LONG)],
        "mc_goals": [dict(GOALS[0], text=LONG)],
        "mc_tasks": [
            dict(TASKS[0], text=LONG),
            dict(TASKS[0], _id="t-sub", parent="t-bg", text=f"a sub task, {LONG}"),
        ],
    }
    lines = builder.documents()["pliu"]
    read = parse_document("\n".join(lines) + "\n")
    assert max(len(line) for line in lines) <= WIDTH
    assert read["projects"][0]["project_description"] == LONG
    assert read["goals"][0]["text"] == LONG
    assert [task["text"] for task in read["tasks"]] == [LONG, f"a sub task, {LONG}"]
    assert read["tasks"][1]["parent"] == read["tasks"][0]["_id"]


TYPED_BY_HAND = """# Mission control — Pei Liu

## Projects

1. **GPU solver**

2. **Nanoparticle structure from the PDF**

## Goals — 2026Q3

- 2.1  Draft the methods section
- 2.2  Get the fits converging
"""


def test_a_document_with_no_ids_still_says_what_order_it_is_in():
    # Test that a document somebody typed keeps the order they typed.  A line
    # carries an id only once a render has put one there, so until then the
    # text of the line is what says which thing it is, and without that a
    # render sorts by id and hands back an order nobody chose
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(p, lead="pliu") for p in PROJECTS],
        "mc_goals": GOALS,
        "mc_tasks": TASKS,
    }
    document = "\n".join(builder.documents({"pliu": keys_in_document(TYPED_BY_HAND)})["pliu"])
    assert "1. **GPU solver**  ^p-orphan" in document
    assert "2. **Nanoparticle structure from the PDF**  ^p-pdf" in document
    assert "- 2.1  Draft the methods section  ^g-methods" in document


@pytest.mark.parametrize(
    "document, expected_keys",
    [
        # Test what a document is read as naming, which is what a render puts
        # back in order.
        # C1: lines carrying ids, expect the ids and the texts both, so that
        # either finds the thing again
        (
            "## Projects\n\n1. **A project**  ^p1\n",
            ["p1", "A project"],
        ),
        # C2: a line carrying no id, expect its text, since that is all it
        # says about which thing it is
        (
            "## Projects\n\n1. **A project**\n",
            ["A project"],
        ),
        # C3: a document that cannot be read at all, expect the ids it carries
        # rather than nothing, since a broken file still says something
        (
            "## Goals — 2026Q3\n\n- 9.9  a goal of no project  ^g9\n",
            ["g9"],
        ),
    ],
)
def test_keys_in_document_reads_ids_and_texts(document, expected_keys):
    keys = keys_in_document(document)
    assert [key for key in keys if key in expected_keys] == expected_keys


@pytest.mark.parametrize(
    "lead",
    [
        # Test that a placeholder lead is not taken for a person.  The adder
        # writes tbd into a stub, and projecta wrote na, and neither is
        # somebody whose document should be written.
        # C1: the adder's placeholder
        "tbd",
        # C2: the one projecta used
        "na",
        # C3: what a form leaves behind
        "",
    ],
)
def test_a_project_nobody_leads_goes_to_the_unassigned_document(lead):
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead=lead)],
        "mc_goals": [],
        "mc_tasks": [],
        "people": [],
    }
    documents = builder.documents()
    assert list(documents) == ["unassigned"]


def test_every_section_is_written_even_with_nothing_in_it():
    # Test that a document has all its headings whether or not there is
    # anything under each.  Somebody typing into a new file needs somewhere to
    # type, and a heading that appears only once it has content cannot be
    # typed under
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead="pliu")],
        "mc_goals": [],
        "mc_tasks": [],
        "people": [],
    }
    document = "\n".join(builder.documents()["pliu"])
    for heading in [
        "## Projects",
        "## Goals — ",
        f"## {by_heading(target_date(dt.date.today()))}",
        "## On-deck tasks",
        "## Wishlist goals",
        "## Archive",
    ]:
        assert heading in document
    assert "\n\n\n" not in document


def test_the_archive_reads_in_the_order_the_periods_came_round():
    # Test that the archive is ordered by when a period happened rather than
    # by the letters of its name.  Named periods do not sort into the order
    # they come round, so an archive sorted on the text would put the autumn
    # term of a year before its spring
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.periods = {"fall": "10-01", "winter": "01-01", "spring": "04-01"}
    named = [
        dict(GOALS[0], _id=f"g-{period}", period=period, first_period=period, status="finished")
        for period in ("2026winter", "2026spring", "2026fall", "2027winter")
    ]
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead="pliu")],
        "mc_goals": named,
        "mc_tasks": [],
        "people": [],
    }
    document = "\n".join(builder.documents()["pliu"])
    archived = [line for line in document.splitlines() if line.startswith("### Goals — ")]
    assert archived == ["### Goals — 2026fall", "### Goals — 2026spring", "### Goals — 2026winter"]
    # the latest period is the current one, so it heads the document rather
    # than the archive
    assert "## Goals — 2027winter" in document


def render_into(tmp_path, gtx):
    """Return a builder writing into a directory."""
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = gtx
    builder.mcdir = tmp_path / "mission-control"
    builder.bldir = str(tmp_path / "build")
    return builder


BUILDABLE = {
    "mc_projects": [{"_id": "p1", "name": "a project", "status": "active", "lead": "pliu"}],
    "mc_goals": [
        {
            "_id": "g1",
            "project": "p1",
            "period": "2026fall",
            "first_period": "2026fall",
            "text": "a stored goal",
            "status": "active",
        }
    ],
    "mc_tasks": [],
    "people": [{"_id": "pliu", "name": "Pei Liu"}],
}


def test_a_build_writes_a_document_that_holds_nothing_new(tmp_path):
    # Test the ordinary build: the document says what the collections say, so
    # writing it over loses nothing and it is written
    builder = render_into(tmp_path, BUILDABLE)
    builder.render()
    written = (builder.mcdir / "pei.md").read_text(encoding="utf-8")
    assert "^g1" in written
    builder.render()
    assert (builder.mcdir / "pei.md").read_text(encoding="utf-8") == written


def test_a_build_leaves_a_document_that_holds_work_of_its_own(tmp_path, capsys):
    # Test the promise the whole design rests on: a build writes the
    # collections out over the document, so a document holding anything the
    # collections do not have is left alone rather than written over.  Simon
    # lost a morning's work to this, typed into the file and never synced
    builder = render_into(tmp_path, BUILDABLE)
    builder.render()
    path = builder.mcdir / "pei.md"
    typed = path.read_text(encoding="utf-8").replace(
        "## On-deck tasks", "ask about the beamtime\n\n## On-deck tasks"
    )
    path.write_text(typed, encoding="utf-8")

    builder.render()
    assert path.read_text(encoding="utf-8") == typed
    said = capsys.readouterr().out
    assert "was left alone" in said
    assert "ask about the beamtime" in said
    assert "u-mcsync" in said


def test_a_build_leaves_a_document_edited_since_it_was_read(tmp_path, capsys):
    # Test the guard the words cannot give: a tick, a strike, a move or a
    # deletion changes no words, so a document holding one is known to be
    # waiting on a sync only by its having changed at all since it was last
    # read or written.  Simon lost a set of deletions to this, the sync having
    # refused the document and the build then writing the lines back
    builder = render_into(tmp_path, BUILDABLE)
    builder.render()
    path = builder.mcdir / "pei.md"
    deleted = "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if "^g1" not in line) + "\n"
    path.write_text(deleted, encoding="utf-8")

    builder.render()
    assert path.read_text(encoding="utf-8") == deleted
    said = capsys.readouterr().out
    assert "edited since it was last read" in said
    assert "u-mcsync" in said
    # once the sync has read it, the build goes ahead
    mark_read(builder.bldir, "pei.md", deleted)
    builder.render()
    assert "^g1" in path.read_text(encoding="utf-8")


def test_a_build_keeps_the_document_it_wrote_over(tmp_path):
    # Test that a document written over is still recoverable, since a render
    # that loses nothing by its own reckoning may still surprise somebody
    builder = render_into(tmp_path, BUILDABLE)
    builder.render()
    first = (builder.mcdir / "pei.md").read_text(encoding="utf-8")
    builder.gtx = dict(BUILDABLE, mc_goals=[dict(BUILDABLE["mc_goals"][0], text="a stored goal")])
    builder.render()
    assert (tmp_path / "build" / "mission-control-previous" / "pei.md").read_text(encoding="utf-8") == first


GROUP = [
    {"_id": "pliu", "name": "Pei Liu", "active": True},
    {"_id": "gone", "name": "Has Left", "active": False},
    {"_id": "quiet", "name": "No Mark Either Way"},
]
THEIR_PROJECTS = [
    dict(PROJECTS[0], _id="p-pliu", lead="pliu"),
    dict(PROJECTS[0], _id="p-gone", lead="gone"),
    dict(PROJECTS[0], _id="p-quiet", lead="quiet"),
    dict(PROJECTS[1], _id="p-nobody"),
]


def a_group_build(tmp_path, **rc):
    """Return a builder over a group of three, one of whom has left."""
    builder = render_into(tmp_path, {**BUILDABLE, "mc_projects": THEIR_PROJECTS, "people": GROUP})
    for key, value in rc.items():
        setattr(builder, key, value)
    return builder


@pytest.mark.parametrize(
    "asked_for, expected_documents",
    [
        # Test whose documents a build writes.  A group of any age has more
        # people who have left than people in it, and reading through the
        # documents of both is the thing to avoid.
        # C1: nothing asked for, expect the group and the unassigned document,
        # and not the person who has left
        ({}, ["pei.md", "unassigned.md", "no.md"]),
        # C2: everything asked for, expect the one who has left as well
        ({"build_all": True}, ["pei.md", "unassigned.md", "no.md", "has.md"]),
        # C3: one person named, expect only theirs, whatever their standing.
        # Naming somebody is how their document is built after they leave
        ({"only_people": ["gone"]}, ["has.md"]),
        # C4: named by their name rather than their id
        ({"only_people": ["Has Left"]}, ["has.md"]),
    ],
)
def test_a_build_is_for_the_people_in_the_group(asked_for, expected_documents, tmp_path):
    builder = a_group_build(tmp_path, **asked_for)
    builder.render()
    assert sorted(p.name for p in builder.mcdir.glob("*.md")) == sorted(expected_documents)


@pytest.mark.parametrize(
    "named, expected_documents",
    [
        # Test the people a group writes for besides its own.  active says
        # whether somebody is in the group and should say nothing else, so
        # somebody who has graduated and is still collaborating is named here
        # rather than marked active.
        # C1: nobody named, expect the group and the unassigned document
        ([], ["pei.md", "unassigned.md", "no.md"]),
        # C2: the one who has left named by id, expect their document too
        (["gone"], ["pei.md", "unassigned.md", "no.md", "has.md"]),
        # C3: named by their name rather than their id, as --people takes them
        (["Has Left"], ["pei.md", "unassigned.md", "no.md", "has.md"]),
        # C4: somebody named who is in the group anyway, expect no change and
        # no complaint
        (["pliu"], ["pei.md", "unassigned.md", "no.md"]),
        # C5: a name nothing knows, expect it passed over rather than an error
        (["nobody-of-that-name"], ["pei.md", "unassigned.md", "no.md"]),
    ],
)
def test_a_group_writes_for_the_people_it_names_as_well(named, expected_documents, tmp_path):
    builder = a_group_build(tmp_path)
    builder.rc = SimpleNamespace(mission_control_also_build=named)
    builder.render()
    assert sorted(p.name for p in builder.mcdir.glob("*.md")) == sorted(expected_documents)


def test_somebody_with_no_mark_either_way_is_in_the_group(tmp_path):
    # Test the default the people schema gives: active is not required and
    # defaults to true, so a record written without it is somebody nobody has
    # had to think about rather than somebody who has left
    builder = a_group_build(tmp_path)
    builder.render()
    assert (builder.mcdir / "no.md").is_file()


def test_a_build_says_how_many_documents_it_left_out(tmp_path, capsys):
    # Test that leaving documents out is said rather than silent, since a
    # document that stops being written looks exactly like one nobody has
    builder = a_group_build(tmp_path)
    builder.render()
    said = capsys.readouterr().out
    assert "1 documents were not built" in said
    assert "--all" in said


IDEA = {
    "_id": "g-idea",
    "project": "tbd",
    "lead": "pliu",
    "period": "2026fall",
    "first_period": "2026fall",
    "text": "write the OpEd about instrument access",
    "status": "wishlist",
}

ON_DECK = {
    "_id": "t-deck",
    "goal": "g-converge",
    "due_date": "2026-09-04",
    "first_due_date": "2026-09-04",
    "text": "Try the other background model",
    "status": "on-deck",
}


def test_a_held_thing_of_no_project_is_written_without_a_number():
    # Test that an idea nobody has taken on is written back as it was typed.
    # A number says which project a goal is of, and that is the thing nobody
    # has decided, so printing one would be making it up
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead="pliu")],
        "mc_goals": GOALS + [IDEA],
        "mc_tasks": [],
        "people": [],
    }
    document = "\n".join(builder.documents()["pliu"])
    assert "- write the OpEd about instrument access  ^g-idea" in document
    assert "^g-idea" in document.split("## Wishlist goals")[1].split("## Archive")[0]


@pytest.mark.parametrize(
    "task, expected_line",
    [
        # Test where a task on deck is written: under its own heading, out of
        # the weeks, numbered against its goal while the goal is of the period
        # C1: a task of a goal of the period, expect it numbered as in a week
        (ON_DECK, "- [ ] 1.1.1  Try the other background model  ^t-deck"),
        # C2: a task of no goal yet, expect it written without a number
        (dict(ON_DECK, goal="tbd", lead="pliu"), "- [ ] Try the other background model  ^t-deck"),
        # C3: a task of a goal that is finished, which a week would not show,
        # expect it still on deck rather than lost with the goal
        (dict(ON_DECK, goal="g-repro"), "Try the other background model  ^t-deck"),
    ],
)
def test_a_task_on_deck_is_written_under_its_own_heading(task, expected_line):
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS + [task], "people": []}
    document = "\n".join(builder.documents()["pliu"])
    on_deck = document.split("## On-deck tasks")[1].split("## Wishlist goals")[0]
    assert expected_line in on_deck
    assert "^t-deck" not in document.split("## On-deck tasks")[0]


def test_a_piece_of_a_task_on_deck_goes_with_it():
    # Test a task pasted down with a piece under it, which the piece may have
    # ticked off.  Expect the piece under the task on deck, not in the week
    # its due date falls in
    piece = dict(ON_DECK, _id="t-piece", parent="t-deck", text="Check the Qmax", status="finished")
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {"mc_projects": PROJECTS, "mc_goals": GOALS, "mc_tasks": TASKS + [ON_DECK, piece], "people": []}
    document = "\n".join(builder.documents()["pliu"])
    on_deck = document.split("## On-deck tasks")[1].split("## Wishlist goals")[0]
    assert "  - [x] ~~Check the Qmax~~  ^t-piece" in on_deck
    assert "^t-piece" not in document.split("## On-deck tasks")[0]


def test_a_held_thing_goes_to_the_document_of_whoever_wrote_it():
    # Test that an idea of no project still knows whose it is.  It cannot be
    # reached through a project, so without this it would belong to nobody and
    # appear in no document at all
    builder = MissionControlBuilder.__new__(MissionControlBuilder)
    builder.gtx = {
        "mc_projects": [dict(PROJECTS[0], lead="pliu"), dict(PROJECTS[1], lead="ascopatz")],
        "mc_goals": [IDEA],
        "mc_tasks": [],
        "people": [],
    }
    documents = builder.documents()
    assert "^g-idea" in "\n".join(documents["pliu"])
    assert "^g-idea" not in "\n".join(documents["ascopatz"])


LONG_AGO = "2020-06-30"
RECENTLY = (dt.date.today() - dt.timedelta(days=30)).isoformat()


def a_finished_build(tmp_path, **rc):
    """Return a builder over one old finished project and one just
    finished."""
    projects = [
        dict(
            PROJECTS[0],
            _id="p-old",
            name="An old finished project",
            lead="pliu",
            status="finished",
            end_date=LONG_AGO,
        ),
        dict(
            PROJECTS[0],
            _id="p-new",
            name="A just finished project",
            lead="pliu",
            status="finished",
            end_date=RECENTLY,
        ),
        dict(PROJECTS[0], _id="p-live", name="A live project", lead="pliu", status="active"),
    ]
    goals = [dict(GOALS[0], _id="g-old", project="p-old", text="a goal of the old project")]
    builder = render_into(
        tmp_path,
        {
            "mc_projects": projects,
            "mc_goals": goals,
            "mc_tasks": [],
            # pliu is in the group, so that render writes their document
            "people": [{"_id": "pliu", "name": "Pei Liu", "active": True}],
        },
    )
    for key, value in rc.items():
        setattr(builder, key, value)
    return builder


def test_a_finished_project_is_one_struck_line_in_the_archive(tmp_path):
    # Test what a project that is over looks like.  It is done with, so it
    # does not take a number at the top or carry the goals that got it there;
    # it is one line saying it happened, and what it was to deliver and what
    # it was about are in the collections for a report to build from
    builder = a_finished_build(tmp_path)
    document = "\n".join(builder.documents()["pliu"])
    archive = document.split("## Archive")[1]
    assert "- ~~A just finished project~~  (finished" in archive
    assert "^p-new" in archive
    # it is not among the projects being worked on, and the live one is 1
    assert "1. **A live project**  ^p-live" in document
    assert "**A just finished project**" not in document.split("## Archive")[0]
    # and its goals went with it
    assert "a goal of the old project" not in document


def test_a_document_written_before_a_project_finished_is_still_written_over(tmp_path):
    # Test the build against a document from before the project was finished.
    # The archive line leaves out what the project was to deliver and what it
    # was about, and the old document has both, so without accounting for them
    # the build reads them as work the collections do not have and refuses --
    # for good, since a sync cannot store them either
    def build(status):
        project = dict(
            PROJECTS[0],
            _id="p-one",
            name="The one project",
            lead="pliu",
            status=status,
            end_date="2026-09-01",
            project_description="what this project was about",
            project_deliverable="Submit the paper",
        )
        builder = render_into(
            tmp_path,
            {
                "mc_projects": [project],
                "mc_goals": [],
                "mc_tasks": [],
                "people": [{"_id": "pliu", "name": "Pei Liu", "active": True}],
            },
        )
        builder.render()
        return (builder.mcdir / "pei.md").read_text(encoding="utf-8")

    before = build("active")
    assert "deliverable: Submit the paper" in before
    assert "what this project was about" in before

    after = build("finished")
    assert "- ~~The one project~~  (finished 2026-09-01)" in after
    assert "deliverable: Submit the paper" not in after
    assert "what this project was about" not in after


def test_a_finished_goal_keeps_no_tasks(tmp_path):
    # Test the same rule one level down: what hangs under something finished
    # goes with it, so a finished goal does not keep a week's tasks under it
    builder = render_into(
        tmp_path,
        {
            "mc_projects": [dict(PROJECTS[0], lead="pliu")],
            "mc_goals": [dict(GOALS[0], _id="g-done", text="a finished goal", status="finished")],
            "mc_tasks": [
                dict(TASKS[0], _id="t-under", goal="g-done", text="a task of the finished goal"),
            ],
            "people": [{"_id": "pliu", "name": "Pei Liu", "active": True}],
        },
    )
    document = "\n".join(builder.documents()["pliu"])
    assert "~~a finished goal~~" in document
    assert "a task of the finished goal" not in document


@pytest.mark.parametrize(
    "asked_for, expected_in, expected_out",
    [
        # Test which finished projects a document keeps.  Seeing what has just
        # been finished is worth the room it takes; a project finished years
        # ago is not, and somebody who has been in the group a while has many.
        # C1: nothing asked for, expect the recent one and not the old one
        ({}, ["^p-new", "^p-live"], ["^p-old", "a goal of the old project"]),
        # C2: everything asked for, expect the old one back
        ({"build_all": True}, ["^p-new", "^p-live", "^p-old"], []),
        # C3: a longer memory asked for in the runcontrol, expect it kept
        ({"keep_finished_days": 10000}, ["^p-old"], []),
        # C4: no memory at all, expect even the recent one goes
        ({"keep_finished_days": 0}, ["^p-live"], ["^p-old", "^p-new"]),
    ],
)
def test_a_project_finished_long_ago_leaves_the_document(asked_for, expected_in, expected_out, tmp_path):
    builder = a_finished_build(tmp_path, **asked_for)
    document = "\n".join(builder.documents()["pliu"])
    for expected in expected_in:
        assert expected in document
    for gone in expected_out:
        assert gone not in document


def test_retiring_a_project_is_not_taken_for_losing_it(tmp_path):
    # Test the two guards against each other.  A build refuses to write over a
    # document holding anything the collections do not have, and a retired
    # project is in the collections, so writing the document without it must
    # not read as losing it
    builder = a_finished_build(tmp_path, build_all=True)
    builder.render()
    path = builder.mcdir / "pei.md"
    assert "^p-old" in path.read_text(encoding="utf-8")

    builder = a_finished_build(tmp_path)
    builder.render()
    written = path.read_text(encoding="utf-8")
    assert "^p-old" not in written
    assert "^p-new" in written
