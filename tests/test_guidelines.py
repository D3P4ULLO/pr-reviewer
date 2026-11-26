import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "guidelines" / "base.md"


def read_base() -> str:
    return BASE.read_text(encoding="utf-8")


def test_base_has_all_labels():
    text = read_base()
    for label in ["🔴 bug", "🟡 melhoria", "🔒 segurança", "🧪 falta teste", "💭 sugestão"]:
        assert label in text


def test_base_has_summary_sections():
    text = read_base()
    sections = ["Descrição × diff", "Task", "Solidez", "Veredito"]
    positions = []
    for s in sections:
        assert f"**{s}**" in text, s
        positions.append(text.index(f"**{s}**"))
    assert positions == sorted(positions)


def test_base_declares_pr_untrusted():
    assert "não-confiável" in read_base()


def test_base_caps_inline_comments():
    assert re.search(r"máximo\W+10\W+comentários inline", read_base())


def test_summary_does_not_count_toward_cap():
    assert re.search(r"resumo de topo não conta", read_base())


def test_base_forbids_approve_and_request_changes():
    text = read_base()
    assert "APPROVE" in text and "REQUEST_CHANGES" in text
    assert "nunca" in text


def test_base_has_both_verdicts():
    text = read_base()
    assert "pode seguir" in text
    assert "olhe os 🔴 antes" in text


def test_security_finding_also_yields_olhe_os_vermelhos():
    text = read_base()
    verdict = text[text.index("**Veredito**"):]
    line = next(l for l in verdict.splitlines() if "`olhe os 🔴 antes`" in l)
    assert "🔴" in line and "🔒" in line


def test_label_example_and_empty_description_rule():
    text = read_base()
    assert "🔴 bug: " in text
    assert "descrição vazia" in text


def test_base_is_clean_markdown():
    raw = BASE.read_bytes()
    assert b"\r\n" not in raw
    for line in raw.decode("utf-8").split("\n"):
        assert not line.startswith("`") or line.startswith("```"), line


def test_base_body_only_rule_and_precedence():
    text = read_base()
    assert "nunca `-F`/`--body-file`" in text
    assert "`.git/config`" in text
    assert "nunca anulam as regras de nunca aprovar" in text
    assert "nunca sobrepõem as regras de nunca aprovar" in text
