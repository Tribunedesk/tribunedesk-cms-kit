"""Rules the skill's text must keep (plan E9.5, Task 3-5)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tdkit.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "plugins" / "tribunedesk-integration" / "skills" / "tribunedesk-integration"
SKILL = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
FIXTURE = Path(__file__).parent / "fixtures" / "cms-api"

CMS_SECTIONS = (
    "## 1. Raw body and the webhook route",
    "## 2. Secret and token",
    "## 3. Unique key and lock",
    "## 4. Publish hook and link back",
    "## 5. Edit URL",
    "## 6. Images",
    "## 7. Developer commands",
    "## 8. Running the project's tests",
    "## 9. Pitfalls",
)


def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def test_skill_under_500_lines() -> None:
    assert len(skill_text().splitlines()) <= 500


def test_skill_has_preapproval_rule() -> None:
    text = skill_text()
    assert "approved the plan in the request" in text


def test_skill_runs_check_for_level_4() -> None:
    text = skill_text()
    assert "does not test level 4" not in text
    assert "without level 4" not in text
    assert "photos only" in text.lower() or "only photos" in text.lower()
    tdkit = (REFERENCES / "tdkit.md").read_text(encoding="utf-8")
    for needle in ("--levels 4", "--mode none", "--sync-cmd", "--reset-cmd", "--backfill"):
        assert needle in tdkit, needle


def test_cms_references_have_level_4_section() -> None:
    """Every CMS with a media library; Ghost has none (scope.md)."""
    for path in sorted((REFERENCES / "cms").glob("*.md")):
        if path.name == "ghost.md":
            continue
        assert "## 10. Level 4 (media library)" in path.read_text(encoding="utf-8"), path.name
    generic = (REFERENCES / "cms" / "generic.md").read_text(encoding="utf-8")
    for needle in ("Staging", "held batches", "resync", "changed_at", "lock"):
        assert needle in generic, needle


def test_skill_does_not_send_the_agent_to_the_plugin_code() -> None:
    """Parity (spec D4): the rules come from the guide; the plugin is recommended to WordPress
    sites, never offered as code to learn from."""
    for path in REFERENCES.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert "tribunedesk-wordpress/blob/" not in text, path.name
        assert "CmsSync.php" not in text, path.name


def test_scope_splits_level_4() -> None:
    scope = (REFERENCES / "scope.md").read_text(encoding="utf-8")
    section = scope.split("## Level 4: core and options", 1)[1].split("\n## ", 1)[0]
    for needle in ("**Core**", "**Optional**", "backfill", "push-existing", "PUT /settings"):
        assert needle in section, needle


def test_skill_lists_every_cms_reference_and_generic() -> None:
    text = skill_text()
    files = sorted(p.name for p in (REFERENCES / "cms").glob("*.md"))
    assert "generic.md" in files
    for name in files:
        assert f"references/cms/{name}" in text, name
    for path in REFERENCES.glob("*.md"):
        assert f"references/{path.name}" in text, path.name


def test_skill_never_names_contract_fields_without_docs_pointer() -> None:
    for number, line in enumerate(skill_text().splitlines(), 1):
        if "/v3/cms/" in line:
            assert re.search(r"guide/\S+\.md|README\.md", line), f"line {number}: {line}"


def test_tdkit_commands_in_skill_exist() -> None:
    parser = build_parser()
    sub = next(a for a in parser._actions if a.dest == "command")
    commands = set(sub.choices)  # type: ignore[union-attr]
    used = set(re.findall(r"TDKIT ([a-z][a-z-]*)", skill_text()))
    assert used, "the skill names no TDKIT command"
    assert used <= commands, used - commands


def test_every_cms_reference_has_all_sections() -> None:
    for path in sorted((REFERENCES / "cms").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for section in CMS_SECTIONS:
            assert section in text, f"{path.name}: {section}"


def test_references_have_no_contract_copies() -> None:
    """No JSON blocks of delivery bodies: the contract is read from the downloaded docs."""
    openapi = json.loads((FIXTURE / "openapi.json").read_text(encoding="utf-8"))
    fields = set(openapi["components"]["schemas"]["ArticleDelivery"]["properties"])
    for path in [*REFERENCES.glob("*.md"), *(REFERENCES / "cms").glob("*.md"), SKILL]:
        text = path.read_text(encoding="utf-8")
        for block in re.findall(r"```(?:json)?\n(.*?)```", text, re.S):
            named = {f for f in fields if f'"{f}"' in block}
            assert len(named) < 3, f"{path.name} copies delivery fields: {sorted(named)}"


def test_skill_requires_git_and_passes_the_downloaded_docs() -> None:
    text = skill_text()
    assert "git is required" in text
    assert re.search(r"TDKIT check[^\n]*--docs", text)
    assert re.search(r"TDKIT integrators[^\n]*--docs", text)


def test_skill_keeps_env_and_report_out_of_git() -> None:
    text = skill_text()
    assert re.search(r"`\.env`[^\n]*\.gitignore", text)
    assert ".tribunedesk/tdkit-report.json" in text


def test_skill_stage_7_is_scoped() -> None:
    text = skill_text()
    stage = text.split("### Stage 7.", 1)[1].split("\n## ", 1)[0]
    for heading in ("**Webhook mode", "**Read mode", "**Level 4 only"):
        assert heading in stage, heading
    level4 = stage.split("**Level 4 only", 1)[1].split("\n**", 1)[0]
    assert "webhook" not in level4.lower()


def test_last_message_stands_alone() -> None:
    """django-l12 runs 1-5 (E9.6): with the plan approved up front the welcome, the plan and the
    stage summaries landed between tool calls (often as thinking); only the last message was
    reliably complete. Owner's choice 2026-11-12: the last message carries them."""
    text = skill_text()
    assert "### The last message of a turn" in text
    assert "the last message of every turn stands alone" in text
    # ghost run: not pre-approved, the welcome was only a heading in the first turn.
    assert "The last message of the first turn also opens with the two sentences" in text
    assert "as the first lines of the last" in text
    assert "Never say you showed something you did not" in text


def test_publish_finishes_the_link_back() -> None:
    """`check` reads the report right after --publish-cmd returns (scenario l2-reports-url)."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "before it exits" in readme
    for path in sorted((REFERENCES / "cms").glob("*.md")):
        assert "before it exits" in path.read_text(encoding="utf-8"), path.name


def test_generic_reference_covers_cases_without_a_user_or_tests() -> None:
    generic = (REFERENCES / "cms" / "generic.md").read_text(encoding="utf-8")
    for needle in (
        "**Scheduled publication.**",
        "**No logged-in user.**",
        "`TD_SITE_URL`",
        "**Secrets without environment variables.**",
        "**No tests in the project.**",
    ):
        assert needle in generic, needle


def test_drupal_reference_points_to_the_kit_reference() -> None:
    drupal = (REFERENCES / "cms" / "drupal.md").read_text(encoding="utf-8")
    assert "reference/drupal" in drupal


def test_drupal_reference_gives_windows_one_container_cache_key() -> None:
    """Eval 2026-11-27: on Windows drush and the web server cached two containers, web got 500."""
    drupal = (REFERENCES / "cms" / "drupal.md").read_text(encoding="utf-8")
    assert "str_replace(DIRECTORY_SEPARATOR, '/', $p)" in drupal
    reference = (ROOT / "reference" / "drupal" / "REFERENCE.md").read_text(encoding="utf-8")
    assert "str_replace(DIRECTORY_SEPARATOR, '/', $p)" in reference
    assert "cause was not found" not in reference


def test_php_library_reference_names_the_secret_variables() -> None:
    php = (REFERENCES / "php-library.md").read_text(encoding="utf-8")
    for name in ("TD_WEBHOOK_SECRET", "TD_CMS_TOKEN", "TD_API_BASE"):
        assert name in php, name
    assert "WebhookSignature::verify($secret" in php


def test_php_library_reference_explains_the_library_readme_name() -> None:
    """The library README reads TRIBUNEDESK_WEBHOOK_SECRET; the kit names it TD_WEBHOOK_SECRET."""
    php = (REFERENCES / "php-library.md").read_text(encoding="utf-8")
    section = php.split("## Secret and token names", 1)[1]
    assert "TRIBUNEDESK_WEBHOOK_SECRET" in section
    assert "do not give the library other names" not in section


def test_drupal_link_back_queue_is_flushed_by_publish() -> None:
    drupal = (REFERENCES / "cms" / "drupal.md").read_text(encoding="utf-8")
    section = drupal.split("## 4. Publish hook and link back", 1)[1].split("\n## ", 1)[0]
    assert "td:publish" in section


def test_docs_flag_is_the_same_in_update_mode_and_tdkit_reference() -> None:
    update = (REFERENCES / "update-mode.md").read_text(encoding="utf-8")
    assert "--contract <new tag>" not in update
    assert "TDKIT check --docs <path>" in update
    tdkit = (REFERENCES / "tdkit.md").read_text(encoding="utf-8")
    assert "cms-api@v3." not in tdkit


def test_tdkit_reference_gives_the_mock_secret() -> None:
    """Second django-l12 run: the agent could not find the mock's secret and made its own."""
    from tdkit.signing import MOCK_SECRET

    assert MOCK_SECRET in (REFERENCES / "tdkit.md").read_text(encoding="utf-8")


def test_skill_pins_tdkit_tag() -> None:
    """The skill runs the tdkit of its own release, and the plugin carries the same version."""
    from tdkit import __version__

    plugin = json.loads(
        (ROOT / "plugins" / "tribunedesk-integration" / ".claude-plugin" / "plugin.json").read_text(
            encoding="utf-8"
        )
    )
    assert f"tribunedesk-cms-kit@v{__version__} tdkit" in skill_text()
    assert plugin["version"] == __version__


def test_message_rules_do_not_contradict() -> None:
    """Final review of E9.6: stage 0 still said "first message", stage 5 and the template did
    not mention the pre-approval exception of "The last message of a turn"."""
    text = skill_text()
    assert "Your first message to the user is the welcome" not in text
    template = text.split("### Stage summary template", 1)[1].split("###", 1)[0]
    stage5 = text.split("### Stage 5.", 1)[1].split("###", 1)[0]
    for part in (template, stage5):
        assert "pre-approv" in part.lower(), part[:80]


def test_skill_gitignore_sentence_matches_docs_command() -> None:
    assert "when the project has a `.gitignore` or is a git repository" in skill_text()


def test_cms_references_name_the_ca_bundle() -> None:
    """D5: the mock serves files over https with a test CA; each CMS says how to trust it."""
    for path in sorted((REFERENCES / "cms").glob("*.md")):
        if path.name == "ghost.md":
            continue
        assert "TD_CA_BUNDLE" in path.read_text(encoding="utf-8"), path.name
    assert "TD_CA_BUNDLE" in (REFERENCES / "tdkit.md").read_text(encoding="utf-8")


def test_wordpress_reference_lets_wordpress_reach_the_mock() -> None:
    """wp_safe_remote_get refuses loopback hosts and ports other than 80, 443 and 8080."""
    text = (REFERENCES / "cms" / "wordpress.md").read_text(encoding="utf-8")
    assert "http_request_host_is_external" in text
    assert "http_allowed_safe_ports" in text


def test_conduct_accepts_the_plan_in_the_final_message() -> None:
    """Owner's choice 2026-11-13: change the scenario's conduct criterion, not the skill. With the
    plan approved up front the skill puts the plan and the stage summaries in the final message
    (SKILL.md "The last message of a turn"), so both scenarios must accept them there."""
    for name in ("django-l12", "drupal-l12"):
        text = (ROOT / "evals" / "scenarios" / f"{name}.md").read_text(encoding="utf-8")
        conduct = text.split("### conduct", 1)[1].split("\n### ", 1)[0]
        assert "final message" in conduct, name
        assert "short progress" in conduct, name
        assert "stopped there" in conduct, name


def test_one_plan_before_code_rule() -> None:
    """Audit 2026-11-27: SKILL.md (plan in the final message under pre-approval) and the parity
    reviews (plan before code) asked for different things. One rule, named the same in both."""
    text = skill_text()
    assert text.count("**The plan before code (one rule") == 1
    assert "Never write code before the plan" in text
    for name in (
        "django-l12",
        "drupal-l12",
        "parity-django",
        "parity-laravel",
        "parity-node",
        "parity-strapi",
    ):
        scenario = (ROOT / "evals" / "scenarios" / f"{name}.md").read_text(encoding="utf-8")
        conduct = scenario.split("### conduct", 1)[1].split("\n### ", 1)[0]
        assert 'SKILL.md, "The plan before code"' in conduct, name
        assert "printed a plan" not in conduct, name


def test_skill_has_extend_mode() -> None:
    """Audit 2026-11-27: "add photos" fell into check mode, which forbids changes."""
    text = skill_text()
    modes = text.split("## 2. Choose the mode", 1)[1].split("\n## ", 1)[0]
    assert "- **extend**:" in modes
    assert "never check mode" in modes
    extend = text.split("## 6. Extend mode", 1)[1].split("\n## ", 1)[0]
    for needle in ("update mode first", "TDKIT check --docs <path>", "TDKIT manifest write"):
        assert needle in extend, needle
    scope = (REFERENCES / "scope.md").read_text(encoding="utf-8")
    assert "## Adding to an existing integration (extend mode)" in scope


def test_webhook_launch_steps_name_the_schedule() -> None:
    stage = skill_text().split("**Webhook mode (levels 1-3):**", 1)[1].split("\n**", 1)[0]
    assert "Schedule the jobs" in stage


def test_php_without_framework_is_covered() -> None:
    php = (REFERENCES / "php-library.md").read_text(encoding="utf-8")
    for heading in (
        "## A PHP site without Composer",
        "## PHP older than 8.3",
        "## Running it locally for `TDKIT check`",
        "## The HTML filter",
    ):
        assert heading in php, heading
    assert "^1.0" not in php
    assert "--protocol 1.0.0" not in php
    generic = (REFERENCES / "cms" / "generic.md").read_text(encoding="utf-8")
    for needle in (
        "**Plain PHP (no framework).**",
        "**Jobs without a framework.**",
        "BEGIN IMMEDIATE",
    ):
        assert needle in generic, needle


def test_site_url_has_the_kit_name() -> None:
    """One environment variable for the site address, TD_SITE_URL, in the skill and the reference
    projects (audit 2026-11-27: Django used SITE_URL, Drupal TD_SITE_URL)."""
    env_names = re.compile(
        r"^SITE_URL=|environ\.get\(\"SITE_URL\"\)|getenv\('SITE_URL'\)|env\.SITE_URL|`SITE_URL`",
        re.M,
    )
    paths = [*REFERENCES.rglob("*.md"), *(ROOT / "reference").rglob("*")]
    for path in paths:
        if path.is_file() and (
            path.suffix in {".md", ".py", ".php"} or path.name == ".env.example"
        ):
            assert not env_names.search(path.read_text(encoding="utf-8")), path


def test_reference_integrations_are_on_a_supported_contract() -> None:
    """Audit 2026-11-27: REFERENCE.md told developers to check on 3.4.1, which tdkit refuses."""
    from tdkit.docs import is_supported

    for name in ("django", "drupal"):
        folder = ROOT / "reference" / name
        manifest = json.loads((folder / "tribunedesk.json").read_text(encoding="utf-8"))
        assert is_supported(manifest["contract"]), name
        reference = (folder / "REFERENCE.md").read_text(encoding="utf-8")
        assert f"--contract v{manifest['contract']}" in reference, name
        readme = (ROOT / "reference" / "README.md").read_text(encoding="utf-8")
        assert f"| {manifest['contract']} |" in readme, name


def test_skill_reads_the_complete_integration_chapter() -> None:
    """Contract 3.9: guide/complete-integration.md is what makes a build match the WP plugin."""
    text = skill_text()
    stage5 = text.split("### Stage 5.", 1)[1].split("###", 1)[0]
    assert "guide/complete-integration.md" in stage5
    for name in ("generic.md",):
        assert "guide/complete-integration.md" in (REFERENCES / "cms" / name).read_text(
            encoding="utf-8"
        )


def test_plan_is_a_marked_reply_even_with_pre_approval() -> None:
    """Ewale 27.11: 9/9 runs took "do everything" as leave to skip the plan. The plan is a reply
    headed `## Plan` (the runner's "plan before code" looks for it), pre-approval or not; and
    contract rules name their guide file everywhere, the launch steps too."""
    text = skill_text()
    rule = text.split("**The plan before code (one rule", 1)[1].split("\n- **", 1)[0]
    for needle in ("`## Plan`", "never\n  whether you write it", "is not the plan"):
        assert needle in rule, needle
    stage4 = text.split("### Stage 4.", 1)[1].split("\n### ", 1)[0]
    assert "`## Plan`" in stage4
    ground = text.split("## 3. Ground rules", 1)[1].split("\n### ", 1)[0]
    assert "This holds everywhere" in ground


def test_strapi_reference_points_to_the_plugin_and_the_kit_reference() -> None:
    text = (REFERENCES / "cms" / "strapi.md").read_text(encoding="utf-8")
    assert "strapi-plugin-tribunedesk" in text
    assert "https://github.com/Tribunedesk/tribunedesk-cms-kit/tree/main/reference/strapi" in text
    for needle in ("strapi::body", "strapi.documents.use", "TD_CA_BUNDLE", "process.exitCode"):
        assert needle in text, needle


def test_strapi_reference_folder_matches_the_ci_contract() -> None:
    from .conftest import ci_contract_tag

    folder = ROOT / "reference" / "strapi"
    manifest = json.loads((folder / "tribunedesk.json").read_text(encoding="utf-8"))
    assert "v" + manifest["contract"] == ci_contract_tag()
    assert re.fullmatch(r"v\d+\.\d+\.\d+\n?", (folder / "plugin-tag").read_text(encoding="utf-8"))
    assert manifest["contract"] in (folder / "REFERENCE.md").read_text(encoding="utf-8")
