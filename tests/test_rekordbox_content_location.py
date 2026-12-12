import shutil
import sqlite3
import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from djlib_doctor.cli_stage import _app_process_lines
from djlib_doctor.rekordbox_db_write import update_track_location_and_cues


def _make_content_db(path: Path, with_file_columns: bool = True) -> None:
    file_columns = ", FileType INTEGER, FileSize INTEGER" if with_file_columns else ""
    conn = sqlite3.connect(path)
    try:
        conn.executescript(
            f"""
            CREATE TABLE djmdContent(ID INTEGER PRIMARY KEY, FolderPath TEXT, FileNameL TEXT{file_columns});
            CREATE TABLE djmdCue(ID INTEGER PRIMARY KEY, ContentID INTEGER, InMsec INTEGER, OutMsec INTEGER);
            """
        )
        # Real Rekordbox 6/7 rows store the full file path in FolderPath.
        if with_file_columns:
            conn.execute("INSERT INTO djmdContent VALUES(1, '/Music/Old/Track One.m4a', 'Track One.m4a', 6, 1000)")
        else:
            conn.execute("INSERT INTO djmdContent VALUES(1, '/Music/Old/Track One.m4a', 'Track One.m4a')")
        conn.execute("INSERT INTO djmdCue VALUES(1, 1, 12345, -1)")
        conn.commit()
    finally:
        conn.close()


def _row(path: Path) -> tuple:
    conn = sqlite3.connect(path)
    try:
        return conn.execute("SELECT * FROM djmdContent WHERE ID = 1").fetchone()
    finally:
        conn.close()


class TrackLocationUpdateTests(unittest.TestCase):
    def test_folder_path_holds_the_full_file_path_like_rekordbox(self):
        with TemporaryDirectory() as tmpdir:
            db = Path(tmpdir) / "master.db"
            _make_content_db(db)
            target = Path("/Music/New/Track One.aiff")
            update_track_location_and_cues(db, "1", target, 0, "test", file_size=4242)
            row = _row(db)

        self.assertEqual(row[1], "/Music/New/Track One.aiff")
        self.assertEqual(row[2], "Track One.aiff")

    def test_file_type_and_size_follow_the_new_file(self):
        with TemporaryDirectory() as tmpdir:
            db = Path(tmpdir) / "master.db"
            _make_content_db(db)
            update_track_location_and_cues(db, "1", Path("/Music/New/Track One.aiff"), 0, "test", file_size=4242)
            row = _row(db)

        self.assertEqual(row[3], 12)
        self.assertEqual(row[4], 4242)

    def test_schema_without_file_columns_still_updates_location(self):
        with TemporaryDirectory() as tmpdir:
            db = Path(tmpdir) / "master.db"
            _make_content_db(db, with_file_columns=False)
            update_track_location_and_cues(db, "1", Path("/Music/New/Track One.wav"), 0, "test")
            row = _row(db)

        self.assertEqual(row[1:], ("/Music/New/Track One.wav", "Track One.wav"))


@unittest.skipUnless(shutil.which("pgrep"), "pgrep is required")
class AppProcessCheckTests(unittest.TestCase):
    def test_unrelated_process_mentioning_rekordbox_is_not_the_app(self):
        decoy = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "rekordbox-notes.txt"])
        try:
            time.sleep(0.3)
            lines = _app_process_lines("rekordbox|Rekordbox")
        finally:
            decoy.kill()
            decoy.wait()

        self.assertFalse([line for line in lines if line.split()[0] == str(decoy.pid)], lines)


if __name__ == "__main__":
    unittest.main()
