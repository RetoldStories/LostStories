"""verify_zip: a package must match its own report.tsv."""
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from cgls.contrib.contributions import PackageError, verify_zip

BODY = b"bundle bytes"


def report(*rows: tuple[str, str, str, int, str]) -> str:
    return "status\tarea\tpath\tsize\tsha256\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows)


GOOD = ("added", "dmm", "a_b", len(BODY), hashlib.sha256(BODY).hexdigest())


class VerifyZip(unittest.TestCase):
    def check(self, tsv: str | None, files: dict[str, bytes]) -> int:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "send-me.zip"
            with zipfile.ZipFile(path, "w") as archive:
                if tsv is not None:
                    archive.writestr("report.tsv", tsv)
                for name, body in files.items():
                    archive.writestr(name, body)
            with zipfile.ZipFile(path) as archive:
                return verify_zip(archive)

    def test_good_package_and_missing_rows(self) -> None:
        tsv = report(GOOD, ("missing", "dmm", "other", 5, "x"))
        self.assertEqual(self.check(tsv, {"game/dmm/a_b": BODY}), 1)

    def test_refused(self) -> None:
        cases = {
            "no report": (None, {"game/dmm/a_b": BODY}),
            "wrong checksum": (report(GOOD), {"game/dmm/a_b": b"bundle bytez"}),
            "wrong size": (report(GOOD), {"game/dmm/a_b": BODY + b"!"}),
            "file not in zip": (report(GOOD), {}),
            "file not in report": (report(GOOD), {"game/dmm/a_b": BODY, "game/dmm/extra": b"x"}),
        }
        for label, (tsv, files) in cases.items():
            with self.subTest(label), self.assertRaises(PackageError):
                self.check(tsv, files)


if __name__ == "__main__":
    unittest.main()
