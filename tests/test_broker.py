import os
import tempfile
from pathlib import Path

from regolith.broker import load_db

TMPDIR = tempfile.gettempdir()


def test_round_trip(make_db, tmpdir):
    repo = make_db
    os.chdir(repo)
    (Path(tmpdir) / "myfile.tex").touch()
    db = load_db()
    db.add_file(db["projects"]["Cyclus"], "myfile", os.path.join(tmpdir, "myfile.tex"))
    ret = db.get_file_path(db["projects"]["Cyclus"], "myfile")
    assert ret == os.path.join(repo, "myfile.tex")
