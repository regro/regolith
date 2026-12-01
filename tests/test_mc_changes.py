"""Tests for turning a read document into writes and drops."""

import datetime as dt

import pytest

from regolith.mc import adopt, changes, settled_status, target_date

SEMESTERS = {"spring": "01-01", "summer": "06-01", "fall": "09-01"}

TODAY = dt.date(2026, 9, 20)


def read(**kw):
    """Return a line as the parser hands it over."""
    base = {"_id": "g1", "project": "p1", "period": "2026Q3", "text": "a goal", "status": "active"}
    base.update(kw)
    return base


def stored(**kw):
    """Return a record as the collection holds it."""
    base = {
        "_id": "g1",
        "project": "p1",
        "period": "2026Q3",
        "first_period": "2026Q3",
        "text": "a goal",
        "status": "active",
    }
    base.update(kw)
    return base


def parsed(projects=(), goals=(), tasks=()):
    return {"person": "p", "projects": list(projects), "goals": list(goals), "tasks": list(tasks)}


def existing(projects=(), goals=(), tasks=()):
    return {
        "mc_projects": {p["_id"]: p for p in projects},
        "mc_goals": {g["_id"]: g for g in goals},
        "mc_tasks": {t["_id"]: t for t in tasks},
    }


@pytest.mark.parametrize(
    "read_status, existing_status, expected",
    [
        # Test what a status becomes after a document is read.  A document does
        # not say everything a status does, so reading one must not flatten
        # what it cannot express.
        # C1: written plainly, and it was proposed, expect it stays proposed
        ("active", "proposed", "proposed"),
        # C2: written plainly, and it was active, expect it stays active
        ("active", "active", "active"),
        # C3: written plainly, and it was held back, expect it has come back
        ("active", "on-deck", "active"),
        # C4: struck through, expect finished whatever it was
        ("finished", "proposed", "finished"),
        # C5: written under a holding heading, expect it is held
        ("on-deck", "active", "on-deck"),
        ("wishlist", "active", "wishlist"),
        # C6: newly typed, expect the default rather than an error
        ("active", None, "active"),
    ],
)
def test_a_status_survives_being_read(read_status, existing_status, expected):
    assert settled_status(read_status, existing_status) == expected


@pytest.mark.parametrize(
    "read_period, stored_first_period, expected_period, expected_first_period",
    [
        # Test that a period is stored spelled the group's way whatever case it
        # was typed in, since 2026Fall and 2026fall kept apart would sort as
        # two periods and each get a section of its own
        # C1: a heading typed with a capital over a record first set in a
        # capitalised period, expect both spelled the group's way
        ("2026Fall", "2026Summer", "2026fall", "2026summer"),
        # C2: a period written some other way, expect it left as it was
        ("2026Q4", "2026Q3", "2026Q4", "2026Q3"),
    ],
)
def test_a_period_is_stored_spelled_the_groups_way(
    read_period, stored_first_period, expected_period, expected_first_period
):
    writes, drops = changes(
        parsed(goals=[read(period=read_period)]),
        "pliu",
        existing(goals=[stored(first_period=stored_first_period)]),
        today=TODAY,
        periods=SEMESTERS,
    )
    assert writes["mc_goals"][0]["period"] == expected_period
    assert writes["mc_goals"][0]["first_period"] == expected_first_period


def on_wishlist(**kw):
    """Return a wishlist line as the parser hands it over: it says
    nothing about its project."""
    line = read(status="wishlist", **kw)
    del line["project"]
    return line


@pytest.mark.parametrize(
    "goals, stored_goals, expected",
    [
        # Test what a wishlist line is of.  The line says nothing about its
        # project, so a goal pasted down keeps the project it has, and a new
        # one is of none and of whoever's document it is in
        # C1: a stored goal of a project, expect the project kept
        ([on_wishlist()], [stored()], {"g1": ("p1", None)}),
        # C2: a new goal, expect it of no project and of the person
        ([on_wishlist(_id="g-new")], [], {"g-new": ("tbd", "pliu")}),
        # C3: a new piece under a goal of a project, expect it of that project
        (
            [on_wishlist(), on_wishlist(_id="g-piece", parent="g1")],
            [stored()],
            {"g1": ("p1", None), "g-piece": ("p1", None)},
        ),
    ],
)
def test_a_wishlist_goal_keeps_its_project_or_is_of_none(goals, stored_goals, expected):
    writes, drops = changes(parsed(goals=goals), "pliu", existing(goals=stored_goals), today=TODAY)
    assert {g["_id"]: (g["project"], g.get("lead")) for g in writes["mc_goals"]} == expected


def on_deck(**kw):
    """Return an on-deck line as the parser hands it over: it says
    nothing about its goal or its week."""
    line = {"_id": "t1", "text": "a task", "status": "on-deck"}
    line.update(kw)
    return line


@pytest.mark.parametrize(
    "tasks, stored_tasks, expected",
    [
        # Test what a task on deck is of and when it is due.  The line says
        # nothing about either, so a task pasted down keeps its goal and its
        # dates, and a new one is of no goal, of the person, and due by the
        # default target of the day it was read
        # C1: a stored task, expect its goal and dates kept
        (
            [on_deck()],
            [{"_id": "t1", "goal": "g1", "due_date": dt.date(2026, 9, 7), "first_due_date": dt.date(2026, 9, 7)}],
            {"t1": ("g1", None, dt.date(2026, 9, 7), dt.date(2026, 9, 7))},
        ),
        # C2: a new task, expect it of no goal, of the person, due by the default target
        ([on_deck(_id="t-new")], [], {"t-new": ("tbd", "pliu", target_date(TODAY), target_date(TODAY))}),
        # C3: a new piece under a stored task, expect it of that task's goal
        (
            [on_deck(), on_deck(_id="t-piece", parent="t1")],
            [{"_id": "t1", "goal": "g1", "due_date": dt.date(2026, 9, 7), "first_due_date": dt.date(2026, 9, 7)}],
            {
                "t1": ("g1", None, dt.date(2026, 9, 7), dt.date(2026, 9, 7)),
                "t-piece": ("g1", None, target_date(TODAY), target_date(TODAY)),
            },
        ),
    ],
)
def test_a_task_on_deck_keeps_its_goal_or_is_of_none(tasks, stored_tasks, expected):
    writes, drops = changes(parsed(tasks=tasks), "pliu", existing(tasks=stored_tasks), today=TODAY)
    written = {
        t["_id"]: (t["goal"], t.get("lead"), t["due_date"], t["first_due_date"]) for t in writes["mc_tasks"]
    }
    assert written == expected
    assert all(t["status"] == "on-deck" for t in writes["mc_tasks"])


def test_a_new_task_on_deck_is_due_on_the_day_the_group_meets():
    # Test a new task on deck, read on a Sunday, for a group that meets on
    # Wednesday.  Expect it due by the first Wednesday at least a week away,
    # not by the Monday
    writes, _ = changes(
        parsed(tasks=[on_deck(_id="t-new")]), "pliu", existing(), today=TODAY, meeting_day="wednesday"
    )
    assert writes["mc_tasks"][0]["due_date"] == dt.date(2026, 9, 30)


def test_something_newly_typed_is_written():
    # Test that a line somebody typed becomes a record, which is what makes
    # the document worth typing into
    writes, drops = changes(
        parsed(goals=[read(_id="new1", text="typed in the meeting")]), "pliu", existing(), today=TODAY
    )
    assert [g["_id"] for g in writes["mc_goals"]] == ["new1"]
    assert writes["mc_goals"][0]["first_period"] == "2026Q3"
    assert drops["mc_goals"] == []


def test_a_line_taken_out_is_dropped_rather_than_deleted():
    # Test the rule that makes a wrecked document survivable: what is gone
    # from it is marked, not removed
    writes, drops = changes(parsed(), "pliu", existing(goals=[stored()]), today=TODAY)
    assert drops["mc_goals"] == ["g1"]
    assert writes["mc_goals"] == []


@pytest.mark.parametrize(
    "field, first_field, first_value",
    [
        # Test that where something started is written once and never again,
        # since that is what says how long it has been carried
        # C1: a goal keeps the period it was first set in
        ("period", "first_period", "2026Q1"),
    ],
)
def test_where_something_started_is_not_rewritten(field, first_field, first_value):
    was = stored(**{first_field: first_value})
    writes, _ = changes(parsed(goals=[read(**{field: "2026Q3"})]), "pliu", existing(goals=[was]), today=TODAY)
    assert writes["mc_goals"][0][first_field] == first_value
    assert writes["mc_goals"][0][field] == "2026Q3"


def test_finishing_something_dates_it_once():
    # Test that closing a goal records when, and that reading the document
    # again does not move the date
    was = stored(status="active")
    writes, _ = changes(parsed(goals=[read(status="finished")]), "pliu", existing(goals=[was]), today=TODAY)
    assert writes["mc_goals"][0]["end_date"] == TODAY
    already = writes["mc_goals"][0]
    writes, _ = changes(
        parsed(goals=[read(status="finished")]), "pliu", existing(goals=[already]), today=dt.date(2026, 12, 25)
    )
    assert writes["mc_goals"][0]["end_date"] == TODAY


@pytest.mark.parametrize(
    "person, expected_lead",
    [
        # Test that the lead is whoever's document a project is written in,
        # which is what makes moving a block between files an assignment
        # C1: somebody's document, expect them
        ("pliu", "pliu"),
        # C2: the unassigned document, expect no lead at all
        (None, None),
    ],
)
def test_the_lead_is_whose_document_it_is(person, expected_lead):
    project = {"_id": "p1", "name": "a project", "status": "active"}
    writes, _ = changes(parsed(projects=[project]), person, existing(), today=TODAY)
    assert writes["mc_projects"][0].get("lead") == expected_lead


def test_a_line_whose_id_was_lost_finds_its_record_again():
    # Test the likeliest damage to a document: an id gone from a line that is
    # otherwise unchanged.  It must not store a second copy and drop the first.
    was = stored(_id="realid", text="a goal")
    writes, drops = changes(
        parsed(goals=[read(_id="mintedid", text="a goal")]), "pliu", existing(goals=[was]), today=TODAY
    )
    assert [g["_id"] for g in writes["mc_goals"]] == ["realid"]
    assert drops["mc_goals"] == []


def test_two_lines_that_read_the_same_do_not_take_the_same_record():
    # Test that matching on text hands a record to one line only, so typing a
    # second line saying the same thing makes a second record
    was = stored(_id="realid", text="a goal")
    writes, _ = changes(
        parsed(goals=[read(_id="realid", text="a goal"), read(_id="other", text="a goal")]),
        "pliu",
        existing(goals=[was]),
        today=TODAY,
    )
    assert sorted(g["_id"] for g in writes["mc_goals"]) == ["other", "realid"]


def test_adopting_leaves_something_genuinely_new_alone():
    # Test that text matching does not swallow a new line that happens to be
    # near an old one
    read_line = {"_id": "minted", "text": "something else"}
    assert adopt(read_line, {"realid": {"_id": "realid", "text": "a goal"}}, set()) == {}
    assert read_line["_id"] == "minted"


def test_a_goal_only_the_archive_shows_is_not_deleted():
    # Test that history is not read as a deletion.  The archive shows a goal
    # from a period that has passed and says nothing to store about it, so it
    # appears in no other section, and taking that for a deleted line would
    # have every sync drop everything anybody ever finished
    archived = stored(_id="g-old", period="2026Q2", first_period="2026Q2", status="finished")
    document = parsed(goals=[read(_id="g-live")], tasks=())
    document["mentioned"] = ["g-old"]
    writes, drops = changes(document, "pliu", existing(goals=[stored(_id="g-live"), archived]), today=TODAY)
    assert drops["mc_goals"] == []
    assert [g["_id"] for g in writes["mc_goals"]] == ["g-live"]


@pytest.mark.parametrize(
    "person, was, expected_status",
    [
        # Test the status a project gets from the document it was typed into.
        # Which document it is in is what says whether anybody is doing it, so
        # it is what sets the status of a project nobody has stored yet.
        # C1: newly typed into somebody's document, expect it is active,
        # because somebody leads it and it is on their agenda
        ("pliu", None, "active"),
        # C2: newly typed into the unassigned document, expect it is proposed,
        # which is what the adder helper makes as well
        (None, None, "proposed"),
        # C3: already stored and proposed, expect it keeps that whichever
        # document it is in, since only a new project takes the default
        ("pliu", "proposed", "proposed"),
        # C4: already stored and active, expect it keeps that
        (None, "active", "active"),
    ],
)
def test_a_project_takes_its_status_from_whose_document_it_is_in(person, was, expected_status):
    typed = {"_id": "p1", "name": "a project", "status": "active"}
    stored_projects = [dict(typed, status=was)] if was else []
    writes, _ = changes(parsed(projects=[typed]), person, existing(projects=stored_projects), today=TODAY)
    assert writes["mc_projects"][0]["status"] == expected_status


def read_project(**kw):
    """Return a project line as the parser hands it over."""
    base = {"_id": "minted-p", "name": "shock", "status": "active"}
    base.update(kw)
    return base


def read_task(**kw):
    """Return a task line as the parser hands it over."""
    base = {
        "_id": "minted-t",
        "goal": "minted-g",
        "text": "a task",
        "status": "active",
        "due_date": dt.date(2026, 9, 14),
    }
    base.update(kw)
    return base


STORED_PROJECT = {"_id": "pl-shock", "name": "shock", "status": "active", "lead": "pliu"}
STORED_TASK = {"_id": "t-old", "goal": "g-old", "text": "a task", "status": "active"}


def written(writes, collection):
    """Return what was written to one collection, keyed by id."""
    return {record["_id"]: record for record in writes[collection]}


@pytest.mark.parametrize(
    "shown_everything, expected",
    [
        # Test a document that has not caught up.  A project whose lead was
        # changed belongs to somebody else's document from then on, and the
        # one it used to be in still lists it.  Read against everything
        # stored, that line is the record it names; read against only this
        # person's records, it is a record nobody has, and the sync makes one
        # again out of what the single line happens to say.
        # C1: everything stored is offered, expect what is stored kept
        (True, {"status": "active", "begin_date": "2024-01-15", "grants": ["dmref15"]}),
        # C2: only this person's, expect it made again from the line alone,
        # which is what this fixes
        (False, {"status": "proposed", "begin_date": TODAY, "grants": None}),
    ],
)
def test_a_line_naming_something_stored_elsewhere_is_that_thing(shown_everything, expected):
    moved = {
        "_id": "p-moved",
        "name": "a project that moved",
        "status": "active",
        "lead": "ayang",
        "begin_date": "2024-01-15",
        "grants": ["dmref15"],
    }
    document = parsed(projects=[{"_id": "p-moved", "name": "a project that moved", "status": "active"}])
    everything = {"mc_projects": {"p-moved": moved}, "mc_goals": {}, "mc_tasks": {}}
    writes, _ = changes(
        document,
        None,
        existing(),
        today=TODAY,
        elsewhere=everything if shown_everything else None,
    )
    written = writes["mc_projects"][0]
    assert written["status"] == expected["status"]
    assert written["begin_date"] == expected["begin_date"]
    assert written.get("grants") == expected["grants"]


@pytest.mark.parametrize(
    "first_text, second_text, stored_text, expected_owner, expected_new, expected_sure",
    [
        # Test which of two lines sharing an id keeps it, when somebody copies a
        # line to make a new one and leaves the id on.  The one that says what
        # the collections already hold under the id is the original, so it
        # keeps the id and the history stored with it; the other is stored as
        # new.  Which line came first says nothing, since a copy is pasted
        # above the original as often as below it.
        # C1: the original written first and the copy below it, expect the
        # original to keep the id, the copy to be new, and the settlement sure
        (
            "the original goal",
            "a brand new goal",
            "the original goal",
            "the original goal",
            "a brand new goal",
            True,
        ),
        # C2: the copy pasted above the original, expect the original still to
        # keep the id and the copy still to be new, though it came first
        (
            "a brand new goal",
            "the original goal",
            "the original goal",
            "the original goal",
            "a brand new goal",
            True,
        ),
        # C3: a sync already stored the copy over the original, which is how
        # Caden's goal was lost, expect what is stored now to keep the id and
        # the lost goal to come back as new, so that neither is lost
        (
            "separate the srreal from the srfit",
            "add a few features",
            "add a few features",
            "add a few features",
            "separate the srreal from the srfit",
            True,
        ),
        # C4: both lines edited, so neither says what is stored, expect the
        # first to keep the id for now and the settlement not sure, which is
        # what stops the sync writing anything from the document
        (
            "reworded one way",
            "reworded another",
            "the original goal",
            "reworded one way",
            "reworded another",
            False,
        ),
        # C5: both lines still say what is stored, so there is still nothing to
        # tell them apart by, expect the same as C4
        (
            "the original goal",
            "the original goal",
            "the original goal",
            "the original goal",
            "the original goal",
            False,
        ),
    ],
)
def test_the_copy_of_a_line_is_told_from_its_original(
    first_text, second_text, stored_text, expected_owner, expected_new, expected_sure
):
    document = parsed(
        projects=[read_project(_id="pl-shock")],
        goals=[
            read(_id="g-shared", project="pl-shock", text=first_text),
            read(_id="g-minted", project="pl-shock", text=second_text),
        ],
    )
    document["copied"] = [{"collection": "mc_goals", "id": "g-shared", "copy": "g-minted"}]
    stored_goal = stored(_id="g-shared", project="pl-shock", text=stored_text, first_period="2026Q2")
    writes, drops = changes(
        document, "pliu", existing(projects=[STORED_PROJECT], goals=[stored_goal]), today=TODAY
    )

    copy = document["copied"][0]
    assert copy["kept"] == expected_owner
    assert copy["new"] == expected_new
    assert copy["sure"] is expected_sure
    # looked up by id rather than by text, since in C5 both say the same thing
    written = {g["_id"]: g for g in writes["mc_goals"]}
    # the one keeping the id keeps its history with it, and nothing is dropped
    assert written["g-shared"]["text"] == expected_owner
    assert written["g-shared"]["first_period"] == "2026Q2"
    assert drops["mc_goals"] == []


def test_a_task_under_a_copied_goal_stays_under_the_one_it_was_written_under():
    # Test that tasks follow when the two goals exchange ids.  A task written
    # under the copy points at the id the reader gave the copy, and after the
    # exchange that id belongs to the original.
    # Expect each task to end up under the goal it was written under.
    document = parsed(
        projects=[read_project(_id="pl-shock")],
        goals=[
            read(_id="g-shared", project="pl-shock", text="a brand new goal"),
            read(_id="g-minted", project="pl-shock", text="the original goal"),
        ],
        tasks=[
            read_task(_id="t-new", goal="g-shared", text="a task of the new goal"),
            read_task(_id="t-old", goal="g-minted", text="a task of the original"),
        ],
    )
    document["copied"] = [{"collection": "mc_goals", "id": "g-shared", "copy": "g-minted"}]
    writes, _ = changes(
        document,
        "pliu",
        existing(
            projects=[STORED_PROJECT], goals=[stored(_id="g-shared", project="pl-shock", text="the original goal")]
        ),
        today=TODAY,
    )
    goal_of = {g["_id"]: g["text"] for g in writes["mc_goals"]}
    task_goal = {t["text"]: goal_of[t["goal"]] for t in writes["mc_tasks"]}
    assert task_goal["a task of the original"] == "the original goal"
    assert task_goal["a task of the new goal"] == "a brand new goal"


@pytest.mark.parametrize(
    "first_week, second_week, expected_week",
    [
        # Test that a task copied into another week, id and all, is a task
        # rolled: the line under the later week is the task, moved, and the
        # other is the week it left and is not stored
        # C1: the new week written above the old, as a document writes its
        # weeks, expect the task under the new week and nothing else written
        (dt.date(2026, 9, 21), dt.date(2026, 9, 14), dt.date(2026, 9, 21)),
        # C2: pasted below the old week instead, expect the same
        (dt.date(2026, 9, 14), dt.date(2026, 9, 21), dt.date(2026, 9, 21)),
    ],
)
def test_a_task_copied_into_another_week_is_rolled_there(first_week, second_week, expected_week):
    document = parsed(
        projects=[read_project(_id="pl-shock")],
        goals=[read(_id="g-old", project="pl-shock")],
        tasks=[
            read_task(_id="t-old", goal="g-old", due_date=first_week),
            read_task(_id="t-minted", goal="g-old", due_date=second_week),
            # a piece written under the copy, pointing at the id the copy was given
            read_task(_id="t-piece", goal="g-old", parent="t-minted", text="a piece of it", due_date=second_week),
        ],
    )
    document["copied"] = [{"collection": "mc_tasks", "id": "t-old", "copy": "t-minted"}]
    stored_task = dict(STORED_TASK, due_date=dt.date(2026, 9, 14), first_due_date=dt.date(2026, 9, 14))
    writes, drops = changes(
        document,
        "pliu",
        existing(projects=[STORED_PROJECT], goals=[stored(_id="g-old", project="pl-shock")], tasks=[stored_task]),
        today=TODAY,
    )
    written = {t["_id"]: t for t in writes["mc_tasks"]}
    assert set(written) == {"t-old", "t-piece"}
    # the task moved and kept its history; the piece followed it
    assert written["t-old"]["due_date"] == expected_week
    assert written["t-old"]["first_due_date"] == dt.date(2026, 9, 14)
    assert written["t-piece"]["parent"] == "t-old"
    assert drops["mc_tasks"] == []
    copy = document["copied"][0]
    assert copy["sure"] and copy["rolled_to"] == expected_week


@pytest.mark.parametrize(
    "stored_status, expected_status, expected_week, expected_rolled_to",
    [
        # Test a task copied between its week and on deck, id and all.  On deck
        # is a week not chosen yet, so the copy is a roll whichever way round
        # the lines are written, and what was stored says which way it went
        # C1: a task in a week, copied on deck, expect it rolled on deck,
        # keeping the week it was last due in
        ("active", "on-deck", dt.date(2026, 9, 14), "on-deck"),
        # C2: a task on deck, copied into a week, expect it brought back into
        # that week
        ("on-deck", "active", dt.date(2026, 9, 21), dt.date(2026, 9, 21)),
    ],
)
def test_a_task_copied_between_a_week_and_on_deck_is_rolled(
    stored_status, expected_status, expected_week, expected_rolled_to
):
    document = parsed(
        projects=[read_project(_id="pl-shock")],
        goals=[read(_id="g-old", project="pl-shock")],
        tasks=[
            read_task(_id="t-old", goal="g-old", due_date=dt.date(2026, 9, 21)),
            # a piece written under the old line, copied on deck with it
            read_task(
                _id="t-piece", goal="g-old", parent="t-old", text="a piece of it", due_date=dt.date(2026, 9, 21)
            ),
            on_deck(_id="t-minted", text=STORED_TASK["text"]),
            on_deck(_id="t-piece-minted", parent="t-minted", text="a piece of it"),
        ],
    )
    document["copied"] = [
        {"collection": "mc_tasks", "id": "t-old", "copy": "t-minted"},
        {"collection": "mc_tasks", "id": "t-piece", "copy": "t-piece-minted"},
    ]
    stored_task = dict(
        STORED_TASK, status=stored_status, due_date=dt.date(2026, 9, 14), first_due_date=dt.date(2026, 9, 7)
    )
    stored_piece = dict(stored_task, _id="t-piece", parent="t-old", text="a piece of it")
    writes, drops = changes(
        document,
        "pliu",
        existing(
            projects=[STORED_PROJECT],
            goals=[stored(_id="g-old", project="pl-shock")],
            tasks=[stored_task, stored_piece],
        ),
        today=TODAY,
    )
    written = {t["_id"]: t for t in writes["mc_tasks"]}
    assert set(written) == {"t-old", "t-piece"}
    assert written["t-old"]["status"] == expected_status
    assert written["t-old"]["due_date"] == expected_week
    assert written["t-old"]["first_due_date"] == dt.date(2026, 9, 7)
    assert written["t-old"]["goal"] == "g-old"
    assert written["t-piece"]["parent"] == "t-old"
    assert drops["mc_tasks"] == []
    assert document["copied"][0]["rolled_to"] == expected_rolled_to


def test_a_line_that_lost_its_id_does_not_go_to_somebody_else():
    # Test that matching on text stays within this person's records.  Two
    # people's goals say the same thing all the time -- "introduce project to
    # the lead" is on hundreds of them -- so a line that has lost its id must
    # find its way home rather than into somebody else's work
    theirs = stored(_id="g-theirs", text="introduce project to the lead")
    mine = stored(_id="g-mine", text="introduce project to the lead")
    document = parsed(goals=[read(_id="a-minted-id", text="introduce project to the lead")])
    writes, _ = changes(
        document,
        "pliu",
        existing(goals=[mine]),
        today=TODAY,
        elsewhere={"mc_projects": {}, "mc_goals": {"g-theirs": theirs}, "mc_tasks": {}},
    )
    assert writes["mc_goals"][0]["_id"] == "g-mine"


def test_a_reference_follows_the_line_it_points_at():
    # Test a document typed by hand, where no line carries an id.  The reader
    # gives every line a new one and adopt then matches each to what is
    # already stored, so a goal saying which project it is of, and a task
    # saying which goal, are pointing at ids that turned out to be somebody
    # else's.  Left alone the goal and the task hang off nothing and vanish
    # from the next render.
    document = parsed(
        projects=[read_project()],
        goals=[read(_id="minted-g", project="minted-p")],
        tasks=[read_task()],
    )
    writes, drops = changes(
        document,
        "pliu",
        existing(
            projects=[STORED_PROJECT],
            goals=[stored(_id="g-old", project="pl-shock")],
            tasks=[STORED_TASK],
        ),
        today=TODAY,
    )
    assert written(writes, "mc_goals")["g-old"]["project"] == "pl-shock"
    assert written(writes, "mc_tasks")["t-old"]["goal"] == "g-old"
    assert drops == {"mc_projects": [], "mc_goals": [], "mc_tasks": []}


def test_a_sub_task_follows_the_task_it_hangs_off():
    # Test the same for a sub task, which says which task it is under rather
    # than which goal
    document = parsed(
        projects=[read_project()],
        goals=[read(_id="minted-g", project="minted-p")],
        tasks=[read_task(), read_task(_id="minted-sub", parent="minted-t", text="a sub task")],
    )
    writes, _ = changes(
        document,
        "pliu",
        existing(
            projects=[STORED_PROJECT],
            goals=[stored(_id="g-old", project="pl-shock")],
            tasks=[STORED_TASK, dict(STORED_TASK, _id="t-sub", parent="t-old", text="a sub task")],
        ),
        today=TODAY,
    )
    assert written(writes, "mc_tasks")["t-sub"]["parent"] == "t-old"


def test_an_archive_line_that_lost_its_id_still_shields_its_goal():
    # Test the line that cost Steven a goal.  An archive line carries an id,
    # and when that id goes the reader mints a new one, so the line protected
    # an id nobody had and the goal it was written for was dropped.  What the
    # line says protects it too
    document = parsed(projects=[read_project()], goals=[])
    document["mentioned"] = ["a-minted-id-nothing-has"]
    document["mentioned_text"] = ["a goal shown only in the archive"]
    stored_goals = [stored(_id="g-archived", text="a goal shown only in the archive")]
    _, drops = changes(document, "pliu", existing(projects=[STORED_PROJECT], goals=stored_goals), today=TODAY)
    assert drops["mc_goals"] == []


def test_a_goal_the_archive_does_not_show_is_still_dropped():
    # Test that the shielding is not a blanket: a goal in neither the sections
    # nor the archive is a goal somebody took out, and still goes
    document = parsed(projects=[read_project()], goals=[])
    document["mentioned"] = []
    document["mentioned_text"] = ["something else entirely"]
    stored_goals = [stored(_id="g-deleted", text="a goal somebody took out")]
    _, drops = changes(document, "pliu", existing(projects=[STORED_PROJECT], goals=stored_goals), today=TODAY)
    assert drops["mc_goals"] == ["g-deleted"]
