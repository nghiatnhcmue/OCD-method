import csv
import hashlib

import settings as S


def check(folder, listing, name_col, ignore=()):
    rows = list(csv.DictReader((folder / listing).open()))
    listed = {r[name_col]: r for r in rows}
    files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {listing, *ignore}
    assert files == set(listed), sorted(files ^ set(listed))[:10]
    for name, r in listed.items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == r["sha256"], name


def test_sealed_data():
    check(S.DATA, "DANH_SACH_TEP.csv", "duong_dan")


def test_application_data():
    check(S.DATA_EXTRA / "applications", "checksums.csv", "path")
