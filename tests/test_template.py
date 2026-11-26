from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "pr-review.yml"
README = ROOT / "README.md"


def load() -> dict:
    return yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))


def triggers(wf: dict) -> dict:
    # PyYAML le a chave `on` como True
    return wf[True] if True in wf else wf["on"]


def job() -> dict:
    return load()["jobs"]["review"]


def test_template_triggers():
    pr = triggers(load())["pull_request"]
    assert pr["types"] == ["opened", "synchronize", "reopened", "ready_for_review"]


def test_template_triggers_only_pull_request():
    # o guard `draft != true` do review.yml deixa passar eventos que nao sao de PR
    assert set(triggers(load()).keys()) == {"pull_request"}


def test_template_permissions():
    assert load()["permissions"] == {
        "contents": "read",
        "pull-requests": "write",
        "id-token": "write",
    }


def test_template_calls_central():
    j = job()
    assert j["uses"].endswith("/pr-reviewer/.github/workflows/review.yml@main")
    assert j["secrets"] == "inherit"


def test_template_skips_forks():
    assert job()["if"] == (
        "github.event.pull_request.head.repo.full_name == github.repository"
        " && github.actor != 'dependabot[bot]'"
    )


def test_readme_sections():
    text = README.read_text(encoding="utf-8")
    for s in ["Plugar um repo novo", "Autenticação", "Regras por projeto", "Forks"]:
        assert s in text, s


def test_readme_mentions_dependabot_and_security():
    text = README.read_text(encoding="utf-8")
    assert "dependabot" in text.lower()
    assert "## Segurança" in text
