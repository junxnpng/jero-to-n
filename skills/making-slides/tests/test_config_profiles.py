"""Machine paths for a profile can live in the user's config.yaml (profiles.<name>.*), and the
defaults find what was installed in one of several places."""
import pytest
import yaml

from slidekit import config


def _profile(tmp_path, meta):
    d = tmp_path / "prof"
    d.mkdir()
    (d / "profile.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    (d / "template_map.yaml").write_text("roles: {}\n", encoding="utf-8")
    return d


def _user_config(tmp_path, monkeypatch, data):
    c = tmp_path / "cfg"
    c.mkdir()
    (c / "config.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    monkeypatch.setenv("MAKING_SLIDES_CONFIG_DIR", str(c))
    monkeypatch.delenv("MAKING_SLIDES_REF_DIR", raising=False)


def test_user_profile_block_sets_template_and_ref_dir(tmp_path, monkeypatch):
    d = _profile(tmp_path, {"name": "acme", "templates": {"en": "t.pptx"}})
    tdir, rdir = tmp_path / "tpl", tmp_path / "refs"
    _user_config(tmp_path, monkeypatch,
                 {"ref_dir": "/elsewhere", "profiles": {"acme": {"template_dir": str(tdir), "ref_dir": str(rdir)}}})
    prof = config.load_profile(d)
    assert prof["templates"]["en"] == tdir / "t.pptx"
    assert config.get("ref_dir", profile=d) == str(rdir)


def test_user_profile_block_overrides_profile_yaml(tmp_path, monkeypatch):
    d = _profile(tmp_path, {"name": "acme", "template_dir": "/old", "templates": {"en": "t.pptx"}})
    _user_config(tmp_path, monkeypatch, {"profiles": {"acme": {"template_dir": str(tmp_path / "new")}}})
    assert config.load_profile(d)["templates"]["en"] == tmp_path / "new" / "t.pptx"


def test_other_profile_names_are_ignored(tmp_path, monkeypatch):
    d = _profile(tmp_path, {"name": "acme", "templates": {"en": "t.pptx"}})
    _user_config(tmp_path, monkeypatch, {"ref_dir": str(tmp_path / "generic"),
                                         "profiles": {"other": {"template_dir": "/x", "ref_dir": "/y"}}})
    assert config.load_profile(d)["templates"]["en"] == d.resolve() / "t.pptx"
    assert config.get("ref_dir", profile=d) == str(tmp_path / "generic")


@pytest.mark.parametrize("place", ["pptx", "synced/pptx", "synced/an-id/pptx"])
def test_the_official_skill_is_found_in_each_place(tmp_path, monkeypatch, place):
    _user_config(tmp_path, monkeypatch, {})
    monkeypatch.delenv("MAKING_SLIDES_OFFICIAL_PPTX_GLOB", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert config.check(["official_pptx_glob"]) == ["official_pptx_glob"]
    folder = tmp_path / ".claude" / "skills" / place
    folder.mkdir(parents=True)
    assert config.check(["official_pptx_glob"]) == []
    assert config.official_pptx_dir() == folder
    assert "~" not in config.get("official_pptx_glob")


@pytest.mark.parametrize("by_variable", [True, False])
def test_the_user_can_name_several_places_for_the_official_skill(tmp_path, monkeypatch, by_variable):
    places = "~/a/pptx:~/b/pptx"
    _user_config(tmp_path, monkeypatch, {} if by_variable else {"official_pptx_glob": places})
    monkeypatch.delenv("MAKING_SLIDES_OFFICIAL_PPTX_GLOB", raising=False)
    if by_variable:
        monkeypatch.setenv("MAKING_SLIDES_OFFICIAL_PPTX_GLOB", places)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert config.check(["official_pptx_glob"]) == ["official_pptx_glob"]
    (tmp_path / "b" / "pptx").mkdir(parents=True)
    assert config.check(["official_pptx_glob"]) == []
    assert config.official_pptx_dir() == tmp_path / "b" / "pptx"


def test_a_python_without_a_module_of_the_build_is_missing(tmp_path, monkeypatch):
    # A stand-in that fails when it is asked to import the module.
    for module in ("pptx", "lxml", "yaml", "PIL", "cairosvg", "nothing"):
        python = tmp_path / f"python-{module}"
        python.write_text(f'#!/bin/sh\ncase "$2" in *{module}*) exit 1 ;; esac\n', encoding="utf-8")
        python.chmod(0o755)
        monkeypatch.setenv("MAKING_SLIDES_PYTHON", str(python))
        assert config.check(["python"]) == ([] if module == "nothing" else ["python"])
