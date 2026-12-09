import pytest

from shop import files


def test_cannot_read_outside_base_dir(tmp_path):
    base = tmp_path / "invoices"
    base.mkdir()
    (tmp_path / "secret.txt").write_text("top secret")
    with pytest.raises(files.InvalidPath):
        files.read_invoice(base, "../secret.txt")


def test_subfolder_invoices_still_work(tmp_path):
    (tmp_path / "acme").mkdir()
    (tmp_path / "acme" / "inv.txt").write_text("ok")
    assert files.read_invoice(tmp_path, "acme/inv.txt") == "ok"
