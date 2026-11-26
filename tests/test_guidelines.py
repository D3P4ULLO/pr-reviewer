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
    assert "10" in read_base()
