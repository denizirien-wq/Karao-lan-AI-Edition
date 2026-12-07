import json

from karaoglan.ui import private_mode


def test_pin_roundtrip_and_wrong_pin(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert not private_mode.has_pin()
    private_mode.set_pin("4826")
    assert private_mode.has_pin()
    assert private_mode.verify_pin("4826")
    assert not private_mode.verify_pin("1111")
    data = json.loads((tmp_path / "HUNHAX" / "KaraoglanAI" / "private_mode.json").read_text())
    assert "4826" not in json.dumps(data)


def test_pin_requires_minimum_length(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    try:
        private_mode.set_pin("123")
    except ValueError:
        pass
    else:
        raise AssertionError("short PIN should be rejected")
