"""Tests for reading the mission control documents back in."""

import copy
import datetime as dt
import json
import os

import pytest

from regolith.database import connect
from regolith.fsclient import dump_yaml, load_yaml
from regolith.helpers.mcsynchelper import brief
from regolith.main import main
from regolith.mc import by_heading, target_date
from regolith.runcontrol import DEFAULT_RC, filter_databases, load_rcfile

DOCUMENT = """# Mission control — Pei Liu

## Projects

1. **a project**  ^mc-a-project
   with: ascopatz

## Goals — 2026Q3

- 1.1  a goal  ^mcg001

## By Mon 2026-09-07

- [ ] 1.1.1  a task  ^mct001
"""


@pytest.fixture
def mc_repo(tmp_path):
    """Build a database with one project, goal and task, and its
    document."""
    db = tmp_path / "db"
    db.mkdir()
    mcdir = tmp_path / "mission-control"
    mcdir.mkdir()
    dump_yaml(db / "people.yaml", {"pliu": {"_id": "pliu", "name": "Pei Liu"}})
    dump_yaml(
        db / "mc_projects.yaml",
        {"mc-a-project": {"_id": "mc-a-project", "name": "a project", "lead": "pliu", "status": "active"}},
    )
    dump_yaml(
        db / "mc_goals.yaml",
        {
            "mcg001": {
                "_id": "mcg001",
                "project": "mc-a-project",
                "period": "2026Q3",
                "first_period": "2026Q3",
                "text": "a goal",
                "status": "active",
            }
        },
    )
    dump_yaml(
        db / "mc_tasks.yaml",
        {
            "mct001": {
                "_id": "mct001",
                "goal": "mcg001",
                "due_date": "2026-09-07",
                "first_due_date": "2026-09-07",
                "text": "a task",
                "status": "active",
            }
        },
    )
    import json

    (tmp_path / "regolithrc.json").write_text(
        json.dumps(
            {
                "groupname": "ERGS",
                "default_user_id": "pliu",
                "mission_control_dir": str(mcdir),
                "databases": [
                    {
                        "name": "mc",
                        "url": str(tmp_path),
                        "public": False,
                        "path": "db",
                        "local": True,
                        "backend": "filesystem",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (mcdir / "pei.md").write_text(DOCUMENT, encoding="utf-8")
    os.chdir(tmp_path)
    yield tmp_path, mcdir


def stored(where, collection, _id):
    """Return one record straight from the collection."""
    rc = copy.copy(DEFAULT_RC)
    rc._update(load_rcfile("regolithrc.json"))
    filter_databases(rc)
    with connect(rc) as rc.client:
        return rc.client.get(collection, _id)


@pytest.mark.parametrize(
    "edit, collection, _id, field, expected",
    [
        # Test that what somebody writes in a document reaches the collection
        # C1: a task struck through, expect it finished even with an empty box
        (
            lambda t: t.replace("a task  ^mct001", "~~a task~~  ^mct001"),
            "mc_tasks",
            "mct001",
            "status",
            "finished",
        ),
        # C2: a task ticked, expect it finished
        (lambda t: t.replace("- [ ] 1.1.1", "- [x] 1.1.1"), "mc_tasks", "mct001", "status", "finished"),
        # C3: a goal moved to the wishlist with its task moved on deck, since
        # a week has no goal 1.1 to number the task against any more, expect
        # the goal held
        (
            lambda t: t.replace(
                "## Goals — 2026Q3\n\n- 1.1  a goal  ^mcg001\n\n## By Mon 2026-09-07\n\n",
                "## Goals — 2026Q3\n\n## Wishlist goals\n\n- 1.1  a goal  ^mcg001\n\n## On-deck tasks\n\n",
            ),
            "mc_goals",
            "mcg001",
            "status",
            "wishlist",
        ),
        # C4: a task cut from its week and pasted on deck, number and all,
        # expect it on deck and still of its goal
        (
            lambda t: t.replace(
                "## By Mon 2026-09-07\n\n- [ ] 1.1.1  a task  ^mct001\n",
                "## By Mon 2026-09-07\n\n## On-deck tasks\n\n- [ ] 1.1.1  a task  ^mct001\n",
            ),
            "mc_tasks",
            "mct001",
            "status",
            "on-deck",
        ),
        # C4: the wording changed, expect the new wording
        (
            lambda t: t.replace("a goal  ^mcg001", "a better goal  ^mcg001"),
            "mc_goals",
            "mcg001",
            "text",
            "a better goal",
        ),
        # C5: somebody added to the project, expect them on it
        (
            lambda t: t.replace("with: ascopatz", "with: ascopatz, afriend"),
            "mc_projects",
            "mc-a-project",
            "collaborators",
            ["ascopatz", "afriend"],
        ),
    ],
)
def test_an_edit_reaches_the_collection(edit, collection, _id, field, expected, mc_repo):
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(edit(path.read_text(encoding="utf-8")), encoding="utf-8")
    main(["helper", "u-mcsync"])
    assert stored(mc_repo, collection, _id)[field] == expected


def test_a_line_taken_out_is_dropped(mc_repo):
    # Test that removing a line marks its record rather than deleting it, so
    # nothing is lost to a slip of the keyboard
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("- [ ] 1.1.1  a task  ^mct001\n", ""), encoding="utf-8"
    )
    main(["helper", "u-mcsync", "--force"])
    assert stored(mc_repo, "mc_tasks", "mct001")["status"] == "dropped"


def test_a_document_that_lost_most_of_itself_is_left_alone(mc_repo, capsys):
    # Test the guard against damage: a document missing most of what it held
    # is more likely broken than edited, so nothing is written from it.  It
    # still says what a mission control document says, so this is the guard
    # that --force is for
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    kept = path.read_text(encoding="utf-8").split("## Goals")[0]
    path.write_text(kept, encoding="utf-8")
    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert "more like damage than editing" in said
    # what is at stake is named, not just counted
    assert "mct001  a task" in said
    assert stored(mc_repo, "mc_tasks", "mct001")["status"] == "active"


def test_a_document_that_stopped_being_one_is_left_alone_even_forced(mc_repo, capsys):
    # Test the file Simon lost his work to.  An editor saved his document as
    # plain text, so its headings and bullets went, and every line in it
    # became unreadable at once.  That is not somebody deleting their work,
    # and --force must not treat it as though it were: there is nothing in the
    # document to apply
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    stripped = (
        path.read_text(encoding="utf-8").replace("#", "").replace("- ", "").replace("[ ]", "").replace("**", "")
    )
    path.write_text(stripped, encoding="utf-8")
    main(["helper", "u-mcsync", "--force"])
    said = capsys.readouterr().out
    assert "nothing in it that a mission control document has" in said
    assert "with or without --force" in said
    for collection, _id in [("mc_projects", "mc-a-project"), ("mc_goals", "mcg001"), ("mc_tasks", "mct001")]:
        assert stored(mc_repo, collection, _id)["status"] != "dropped"


def test_a_document_that_cannot_be_read_is_skipped_whole(mc_repo, capsys):
    # Test that one bad document leaves the collections alone rather than
    # applying the half of it that made sense
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8") + "- [ ] 9.9.9  a task under nothing  ^mct999\n", encoding="utf-8"
    )
    main(["helper", "u-mcsync"])
    out = capsys.readouterr().out
    assert "was not read" in out and "there is no goal 9.9" in out
    assert stored(mc_repo, "mc_tasks", "mct999") is None


def test_a_document_that_brings_the_sync_down_does_not_lose_the_others(mc_repo, capsys, mocker):
    # Test a document the sync falls over on, through a fault in regolith
    # rather than in the document.  The collections are written once every
    # document is read, so expect the fault reported against that document
    # and what the other documents said still written, rather than every
    # document lost with each already reported as written
    repo, mcdir = mc_repo
    dump_yaml(
        repo / "db" / "people.yaml",
        {"pliu": {"_id": "pliu", "name": "Pei Liu"}, "awu": {"_id": "awu", "name": "Ann Wu"}},
    )
    (mcdir / "ann.md").write_text(
        "# Mission control — Ann Wu\n\n## Projects\n\n1. **a new project**\n", encoding="utf-8"
    )
    from regolith.helpers.mcsynchelper import MCSyncHelper

    read_one = MCSyncHelper.read_one

    def falls_over_on_pei(self, path, person):
        if path.name == "pei.md":
            raise RuntimeError("a fault in regolith")
        return read_one(self, path, person)

    mocker.patch.object(MCSyncHelper, "read_one", falls_over_on_pei)
    main(["helper", "u-mcsync"])
    out = capsys.readouterr().out
    assert "pei.md could not be read, so nothing was written from it: RuntimeError: a fault in regolith" in out
    assert "ann.md: wrote 1, 1 of them new" in out
    projects = load_yaml(repo / "db" / "mc_projects.yaml")
    assert any(p.get("name") == "a new project" for p in projects.values())


def test_a_dry_run_says_what_it_would_do_and_does_nothing(mc_repo, capsys):
    # Test that the run which changes nothing still reports what it found
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("a task  ^mct001", "~~a task~~  ^mct001"), encoding="utf-8"
    )
    main(["helper", "u-mcsync", "--dry-run"])
    assert "would write" in capsys.readouterr().out
    assert stored(mc_repo, "mc_tasks", "mct001")["status"] == "active"


def test_a_document_that_says_nothing_new_changes_nothing(mc_repo):
    # Test that reading a document straight after rendering it is a no-op,
    # which is what makes syncing on every read safe
    before = stored(mc_repo, "mc_goals", "mcg001")
    main(["helper", "u-mcsync"])
    assert stored(mc_repo, "mc_goals", "mcg001") == before


def test_what_was_dropped_is_not_dropped_again(mc_repo, capsys):
    # Test that a deletion settles.  What was dropped is no longer in the
    # document, so counting it again would have every later sync report a
    # deletion nobody made, and enough of them would read as a damaged file
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("- [ ] 1.1.1  a task  ^mct001\n", ""), encoding="utf-8"
    )
    main(["helper", "u-mcsync"])
    capsys.readouterr()
    main(["helper", "u-mcsync"])
    assert "dropped 0" in capsys.readouterr().out
    assert stored(mc_repo, "mc_tasks", "mct001")["status"] == "dropped"


def test_a_project_typed_in_is_stored_under_a_readable_id(mc_repo):
    # Test that a project somebody types into their document gets the same
    # readable id the adder helper gives one, since a project id is what names
    # it in a lister and in whatever refers to it later
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "1. **a project**  ^mc-a-project",
            "1. **a project**  ^mc-a-project\n\n2. **A Second Project**",
        ),
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    assert stored(mc_repo, "mc_projects", "pl-a-second-project")["name"] == "A Second Project"


def test_a_document_is_read_even_when_the_collections_hold_nothing_of_its_own(mc_repo):
    # Test that a document is read on its own account.  Somebody whose project
    # has gone from the collections still has the document that describes it,
    # and that document is how they put it back, so working out which
    # documents to read from the collections would pass over the one that
    # matters most
    tmp_path, mcdir = mc_repo
    dump_yaml(tmp_path / "db" / "mc_projects.yaml", {})
    main(["helper", "u-mcsync"])
    assert stored(mc_repo, "mc_projects", "mc-a-project")["name"] == "a project"


def test_somebody_with_work_and_no_document_is_named(mc_repo, capsys):
    # Test the gap Simon fell into.  A sync reads documents and does not write
    # them, so a student whose first project has just been stored has nothing
    # on disk and the sync passed over them without a word.  Making a blank
    # file by hand and syncing that is the wrong way round: the guard sees
    # everything they have as deleted
    tmp_path, mcdir = mc_repo
    dump_yaml(
        tmp_path / "db" / "people.yaml",
        {
            "pliu": {"_id": "pliu", "name": "Pei Liu", "active": True},
            "ayang": {"_id": "ayang", "name": "Andrew Yang", "active": True},
            "gone": {"_id": "gone", "name": "Has Left", "active": False},
        },
    )
    projects = load_yaml(tmp_path / "db" / "mc_projects.yaml")
    projects["ay-a-project"] = {
        "_id": "ay-a-project",
        "name": "a project of andrew's",
        "lead": "ayang",
        "status": "active",
    }
    projects["gone-a-project"] = {
        "_id": "gone-a-project",
        "name": "a project of somebody who left",
        "lead": "gone",
        "status": "active",
    }
    dump_yaml(tmp_path / "db" / "mc_projects.yaml", projects)

    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert "ayang has work stored and no document" in said
    assert "andrew.md is not there" in said
    assert "build mission-control" in said
    # somebody who has left gets no document either, and is not worth saying so
    assert "gone has work stored" not in said


@pytest.mark.parametrize(
    "copied_line, expected_said, expected_written",
    [
        # Test what somebody running the sync is told when they have copied a
        # line and left the id on it, and whether anything is written.
        # C1: a copy of the goal with new words, so the original is the one
        # still saying what is stored, expect the sync to say which kept the id
        # and which is new, to write both, and to leave the original's words
        (
            "- 1.2  a new goal copied from it  ^mcg001",
            "keeps it, being what was stored under it",
            {"mcg001": "a goal", "new": "a new goal copied from it"},
        ),
        # C2: the original reworded as well, so neither says what is stored,
        # expect the sync to say it cannot tell them apart, to name the id to
        # take off the new line, and to write nothing from the document
        (
            "- 1.2  a new goal copied from it  ^mcg001",
            "there is no telling",
            None,
        ),
    ],
)
def test_a_copied_line_is_settled_or_refused(copied_line, expected_said, expected_written, mc_repo, capsys):
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    original = "- 1.1  a goal  ^mcg001"
    if expected_written is None:
        # reword the original too, so that neither line says what is stored
        document = path.read_text(encoding="utf-8").replace(
            original, "- 1.1  a goal, reworded  ^mcg001\n" + copied_line
        )
    else:
        document = path.read_text(encoding="utf-8").replace(original, original + "\n" + copied_line)
    path.write_text(document, encoding="utf-8")

    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert expected_said in said

    goals = {g["text"]: g["_id"] for g in load_yaml(mc_repo[0] / "db" / "mc_goals.yaml").values()}
    if expected_written is None:
        assert "Take ^mcg001 off the line that is new" in said
        assert "a new goal copied from it" not in goals
        assert goals["a goal"] == "mcg001"
    else:
        assert goals["a goal"] == "mcg001"
        assert "a new goal copied from it" in goals
        assert goals["a new goal copied from it"] != "mcg001"


@pytest.mark.parametrize(
    "text, expected_brief",
    [
        # C1: a line longer than the width, expect it cut at the last space before the width and ended with ...
        (
            "have the app save the name/email in a config files in ~ so the respondent only has to enter that",
            "have the app save the name/email in a...",
        ),
        # C2: a line within the width, expect it whole
        ("a task", "a task"),
        # C3: a line exactly the width, expect it whole
        ("x" * 40, "x" * 40),
        # C4: a line with no space before the width, expect it cut at the width
        ("x" * 50, "x" * 40 + "..."),
    ],
)
def test_brief_quotes_the_start_of_a_line(text, expected_brief):
    # Test the quote the sync names a line by.  Expect a long line cut at a
    # word and a short one left alone
    assert brief(text) == expected_brief


def test_a_task_copied_into_the_coming_week_is_rolled(mc_repo, capsys):
    # Test the roll somebody does by hand: copy the task's line into the coming
    # week and leave the old one, id and all.  Expect the task to move to the
    # new week keeping its history, the sync to say so, and the next build to
    # take the old line out rather than refuse the document.
    repo, mcdir = mc_repo
    path = mcdir / "pei.md"
    old_week = "## By Mon 2026-09-07"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            old_week, f"## By Mon 2026-09-14\n\n- [ ] 1.1.1  a task  ^mct001\n\n{old_week}"
        ),
        encoding="utf-8",
    )

    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert 'pei.md: "a task" rolled' in said
    assert "Take ^mct001 off" not in said
    tasks = load_yaml(repo / "db" / "mc_tasks.yaml")
    assert list(tasks) == ["mct001"]
    assert str(tasks["mct001"]["due_date"]) == "2026-09-14"
    assert str(tasks["mct001"]["first_due_date"]) == "2026-09-07"

    main(["build", "mission-control"])
    built = path.read_text(encoding="utf-8")
    assert built.count("a task  ^mct001") == 1
    assert old_week not in built


def test_a_task_copied_on_deck_is_rolled_there(mc_repo, capsys):
    # Test holding a task by copying its line on deck and leaving the old one,
    # as a task is rolled into the coming week.  Expect the task on deck
    # keeping its history, the sync to say it rolled, and the next build to
    # take the line out of its week rather than refuse the document.
    repo, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n## On-deck tasks\n\n- [ ] 1.1.1  a task  ^mct001\n", encoding="utf-8"
    )

    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert 'pei.md: "a task" rolled on deck' in said
    tasks = load_yaml(repo / "db" / "mc_tasks.yaml")
    assert list(tasks) == ["mct001"]
    assert tasks["mct001"]["status"] == "on-deck"
    assert str(tasks["mct001"]["first_due_date"]) == "2026-09-07"

    main(["build", "mission-control"])
    built = path.read_text(encoding="utf-8")
    assert built.count("a task  ^mct001") == 1
    assert built.index("## On-deck tasks") < built.index("a task  ^mct001")


def ask_for_a_todo(tmp_path, mcdir, task_text):
    """Give the task the words, and the people a todo can be made
    for."""
    dump_yaml(tmp_path / "db" / "todos.yaml", {"pliu": {"_id": "pliu"}, "sbillinge": {"_id": "sbillinge"}})
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("a task  ^mct001", f"{task_text}  ^mct001"), encoding="utf-8"
    )


def test_a_person_in_braces_is_given_a_todo(mc_repo, capsys):
    # Test a todo asked for in a task.  Expect the person in braces to be given
    # the sentence before them, assigned by whoever's document it is and due
    # by the date the task is, and the task to say so
    tmp_path, mcdir = mc_repo
    ask_for_a_todo(tmp_path, mcdir, "a task. Send Pei the data {sbillinge}")
    main(["helper", "u-mcsync"])
    assert 'made a todo for sbillinge, due 2026-09-07: "Send Pei the data"' in capsys.readouterr().out
    [todo] = load_yaml(tmp_path / "db" / "todos.yaml")["sbillinge"]["todos"]
    expected_todo = {
        "description": "Send Pei the data",
        "due_date": dt.date(2026, 9, 7),
        "deadline": False,
        "duration": 30.0,
        "importance": 2,
        "status": "started",
        "assigned_by": "pliu",
        "running_index": 1,
    }
    assert {key: todo[key] for key in expected_todo} == expected_todo
    task = stored(mc_repo, "mc_tasks", "mct001")
    assert task["text"] == "a task. Send Pei the data {sbillinge}"
    assert task["todos"] == [{"assigned_to": "sbillinge", "uuid": todo["uuid"]}]


@pytest.mark.parametrize(
    "task_text, expected_descriptions",
    [
        # Test that a task asks once for each time it names somebody, however
        # often it is read
        # C1: named once, expect one todo
        ("Send Pei the data {sbillinge}", ["Send Pei the data"]),
        # C2: named twice, expect two, numbered one after the other
        ("Get the data {sbillinge}. Send Pei the plot {sbillinge}", ["Get the data", "Send Pei the plot"]),
    ],
)
def test_a_person_in_braces_is_given_a_todo_once(task_text, expected_descriptions, mc_repo):
    tmp_path, mcdir = mc_repo
    ask_for_a_todo(tmp_path, mcdir, task_text)
    main(["helper", "u-mcsync"])
    main(["helper", "u-mcsync"])
    main(["build", "mission-control"])
    main(["helper", "u-mcsync"])
    todos = load_yaml(tmp_path / "db" / "todos.yaml")["sbillinge"]["todos"]
    assert [todo["description"] for todo in todos] == expected_descriptions
    assert [todo["running_index"] for todo in todos] == list(range(1, len(expected_descriptions) + 1))


def test_a_task_reworded_does_not_ask_again(mc_repo):
    # Test a task reworded after it has made a todo, expect no second todo
    tmp_path, mcdir = mc_repo
    ask_for_a_todo(tmp_path, mcdir, "Send Pei the data {sbillinge}")
    main(["helper", "u-mcsync"])
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("Send Pei the data", "Send Pei all the data"), encoding="utf-8"
    )
    main(["helper", "u-mcsync"])
    assert len(load_yaml(tmp_path / "db" / "todos.yaml")["sbillinge"]["todos"]) == 1


@pytest.mark.parametrize(
    "args, task_text, expected_said",
    [
        # Test the todos that are not made
        # C1: a dry run, expect it to say what it would make
        (
            ["--dry-run"],
            "Send Pei the data {sbillinge}",
            'would make a todo for sbillinge, due 2026-09-07: "Send Pei the data"',
        ),
        # C2: somebody with no todos, expect it to say so and how to fix it
        (
            [],
            "Send Pei the data {nobody}",
            "Check the id in the braces, or add nobody to the todos in mc.",
        ),
    ],
)
def test_a_todo_that_cannot_be_made_is_not(args, task_text, expected_said, mc_repo, capsys):
    tmp_path, mcdir = mc_repo
    ask_for_a_todo(tmp_path, mcdir, task_text)
    main(["helper", "u-mcsync", *args])
    assert expected_said in capsys.readouterr().out
    assert "todos" not in load_yaml(tmp_path / "db" / "todos.yaml")["sbillinge"]
    assert "todos" not in stored(mc_repo, "mc_tasks", "mct001")


@pytest.mark.parametrize(
    "edited_line, expected_after",
    [
        # Test that a build never writes over an edit the sync has not read,
        # whatever kind it is.  Simon deleted lines, the sync refused the
        # document, and the build put the lines back.
        # C1: a box ticked, which changes no words, expect the build to refuse
        # until the sync has read it, and the tick to come through the build
        # after that as a finished task
        ("- [x] 1.1.1  a task  ^mct001", "- [x] 1.1.1  ~~a task~~  ^mct001"),
        # C2: the number taken off the task, which changes no words and leaves
        # a task under no goal that the sync refuses, expect the build to
        # refuse as well and the file to stay exactly as edited
        ("- [ ] a task  ^mct001", None),
    ],
)
def test_a_build_waits_for_the_sync_to_read_an_edit(edited_line, expected_after, mc_repo, capsys):
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    # read and written once, so the build knows the document as it stands
    main(["helper", "u-mcsync"])
    main(["build", "mission-control"])
    capsys.readouterr()
    edited = path.read_text(encoding="utf-8").replace("- [ ] 1.1.1  a task  ^mct001", edited_line)
    path.write_text(edited, encoding="utf-8")

    main(["build", "mission-control"])
    assert path.read_text(encoding="utf-8") == edited
    assert "edited since it was last read" in capsys.readouterr().out

    main(["helper", "u-mcsync"])
    main(["build", "mission-control"])
    if expected_after is None:
        assert path.read_text(encoding="utf-8") == edited
    else:
        assert expected_after in path.read_text(encoding="utf-8")


def test_a_document_named_for_nobody_says_so(mc_repo, capsys):
    # Test that a file nobody is named by is reported rather than passed over
    # in silence, since a document that is never read looks exactly like one
    # that had nothing to say
    _, mcdir = mc_repo
    (mcdir / "whoever.md").write_text("# Mission control — Whoever\n", encoding="utf-8")
    main(["helper", "u-mcsync"])
    assert "whoever.md is not named for anybody" in capsys.readouterr().out


def test_a_project_nobody_leads_is_named_na(mc_repo):
    # Test that a project typed into the unassigned document is named na, so
    # that it reads as nobody's until somebody picks it up, and does not clash
    # with a project of the same name that somebody leads
    _, mcdir = mc_repo
    (mcdir / "unassigned.md").write_text(
        "# Mission control — unassigned\n\n## Projects\n\n1. **Software maintenance**\n",
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    assert stored(mc_repo, "mc_projects", "na-software-maintenance")["status"] == "proposed"


def test_the_sync_says_how_many_lines_were_new(mc_repo, capsys):
    # Test that a sync says what it did in terms somebody typing can check.
    # "wrote 3" says nothing about whether the lines just typed were among
    # them, which is the one thing worth knowing after typing into a document
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "- 1.1  a goal  ^mcg001", "- 1.1  a goal  ^mcg001\n- 1.2  a new goal"
        ),
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    assert "1 of them new" in capsys.readouterr().out


def test_a_record_is_written_where_it_is_already_stored(mc_repo):
    # Test that a sync writes a record back to the database holding it rather
    # than to whichever database is listed first, which would leave a second
    # copy shadowing the real one
    tmp_path, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(path.read_text(encoding="utf-8").replace("a goal", "a goal, reworded"), encoding="utf-8")
    main(["helper", "u-mcsync"])
    stored_in_db = (tmp_path / "db" / "mc_goals.yaml").read_text(encoding="utf-8")
    assert "a goal, reworded" in stored_in_db


def test_a_record_in_two_databases_is_written_where_a_read_shows_it(mc_repo, capsys):
    # Test the order the sync writes in against the order a chained read
    # resolves in.  A field comes from the last database holding the record,
    # so that is where an edit has to go: written to the first, the build
    # renders the copy the sync never touched and the document snaps back to
    # what it said before, which is how Simon's edits kept vanishing
    tmp_path, mcdir = mc_repo
    second = tmp_path / "db2"
    second.mkdir()
    dump_yaml(second / "mc_goals.yaml", load_yaml(tmp_path / "db" / "mc_goals.yaml"))
    rc = json.loads((tmp_path / "regolithrc.json").read_text(encoding="utf-8"))
    rc["databases"].append({**rc["databases"][0], "name": "mc2", "path": "db2"})
    (tmp_path / "regolithrc.json").write_text(json.dumps(rc), encoding="utf-8")
    path = mcdir / "pei.md"
    path.write_text(path.read_text(encoding="utf-8").replace("a goal", "a goal, reworded"), encoding="utf-8")

    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert "mcg001 is stored in both mc and mc2" in said
    assert "a goal, reworded" in (second / "mc_goals.yaml").read_text(encoding="utf-8")
    assert "a goal, reworded" not in (tmp_path / "db" / "mc_goals.yaml").read_text(encoding="utf-8")
    main(["build", "mission-control"])
    assert "a goal, reworded" in path.read_text(encoding="utf-8")


def test_a_held_thing_of_no_project_is_not_dropped_on_the_next_sync(mc_repo):
    # Test that an idea of no project survives being read twice.  It is not
    # reached through a project, so a sync that looked for it that way would
    # find it missing and drop what somebody had just written down
    _, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n## Wishlist goals\n\n- an idea nobody has taken on\n",
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    rc = copy.copy(DEFAULT_RC)
    rc._update(load_rcfile("regolithrc.json"))
    filter_databases(rc)
    with connect(rc) as rc.client:
        idea = next(g for g in rc.client.all_documents("mc_goals") if g["text"] == "an idea nobody has taken on")
    assert idea["project"] == "tbd"
    assert idea["lead"] == "pliu"
    assert idea["status"] == "wishlist"

    main(["helper", "u-mcsync"])
    assert stored(mc_repo, "mc_goals", idea["_id"])["status"] == "wishlist"


def test_a_task_pasted_down_and_back_up_keeps_its_record(mc_repo):
    # Test the round trip a task makes through on deck.  Pasted down with its
    # number and id, it keeps its goal and its history; built, it is written
    # on deck; pasted back into a week, it is the same task due that week
    repo, mcdir = mc_repo
    path = mcdir / "pei.md"
    week = "## By Mon 2026-09-07\n\n- [ ] 1.1.1  a task  ^mct001\n"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            week, "## By Mon 2026-09-07\n\n## On-deck tasks\n\n- [ ] 1.1.1  a task  ^mct001\n"
        ),
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    task = stored(mc_repo, "mc_tasks", "mct001")
    assert task["status"] == "on-deck"
    assert task["goal"] == "mcg001"
    assert str(task["first_due_date"]) == "2026-09-07"

    main(["build", "mission-control"])
    built = path.read_text(encoding="utf-8")
    assert "## On-deck tasks\n\n- [ ] 1.1.1  a task  ^mct001" in built

    this_week = f"## {by_heading(target_date(dt.date.today()))}\n"
    assert this_week in built
    path.write_text(
        built.replace("## On-deck tasks\n\n- [ ] 1.1.1  a task  ^mct001\n", "## On-deck tasks\n").replace(
            this_week, this_week + "\n- [ ] 1.1.1  a task  ^mct001\n"
        ),
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    task = stored(mc_repo, "mc_tasks", "mct001")
    assert task["status"] == "active"
    assert task["due_date"] == target_date(dt.date.today())
    assert str(task["first_due_date"]) == "2026-09-07"


def test_a_task_typed_on_deck_is_of_no_goal_yet(mc_repo):
    # Test a task typed straight on deck, which says nothing about its goal.
    # Expect it stored as of no goal, as whose it is, and due the week it was
    # read, until somebody moves it up and numbers it
    repo, mcdir = mc_repo
    path = mcdir / "pei.md"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n## On-deck tasks\n\n- [ ] something to pick up  ^mct777\n",
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    task = stored(mc_repo, "mc_tasks", "mct777")
    assert task["goal"] == "tbd"
    assert task["lead"] == "pliu"
    assert task["status"] == "on-deck"
    main(["build", "mission-control"])
    assert "- [ ] something to pick up  ^mct777" in path.read_text(encoding="utf-8")


def test_a_finished_project_keeps_its_goals_though_the_document_drops_them(mc_repo, capsys):
    # Test the archive rule from the sync's side.  A project that is finished
    # is one line in the archive and its goals are not written at all, so the
    # sync must not read their absence as somebody deleting them
    tmp_path, mcdir = mc_repo
    projects = load_yaml(tmp_path / "db" / "mc_projects.yaml")
    projects["mc-a-project"].update({"status": "finished", "end_date": "2026-09-01"})
    dump_yaml(tmp_path / "db" / "mc_projects.yaml", projects)
    (mcdir / "pei.md").write_text(
        "# Mission control — Pei Liu\n\n## Projects\n\n## Archive\n\n"
        "- ~~a project~~  (finished 2026-09-01)  ^mc-a-project\n",
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert "more like damage than editing" not in said
    assert stored(mc_repo, "mc_goals", "mcg001")["status"] != "dropped"
    assert stored(mc_repo, "mc_tasks", "mct001")["status"] != "dropped"


def test_a_project_the_document_leaves_out_is_not_read_as_deleted(mc_repo, capsys):
    # Test the two halves of the round trip against each other.  A build
    # leaves a project finished long ago out of the document; a sync reading
    # that document must not take the missing lines for lines somebody
    # deleted.  Estefania's document held 5 of her 34 things for this reason,
    # and the sync called it damage and refused
    tmp_path, mcdir = mc_repo
    dump_yaml(
        tmp_path / "db" / "mc_projects.yaml",
        {
            "mc-a-project": {"_id": "mc-a-project", "name": "a project", "lead": "pliu", "status": "active"},
            "mc-an-old-one": {
                "_id": "mc-an-old-one",
                "name": "a project finished long ago",
                "lead": "pliu",
                "status": "finished",
                "end_date": "2020-06-30",
            },
        },
    )
    dump_yaml(
        tmp_path / "db" / "mc_goals.yaml",
        {
            "mcg001": {
                "_id": "mcg001",
                "project": "mc-a-project",
                "period": "2026Q3",
                "first_period": "2026Q3",
                "text": "a goal",
                "status": "active",
            },
            "mcg002": {
                "_id": "mcg002",
                "project": "mc-an-old-one",
                "period": "2020summer",
                "first_period": "2020summer",
                "text": "a goal of the old project",
                "status": "finished",
            },
        },
    )
    main(["helper", "u-mcsync"])
    said = capsys.readouterr().out
    assert "more like damage than editing" not in said
    # the old project and its goal are neither written nor dropped: the
    # document says nothing about them either way
    assert stored(mc_repo, "mc_projects", "mc-an-old-one")["status"] == "finished"
    assert stored(mc_repo, "mc_goals", "mcg002")["status"] == "finished"


def test_a_document_that_has_not_caught_up_does_not_remake_what_moved(mc_repo):
    # Test the sync end to end after a project's lead was changed in the
    # collections.  unassigned.md still lists it until the next build, and
    # reading that document must not rebuild the project out of the one line
    # it has: its status, the day it began and the grant paying for it are
    # nowhere in the document
    tmp_path, mcdir = mc_repo
    projects = load_yaml(tmp_path / "db" / "mc_projects.yaml")
    projects["mc-a-project"].update({"lead": "ayang", "begin_date": "2024-01-15", "grants": ["dmref15"]})
    dump_yaml(tmp_path / "db" / "mc_projects.yaml", projects)
    # the document it used to be in, written before the lead was changed
    (mcdir / "unassigned.md").write_text(
        "# Mission control — unassigned\n\n## Projects\n\n1. **a project**  ^mc-a-project\n",
        encoding="utf-8",
    )
    main(["helper", "u-mcsync"])
    project = stored(mc_repo, "mc_projects", "mc-a-project")
    assert project["begin_date"] == "2024-01-15"
    assert project["grants"] == ["dmref15"]
    assert project["status"] == "active"
