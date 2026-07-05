"""WATCH_DETAIL resolution and frame_cap mapping."""
from __future__ import annotations

import config


def test_default_detail_is_balanced(monkeypatch, tmp_path):
    monkeypatch.delenv("WATCH_DETAIL", raising=False)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    assert config.get_config()["detail"] == "balanced"


def test_env_overrides_detail(monkeypatch, tmp_path):
    monkeypatch.setenv("WATCH_DETAIL", "efficient")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    assert config.get_config()["detail"] == "efficient"


def test_invalid_detail_falls_back_to_default(monkeypatch, tmp_path):
    monkeypatch.setenv("WATCH_DETAIL", "bogus")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    assert config.get_config()["detail"] == "balanced"


def test_get_config_keys(monkeypatch, tmp_path):
    monkeypatch.delenv("WATCH_DETAIL", raising=False)
    monkeypatch.delenv("WATCH_SUB_LANGS", raising=False)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    cfg = config.get_config()
    assert set(cfg) == {"detail", "sub_langs", "config_file"}


def test_default_sub_langs_is_english(monkeypatch, tmp_path):
    monkeypatch.delenv("WATCH_SUB_LANGS", raising=False)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    assert config.get_config()["sub_langs"] == "en.*"


def test_env_overrides_sub_langs(monkeypatch, tmp_path):
    monkeypatch.setenv("WATCH_SUB_LANGS", "fr.*,en.*")
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "missing.env")
    assert config.get_config()["sub_langs"] == "fr.*,en.*"


def test_sanitize_sub_langs_strips_all_token():
    assert config.sanitize_sub_langs("all") == "en.*"
    assert config.sanitize_sub_langs("fr.*,all,en.*") == "fr.*,en.*"
    assert config.sanitize_sub_langs("  fr.* , en.* ") == "fr.*,en.*"
    assert config.sanitize_sub_langs("") == "en.*"
    assert config.sanitize_sub_langs(None) == "en.*"


def test_frame_cap_mapping():
    assert config.frame_cap("efficient") == 50
    assert config.frame_cap("balanced") == 100
    assert config.frame_cap("token-burner") is None
    assert config.frame_cap("transcript") is None
    assert config.frame_cap("anything-else") == 100
