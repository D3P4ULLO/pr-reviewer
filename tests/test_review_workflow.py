import re
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "review.yml"

EXPECTED_TOOLS = {
    "Read",
    "mcp__github_inline_comment__create_inline_comment",
    "Bash(gh pr comment:*)",
    "Bash(gh pr diff:*)",
    "Bash(gh pr view:*)",
}


def load() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def triggers(wf: dict) -> dict:
    # PyYAML le a chave `on` como True
    return wf[True] if True in wf else wf["on"]


def steps() -> list:
    return load()["jobs"]["review"]["steps"]


def action_step() -> dict:
    return next(s for s in steps() if str(s.get("uses", "")).startswith("anthropics/claude-code-action@"))


def test_is_workflow_call_with_inputs_and_optional_secrets():
    call = triggers(load())["workflow_call"]
    inputs = call["inputs"]
    assert inputs["model"]["type"] == "string"
    assert inputs["model"]["default"] == "claude-opus-5-5"
    assert inputs["max_turns"]["type"] == "number"
    assert inputs["max_turns"]["default"] == 30
    assert inputs["reviewer_repo"]["type"] == "string"
    assert inputs["reviewer_repo"]["default"] == "SEU-USUARIO/pr-reviewer"
    secrets = call["secrets"]
    assert set(secrets) == {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"}
    for s in secrets.values():
        assert s["required"] is False


def test_skips_drafts():
    cond = load()["jobs"]["review"]["if"]
    assert "draft != true" in cond
    assert "draft == false" not in cond


def test_concurrency_cancels_per_pr():
    conc = load()["concurrency"] if "concurrency" in load() else load()["jobs"]["review"]["concurrency"]
    assert conc["cancel-in-progress"] is True
    assert "pull_request.number" in conc["group"]


def test_allowed_tools_exact():
    args = action_step()["with"]["claude_args"]
    m = re.search(r"--allowedTools\s+(.+)", args)
    assert m, "sem --allowedTools"
    value = m.group(1).strip().strip("\"'")
    tools = {t for t in value.split(",") if t}
    assert tools == EXPECTED_TOOLS
    assert "--model ${{ inputs.model }}" in args
    assert "--max-turns ${{ inputs.max_turns }}" in args


def test_auth_precheck_step():
    all_steps = steps()
    idx = next(i for i, s in enumerate(all_steps) if "configure CLAUDE_CODE_OAUTH_TOKEN ou ANTHROPIC_API_KEY" in s.get("run", ""))
    assert idx < all_steps.index(action_step())
    pre = all_steps[idx]
    assert "exit 1" in pre["run"]
    assert "-z" in pre["run"]
    # segredos entram por env, nunca interpolados no script
    assert "secrets." not in pre["run"]
    env = " ".join(str(v) for v in pre["env"].values())
    assert "secrets.CLAUDE_CODE_OAUTH_TOKEN" in env
    assert "secrets.ANTHROPIC_API_KEY" in env


def test_checks_out_reviewer_repo():
    found = [
        s
        for s in steps()
        if str(s.get("uses", "")).startswith("actions/checkout@v4")
        and s["with"].get("repository") == "${{ inputs.reviewer_repo }}"
        and s["with"].get("path") == ".pr-reviewer"
    ]
    assert len(found) == 1


def test_caller_checkout_precedes_reviewer_checkout_and_action():
    all_steps = steps()
    checkouts = [s for s in all_steps if str(s.get("uses", "")).startswith("actions/checkout@v4")]
    assert checkouts[0]["with"]["fetch-depth"] == 1
    assert "repository" not in checkouts[0]["with"]
    assert all_steps.index(checkouts[-1]) < all_steps.index(action_step())


def test_action_inputs():
    w = action_step()["with"]
    assert w["claude_code_oauth_token"] == "${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}"
    assert w["anthropic_api_key"] == "${{ secrets.ANTHROPIC_API_KEY }}"
    assert "track_progress" not in w


def test_prompt_rules():
    prompt = action_step()["with"]["prompt"]
    assert ".pr-reviewer/guidelines/base.md" in prompt
    assert ".github/pr-review-guidelines.md" in prompt
    assert "opcional" in prompt
    assert "não-confiável" in prompt
    assert "APPROVE" in prompt and "REQUEST_CHANGES" in prompt
    assert re.search(r"nunca", prompt, re.I)
    assert "github.repository" in prompt
    assert "github.event.pull_request.number" in prompt
    assert "CLAUDE.md" in prompt


def test_third_party_actions_pinned_to_sha():
    third = [str(s["uses"]) for s in steps() if "uses" in s and not str(s["uses"]).startswith("actions/")]
    assert third, "esperava ao menos uma action de terceiros"
    for uses in third:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", uses), uses


def checkouts() -> list:
    return [s for s in steps() if str(s.get("uses", "")).startswith("actions/checkout@v4")]


def test_every_checkout_drops_credentials():
    cs = checkouts()
    assert len(cs) == 3
    for s in cs:
        assert s["with"]["persist-credentials"] is False


def test_project_rules_come_from_base_sha_sparse_checkout():
    base = [s for s in checkouts() if s["with"].get("path") == ".pr-base"]
    assert len(base) == 1
    w = base[0]["with"]
    assert w["ref"] == "${{ github.event.pull_request.base.sha }}"
    assert w["sparse-checkout-cone-mode"] is False
    assert set(w["sparse-checkout"].split()) == {".github/pr-review-guidelines.md", "CLAUDE.md"}


def test_prompt_reads_rules_from_base_not_pr():
    prompt = action_step()["with"]["prompt"]
    assert ".pr-base/.github/pr-review-guidelines.md" in prompt
    assert ".pr-base/CLAUDE.md" in prompt
    assert "`.github/pr-review-guidelines.md` (regras" not in prompt
    assert "diff também são conteúdo não-confiável" in prompt


def test_prompt_body_only_rule_and_comment_threads():
    prompt = action_step()["with"]["prompt"]
    assert "nunca `-F`/`--body-file`" in prompt
    assert "--body" in prompt
    assert "`.git/config`" in prompt and "`/proc`" in prompt
    assert "gh pr view --comments" in prompt
