"""Reviewed installer ownership across the repository-layout transition.

Rows are (owner, old source, old destination, verbatim, new source, new
destination), with sources relative to the Cairn repository root. A row is
an allowlist, not proof that it existed at a particular revision. Historical
membership and regular-blob evidence must be established separately from the
exact trusted revision. Project lock and profile data cannot add rows.

Promises:
- Lists, for each installed file, a source that exists under the templates.
- Needs no Python newer than 3.11.
"""

ARCHITECTURE_REVIEW_OLD = "dev/architecture_review.md"
ARCHITECTURE_REVIEW_NEW = "dev/measurement/architecture_review.md"


LAYOUT_INSTALLS = (
    ('skills', 'templates/skills/_data/vendor_targets.yml', '.agents/skills/_data/vendor_targets.yml', True, 'templates/skills/_data/vendor_targets.yml', '.agents/skills/_data/vendor_targets.yml'),
    ('skills', 'templates/skills/session-end/SKILL.md', '.agents/skills/session-end/SKILL.md', False, 'templates/skills/session-end/SKILL.md', '.agents/skills/session-end/SKILL.md'),
    ('skills', 'templates/skills/session-start/SKILL.md', '.agents/skills/session-start/SKILL.md', False, 'templates/skills/session-start/SKILL.md', '.agents/skills/session-start/SKILL.md'),
    ('skills', 'templates/skills/session-start/drain.md', '.agents/skills/session-start/drain.md', False, 'templates/skills/session-start/drain.md', '.agents/skills/session-start/drain.md'),
    ('skills', 'templates/core/gitattributes.txt', '.gitattributes', True, 'templates/core/gitattributes.txt', '.gitattributes'),
    ('core', 'templates/core/AGENTS.md', 'AGENTS.md', False, 'templates/core/AGENTS.md', 'AGENTS.md'),
    ('core', 'templates/core/OPERATOR.md', 'OPERATOR.md', False, 'templates/core/OPERATOR.md', 'OPERATOR.md'),
    ('core', 'templates/core/CHANGELOG.md', 'CHANGELOG.md', False, 'templates/core/CHANGELOG.md', 'CHANGELOG.md'),
    ('optional:human_team', 'templates/optional/CONTRIBUTING.md', 'CONTRIBUTING.md', False, 'templates/optional/CONTRIBUTING.md', 'CONTRIBUTING.md'),
    ('core', 'templates/core/NOTICE.md', 'NOTICE.md', False, 'templates/core/NOTICE.md', 'NOTICE.md'),
    ('core', 'templates/core/VENDOR.md', 'VENDOR.md', False, 'templates/core/VENDOR.md', 'VENDOR.md'),
    ('module:api-access-security', 'templates/modules/team-gated/api_access_policy_stub.json', 'dev/.cairn/api-access-policy.json', False, 'templates/modules/team-gated/api_access_policy_stub.json', 'dev/.cairn/api-access-policy.json'),
    ('module:model-selection', 'templates/modules/team-gated/model_selection_mapping_stub.yml', 'dev/.cairn/model-selection-mapping.yml', False, 'templates/modules/team-gated/model_selection_mapping_stub.yml', 'dev/.cairn/model-selection-mapping.yml'),
    ('module:documentation-plan', 'templates/modules/default-on/scanner-check-allow.json', 'dev/.cairn/scanner-check-allow.json', False, 'templates/modules/default-on/scanner-check-allow.json', 'dev/.cairn/scanner-check-allow.json'),
    ('module:web-hosting-security', 'templates/modules/team-gated/web_hosting_policy_stub.json', 'dev/.cairn/web-hosting-policy.json', False, 'templates/modules/team-gated/web_hosting_policy_stub.json', 'dev/.cairn/web-hosting-policy.json'),
    ('core', 'templates/core/dev/PLANNING.md', 'dev/PLANNING.md', False, 'templates/core/dev/PLANNING.md', 'dev/PLANNING.md'),
    ('core', 'templates/core/dev/README.md', 'dev/README.md', False, 'templates/core/dev/README.md', 'dev/README.md'),
    ('core', 'templates/core/dev/environment_settings.json', 'dev/environment_settings.json', False, 'templates/core/dev/environment_settings.json', 'dev/environment_settings.json'),
    ('core', 'templates/core/dev/agent_collaboration.md', 'dev/agent_collaboration.md', False, 'templates/core/dev/agent_collaboration.md', 'dev/agent_collaboration.md'),
    ('module:architecture-review', 'templates/modules/team-gated/architecture_review_template.md', ARCHITECTURE_REVIEW_OLD, False, 'templates/modules/team-gated/architecture_review_template.md', ARCHITECTURE_REVIEW_NEW),
    ('core', 'templates/core/dev/measurement/README.md', 'dev/measurement/README.md', False, 'templates/core/dev/measurement/README.md', 'dev/measurement/README.md'),
    ('module:incident-trackers', 'templates/modules/default-on/measurement-archive/.gitkeep', 'dev/measurement/archive/.gitkeep', True, 'templates/modules/default-on/measurement-archive/.gitkeep', 'dev/measurement/archive/.gitkeep'),
    ('core', 'templates/core/dev/method-background.md', 'dev/method-background.md', False, 'templates/core/dev/method-background.md', 'dev/method-background.md'),
    ('core', 'templates/core/dev/modules/README.md', 'dev/modules/README.md', False, 'templates/core/dev/modules/README.md', 'dev/modules/README.md'),
    ('module:api-access-security', 'templates/modules/team-gated/api-access-security.md', 'dev/modules/api-access-security.md', False, 'templates/modules/team-gated/api-access-security.md', 'dev/modules/api-access-security.md'),
    ('module:architecture-review', 'templates/modules/team-gated/architecture-review.md', 'dev/modules/architecture-review.md', False, 'templates/modules/team-gated/architecture-review.md', 'dev/modules/architecture-review.md'),
    ('module:claim-check', 'templates/modules/default-on/claim-check.md', 'dev/modules/claim-check.md', False, 'templates/modules/default-on/claim-check.md', 'dev/modules/claim-check.md'),
    ('module:content-security', 'templates/modules/team-gated/content-security.md', 'dev/modules/content-security.md', False, 'templates/modules/team-gated/content-security.md', 'dev/modules/content-security.md'),
    ('module:doc-drift-prevention', 'templates/modules/team-gated/doc-drift-prevention.md', 'dev/modules/doc-drift-prevention.md', False, 'templates/modules/team-gated/doc-drift-prevention.md', 'dev/modules/doc-drift-prevention.md'),
    ('module:documentation-plan', 'templates/modules/default-on/documentation-plan.md', 'dev/modules/documentation-plan.md', False, 'templates/modules/default-on/documentation-plan.md', 'dev/modules/documentation-plan.md'),
    ('module:domain-agents', 'templates/modules/team-gated/domain-agents.md', 'dev/modules/domain-agents.md', False, 'templates/modules/team-gated/domain-agents.md', 'dev/modules/domain-agents.md'),
    ('module:dual-language-tests', 'templates/modules/team-gated/dual-language-tests.md', 'dev/modules/dual-language-tests.md', False, 'templates/modules/team-gated/dual-language-tests.md', 'dev/modules/dual-language-tests.md'),
    ('module:dual-review', 'templates/modules/team-gated/dual-review.md', 'dev/modules/dual-review.md', False, 'templates/modules/team-gated/dual-review.md', 'dev/modules/dual-review.md'),
    ('module:examples-gallery', 'templates/modules/team-gated/examples-gallery.md', 'dev/modules/examples-gallery.md', False, 'templates/modules/team-gated/examples-gallery.md', 'dev/modules/examples-gallery.md'),
    ('module:incident-trackers', 'templates/modules/default-on/incident-trackers.md', 'dev/modules/incident-trackers.md', False, 'templates/modules/default-on/incident-trackers.md', 'dev/modules/incident-trackers.md'),
    ('module:incident-trackers', 'templates/modules/default-on/incident_log_template.md', 'dev/modules/incident_log_template.md', False, 'templates/modules/default-on/incident_log_template.md', 'dev/modules/incident_log_template.md'),
    ('module:issue-capture', 'templates/modules/team-gated/issue-capture.md', 'dev/modules/issue-capture.md', False, 'templates/modules/team-gated/issue-capture.md', 'dev/modules/issue-capture.md'),
    ('module:legacy-agent', 'templates/modules/team-gated/legacy-agent.md', 'dev/modules/legacy-agent.md', False, 'templates/modules/team-gated/legacy-agent.md', 'dev/modules/legacy-agent.md'),
    ('module:model-selection', 'templates/modules/team-gated/model-selection.md', 'dev/modules/model-selection.md', False, 'templates/modules/team-gated/model-selection.md', 'dev/modules/model-selection.md'),
    ('module:portable-security-sweeps', 'templates/modules/team-gated/portable-security-sweeps.md', 'dev/modules/portable-security-sweeps.md', False, 'templates/modules/team-gated/portable-security-sweeps.md', 'dev/modules/portable-security-sweeps.md'),
    ('module:python-security', 'templates/modules/team-gated/python-security.md', 'dev/modules/python-security.md', False, 'templates/modules/team-gated/python-security.md', 'dev/modules/python-security.md'),
    ('module:reflections', 'templates/modules/default-on/reflections.md', 'dev/modules/reflections.md', False, 'templates/modules/default-on/reflections.md', 'dev/modules/reflections.md'),
    ('module:security-review', 'templates/modules/team-gated/security-review.md', 'dev/modules/security-review.md', False, 'templates/modules/team-gated/security-review.md', 'dev/modules/security-review.md'),
    ('module:security-verification', 'templates/modules/default-on/security-verification.md', 'dev/modules/security-verification.md', False, 'templates/modules/default-on/security-verification.md', 'dev/modules/security-verification.md'),
    ('module:web-hosting-security', 'templates/modules/team-gated/web-hosting-security.md', 'dev/modules/web-hosting-security.md', False, 'templates/modules/team-gated/web-hosting-security.md', 'dev/modules/web-hosting-security.md'),
    ('core', 'templates/core/dev/plans/_template.md', 'dev/plans/_template.md', False, 'templates/core/dev/plans/_template.md', 'dev/plans/_template.md'),
    ('core', 'templates/core/dev/proposals/_template.md', 'dev/proposals/_template.md', False, 'templates/core/dev/proposals/_template.md', 'dev/proposals/_template.md'),
    ('core', 'templates/core/dev/proposals/_example.md', 'dev/proposals/_example.md', False, 'templates/core/dev/proposals/_example.md', 'dev/proposals/_example.md'),
    ('core', 'templates/core/dev/plans/_example.md', 'dev/plans/_example.md', False, 'templates/core/dev/plans/_example.md', 'dev/plans/_example.md'),
    ('module:reflections', 'templates/modules/default-on/reflections-README.md', 'dev/reflections/README.md', True, 'templates/modules/default-on/reflections-README.md', 'dev/reflections/README.md'),
    ('core', 'templates/core/dev/rules/README.md', 'dev/rules/README.md', False, 'templates/core/dev/rules/README.md', 'dev/rules/README.md'),
    ('core', 'templates/core/dev/strategy/README.md', 'dev/strategy/README.md', False, 'templates/core/dev/strategy/README.md', 'dev/strategy/README.md'),
    ('core', 'templates/core/dev/strategy/_template.md', 'dev/strategy/_template.md', False, 'templates/core/dev/strategy/_template.md', 'dev/strategy/_template.md'),
    ('core', 'templates/core/dev/upstream/README.md', 'dev/upstream/README.md', False, 'templates/core/dev/upstream/README.md', 'dev/upstream/README.md'),
    ('core', 'templates/core/dev/upstream/_template.md', 'dev/upstream/_template.md', False, 'templates/core/dev/upstream/_template.md', 'dev/upstream/_template.md'),
    ('core', 'templates/core/dev/upstream/archive/.gitkeep', 'dev/upstream/archive/.gitkeep', False, 'templates/core/dev/upstream/archive/.gitkeep', 'dev/upstream/archive/.gitkeep'),
    ('module:documentation-plan', 'templates/modules/default-on/documentation_plan_template.md', 'docs/DOCUMENTATION_PLAN.md', False, 'templates/modules/default-on/documentation_plan_template.md', 'docs/DOCUMENTATION_PLAN.md'),
    ('module:api-access-security', 'templates/modules/team-gated/_security_net/__init__.py', 'scripts/_api_access_security/__init__.py', True, 'templates/modules/team-gated/_security_net/__init__.py', 'dev/tools/_api_access_security/__init__.py'),
    ('module:api-access-security', 'templates/modules/team-gated/_security_net/net.py', 'scripts/_api_access_security/net.py', True, 'templates/modules/team-gated/_security_net/net.py', 'dev/tools/_api_access_security/net.py'),
    ('module:api-access-security', 'templates/modules/team-gated/_security_net/policy.py', 'scripts/_api_access_security/policy.py', True, 'templates/modules/team-gated/_security_net/policy.py', 'dev/tools/_api_access_security/policy.py'),
    ('module:api-access-security', 'templates/modules/team-gated/_security_net/report.py', 'scripts/_api_access_security/report.py', True, 'templates/modules/team-gated/_security_net/report.py', 'dev/tools/_api_access_security/report.py'),
    ('module:web-hosting-security', 'templates/modules/team-gated/_security_net/__init__.py', 'scripts/_web_hosting_security/__init__.py', True, 'templates/modules/team-gated/_security_net/__init__.py', 'dev/tools/_web_hosting_security/__init__.py'),
    ('module:web-hosting-security', 'templates/modules/team-gated/_security_net/net.py', 'scripts/_web_hosting_security/net.py', True, 'templates/modules/team-gated/_security_net/net.py', 'dev/tools/_web_hosting_security/net.py'),
    ('module:web-hosting-security', 'templates/modules/team-gated/_security_net/policy.py', 'scripts/_web_hosting_security/policy.py', True, 'templates/modules/team-gated/_security_net/policy.py', 'dev/tools/_web_hosting_security/policy.py'),
    ('module:web-hosting-security', 'templates/modules/team-gated/_security_net/report.py', 'scripts/_web_hosting_security/report.py', True, 'templates/modules/team-gated/_security_net/report.py', 'dev/tools/_web_hosting_security/report.py'),
    ('module:api-access-security', 'templates/modules/team-gated/api_access_security.py', 'scripts/api_access_security.py', True, 'templates/modules/team-gated/api_access_security.py', 'dev/tools/api_access_security.py'),
    ('module:issue-capture', 'templates/modules/team-gated/issue-capture/bootstrap_github_labels.py', 'scripts/bootstrap_github_labels.py', True, 'templates/modules/team-gated/issue-capture/bootstrap_github_labels.py', 'dev/tools/bootstrap_github_labels.py'),
    ('module:issue-capture', 'templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py', 'scripts/bootstrap_gitlab_labels.py', True, 'templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py', 'dev/tools/bootstrap_gitlab_labels.py'),
    ('module:model-selection', 'templates/modules/team-gated/check_model_selection.py', 'scripts/check_model_selection.py', True, 'templates/modules/team-gated/check_model_selection.py', 'dev/tools/check_model_selection.py'),
    ('module:claim-check', 'templates/modules/default-on/claim_check.py', 'scripts/claim_check.py', True, 'templates/modules/default-on/claim_check.py', 'dev/tools/claim_check.py'),
    ('module:content-security', 'templates/modules/team-gated/content_scan.py', 'scripts/content_scan.py', True, 'templates/modules/team-gated/content_scan.py', 'dev/tools/content_scan.py'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_allowlist.txt', 'scripts/content_scan_allowlist.txt', True, 'templates/modules/team-gated/content_scan_allowlist.txt', 'dev/.cairn/content_scan_allowlist.txt'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_allowlist.txt', 'dev/tools/content_scan_allowlist.txt', True, 'templates/modules/team-gated/content_scan_allowlist.txt', 'dev/.cairn/content_scan_allowlist.txt'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_residuals.txt', 'scripts/content_scan_residuals.txt', True, 'templates/modules/team-gated/content_scan_residuals.txt', 'dev/.cairn/content_scan_residuals.txt'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_residuals.txt', 'dev/tools/content_scan_residuals.txt', True, 'templates/modules/team-gated/content_scan_residuals.txt', 'dev/.cairn/content_scan_residuals.txt'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_roots.txt', 'scripts/content_scan_roots.txt', True, 'templates/modules/team-gated/content_scan_roots.txt', 'dev/.cairn/content_scan_roots.txt'),
    ('module:content-security', 'templates/modules/team-gated/content_scan_roots.txt', 'dev/tools/content_scan_roots.txt', True, 'templates/modules/team-gated/content_scan_roots.txt', 'dev/.cairn/content_scan_roots.txt'),
    ('module:content-security', 'templates/modules/team-gated/exact_replace.py', 'scripts/exact_replace.py', True, 'templates/modules/team-gated/exact_replace.py', 'dev/tools/exact_replace.py'),
    ('module:doc-drift-prevention', 'templates/modules/team-gated/link_check.py', 'scripts/link_check.py', True, 'templates/modules/team-gated/link_check.py', 'dev/tools/link_check.py'),
    ('module:portable-security-sweeps', 'templates/modules/team-gated/portable_security_policy.json', 'scripts/portable_security_policy.json', True, 'templates/modules/team-gated/portable_security_policy.json', 'dev/.cairn/portable_security_policy.json'),
    ('module:portable-security-sweeps', 'templates/modules/team-gated/portable_security_policy.json', 'dev/tools/portable_security_policy.json', True, 'templates/modules/team-gated/portable_security_policy.json', 'dev/.cairn/portable_security_policy.json'),
    ('module:content-security', 'templates/modules/team-gated/prose_diff.py', 'scripts/prose_diff.py', True, 'templates/modules/team-gated/prose_diff.py', 'dev/tools/prose_diff.py'),
    ('module:content-security', 'templates/modules/team-gated/prose_roots.txt', 'scripts/prose_roots.txt', True, 'templates/modules/team-gated/prose_roots.txt', 'dev/.cairn/prose_roots.txt'),
    ('module:content-security', 'templates/modules/team-gated/prose_roots.txt', 'dev/tools/prose_roots.txt', True, 'templates/modules/team-gated/prose_roots.txt', 'dev/.cairn/prose_roots.txt'),
    ('module:portable-security-sweeps', 'templates/modules/team-gated/run_portable_security_sweeps.py', 'scripts/run_portable_security_sweeps.py', True, 'templates/modules/team-gated/portable_security_sweeps.py', 'dev/tools/portable_security_sweeps.py'),
    ('module:portable-security-sweeps', 'templates/modules/team-gated/run_portable_security_sweeps.py', 'dev/tools/run_portable_security_sweeps.py', True, 'templates/modules/team-gated/portable_security_sweeps.py', 'dev/tools/portable_security_sweeps.py'),
    ('module:python-security', 'templates/modules/team-gated/run_security_audit.py', 'scripts/run_security_audit.py', True, 'templates/modules/team-gated/security_audit.py', 'dev/tools/security_audit.py'),
    ('module:python-security', 'templates/modules/team-gated/run_security_audit.py', 'dev/tools/run_security_audit.py', True, 'templates/modules/team-gated/security_audit.py', 'dev/tools/security_audit.py'),
    ('module:security-verification', 'templates/modules/default-on/run_security_verification.py', 'scripts/run_security_verification.py', True, 'templates/modules/default-on/security_verification.py', 'dev/tools/security_verification.py'),
    ('module:security-verification', 'templates/modules/default-on/run_security_verification.py', 'dev/tools/run_security_verification.py', True, 'templates/modules/default-on/security_verification.py', 'dev/tools/security_verification.py'),
    ('module:doc-drift-prevention', 'templates/modules/team-gated/sync_doc_snippets.py', 'scripts/sync_doc_snippets.py', True, 'templates/modules/team-gated/sync_doc_snippets.py', 'dev/tools/sync_doc_snippets.py'),
    ('module:web-hosting-security', 'templates/modules/team-gated/web_hosting_security.py', 'scripts/web_hosting_security.py', True, 'templates/modules/team-gated/web_hosting_security.py', 'dev/tools/web_hosting_security.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/__init__.py', 'tools/_intent/__init__.py', True, 'templates/modules/team-gated/_intent/__init__.py', 'dev/tools/_intent/__init__.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/cli.py', 'tools/_intent/cli.py', True, 'templates/modules/team-gated/_intent/cli.py', 'dev/tools/_intent/cli.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/conflict.py', 'tools/_intent/conflict.py', True, 'templates/modules/team-gated/_intent/conflict.py', 'dev/tools/_intent/conflict.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/hooks.py', 'tools/_intent/hooks.py', True, 'templates/modules/team-gated/_intent/hooks.py', 'dev/tools/_intent/hooks.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/identity.py', 'tools/_intent/identity.py', True, 'templates/modules/team-gated/_intent/identity.py', 'dev/tools/_intent/identity.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/record_io.py', 'tools/_intent/record_io.py', True, 'templates/modules/team-gated/_intent/record_io.py', 'dev/tools/_intent/record_io.py'),
    ('module:work-intents', 'templates/modules/team-gated/_intent/shared.py', 'tools/_intent/shared.py', True, 'templates/modules/team-gated/_intent/shared.py', 'dev/tools/_intent/shared.py'),
    ('skills', 'templates/skills/_lib/board.py', 'tools/board.py', True, 'templates/skills/_lib/board.py', 'dev/tools/board.py'),
    ('module:architecture-review', 'templates/modules/team-gated/code_map.py', 'tools/code_map.py', True, 'templates/modules/team-gated/code_map.py', 'dev/tools/code_map.py'),
    ('module:incident-trackers', 'templates/modules/default-on/evolution_infer.py', 'tools/evolution_infer.py', True, 'templates/modules/default-on/evolution_infer.py', 'dev/tools/evolution_infer.py'),
    ('skills', 'templates/skills/_lib/git_read.py', 'tools/git_read.py', True, 'templates/skills/_lib/git_read.py', 'dev/tools/git_read.py'),
    ('skills', 'templates/skills/_lib/_git_read/__init__.py', 'dev/tools/_git_read/__init__.py', True, 'templates/skills/_lib/_git_read/__init__.py', 'dev/tools/_git_read/__init__.py'),
    ('skills', 'templates/skills/_lib/_git_read/paths.py', 'dev/tools/_git_read/paths.py', True, 'templates/skills/_lib/_git_read/paths.py', 'dev/tools/_git_read/paths.py'),
    ('skills', 'templates/skills/_lib/_git_read/posix.py', 'dev/tools/_git_read/posix.py', True, 'templates/skills/_lib/_git_read/posix.py', 'dev/tools/_git_read/posix.py'),
    ('skills', 'templates/skills/_lib/_git_read/windows.py', 'dev/tools/_git_read/windows.py', True, 'templates/skills/_lib/_git_read/windows.py', 'dev/tools/_git_read/windows.py'),
    ('skills', 'templates/skills/_lib/_git_read/reads.py', 'dev/tools/_git_read/reads.py', True, 'templates/skills/_lib/_git_read/reads.py', 'dev/tools/_git_read/reads.py'),
    ('skills', 'templates/skills/_lib/_git_read/hook_index.py', 'dev/tools/_git_read/hook_index.py', True, 'templates/skills/_lib/_git_read/hook_index.py', 'dev/tools/_git_read/hook_index.py'),
    ('skills', 'templates/skills/_lib/tool_startup.py', 'dev/tools/tool_startup.py', True, 'templates/skills/_lib/tool_startup.py', 'dev/tools/tool_startup.py'),
    ('skills', 'templates/skills/_lib/_session/model_selection.py', 'dev/tools/_session/model_selection.py', True, 'templates/skills/_lib/_session/model_selection.py', 'dev/tools/_session/model_selection.py'),
    ('skills', 'templates/skills/_lib/_session/environment.py', 'dev/tools/_session/environment.py', True, 'templates/skills/_lib/_session/environment.py', 'dev/tools/_session/environment.py'),
    ('module:work-intents', 'templates/modules/team-gated/intent.py', 'tools/intent.py', True, 'templates/modules/team-gated/intent.py', 'dev/tools/intent.py'),
    ('skills', 'templates/skills/_lib/meter.py', 'tools/meter.py', True, 'templates/skills/_lib/meter.py', 'dev/tools/meter.py'),
    ('skills', 'templates/skills/_lib/_meter/__init__.py', 'tools/_meter/__init__.py', True, 'templates/skills/_lib/_meter/__init__.py', 'dev/tools/_meter/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/core/__init__.py', 'tools/_meter/core/__init__.py', True, 'templates/skills/_lib/_meter/core/__init__.py', 'dev/tools/_meter/core/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/core/aggregation.py', 'tools/_meter/core/aggregation.py', True, 'templates/skills/_lib/_meter/core/aggregation.py', 'dev/tools/_meter/core/aggregation.py'),
    ('skills', 'templates/skills/_lib/_meter/core/cli.py', 'tools/_meter/core/cli.py', True, 'templates/skills/_lib/_meter/core/cli.py', 'dev/tools/_meter/core/cli.py'),
    ('skills', 'templates/skills/_lib/_meter/core/config.py', 'tools/_meter/core/config.py', True, 'templates/skills/_lib/_meter/core/config.py', 'dev/tools/_meter/core/config.py'),
    ('skills', 'templates/skills/_lib/_meter/core/delegation.py', 'tools/_meter/core/delegation.py', True, 'templates/skills/_lib/_meter/core/delegation.py', 'dev/tools/_meter/core/delegation.py'),
    ('skills', 'templates/skills/_lib/_meter/core/facts.py', 'tools/_meter/core/facts.py', True, 'templates/skills/_lib/_meter/core/facts.py', 'dev/tools/_meter/core/facts.py'),
    ('skills', 'templates/skills/_lib/_meter/core/ledger.py', 'tools/_meter/core/ledger.py', True, 'templates/skills/_lib/_meter/core/ledger.py', 'dev/tools/_meter/core/ledger.py'),
    ('skills', 'templates/skills/_lib/_meter/core/linereader.py', 'tools/_meter/core/linereader.py', True, 'templates/skills/_lib/_meter/core/linereader.py', 'dev/tools/_meter/core/linereader.py'),
    ('skills', 'templates/skills/_lib/_meter/core/pricing.py', 'tools/_meter/core/pricing.py', True, 'templates/skills/_lib/_meter/core/pricing.py', 'dev/tools/_meter/core/pricing.py'),
    ('skills', 'templates/skills/_lib/_meter/core/report.py', 'tools/_meter/core/report.py', True, 'templates/skills/_lib/_meter/core/report.py', 'dev/tools/_meter/core/report.py'),
    ('skills', 'templates/skills/_lib/_meter/core/scan.py', 'tools/_meter/core/scan.py', True, 'templates/skills/_lib/_meter/core/scan.py', 'dev/tools/_meter/core/scan.py'),
    ('skills', 'templates/skills/_lib/_meter/core/stages.py', 'tools/_meter/core/stages.py', True, 'templates/skills/_lib/_meter/core/stages.py', 'dev/tools/_meter/core/stages.py'),
    ('skills', 'templates/skills/_lib/_meter/core/summary.py', 'tools/_meter/core/summary.py', True, 'templates/skills/_lib/_meter/core/summary.py', 'dev/tools/_meter/core/summary.py'),
    ('skills', 'templates/skills/_lib/_meter/core/validation.py', 'tools/_meter/core/validation.py', True, 'templates/skills/_lib/_meter/core/validation.py', 'dev/tools/_meter/core/validation.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/__init__.py', 'tools/_meter/providers/__init__.py', True, 'templates/skills/_lib/_meter/providers/__init__.py', 'dev/tools/_meter/providers/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/antigravity/__init__.py', 'tools/_meter/providers/antigravity/__init__.py', True, 'templates/skills/_lib/_meter/providers/antigravity/__init__.py', 'dev/tools/_meter/providers/antigravity/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/antigravity/attribution.py', 'tools/_meter/providers/antigravity/attribution.py', True, 'templates/skills/_lib/_meter/providers/antigravity/attribution.py', 'dev/tools/_meter/providers/antigravity/attribution.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/antigravity/reader.py', 'tools/_meter/providers/antigravity/reader.py', True, 'templates/skills/_lib/_meter/providers/antigravity/reader.py', 'dev/tools/_meter/providers/antigravity/reader.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/antigravity/settings.py', 'tools/_meter/providers/antigravity/settings.py', True, 'templates/skills/_lib/_meter/providers/antigravity/settings.py', 'dev/tools/_meter/providers/antigravity/settings.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/claude/__init__.py', 'tools/_meter/providers/claude/__init__.py', True, 'templates/skills/_lib/_meter/providers/claude/__init__.py', 'dev/tools/_meter/providers/claude/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/claude/reader.py', 'tools/_meter/providers/claude/reader.py', True, 'templates/skills/_lib/_meter/providers/claude/reader.py', 'dev/tools/_meter/providers/claude/reader.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/codex/__init__.py', 'tools/_meter/providers/codex/__init__.py', True, 'templates/skills/_lib/_meter/providers/codex/__init__.py', 'dev/tools/_meter/providers/codex/__init__.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/codex/forks.py', 'tools/_meter/providers/codex/forks.py', True, 'templates/skills/_lib/_meter/providers/codex/forks.py', 'dev/tools/_meter/providers/codex/forks.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/codex/history.py', 'tools/_meter/providers/codex/history.py', True, 'templates/skills/_lib/_meter/providers/codex/history.py', 'dev/tools/_meter/providers/codex/history.py'),
    ('skills', 'templates/skills/_lib/_meter/providers/codex/reader.py', 'tools/_meter/providers/codex/reader.py', True, 'templates/skills/_lib/_meter/providers/codex/reader.py', 'dev/tools/_meter/providers/codex/reader.py'),
    ('skills', 'templates/skills/_lib/session.py', 'tools/session.py', True, 'templates/skills/_lib/session.py', 'dev/tools/session.py'),
    ('skills', 'templates/skills/_lib/_session/__init__.py', 'tools/_session/__init__.py', True, 'templates/skills/_lib/_session/__init__.py', 'dev/tools/_session/__init__.py'),
    ('skills', 'templates/skills/_lib/_session/encoder.py', 'tools/_session/encoder.py', True, 'templates/skills/_lib/_session/encoder.py', 'dev/tools/_session/encoder.py'),
    ('skills', 'templates/skills/_lib/_session/contained.py', 'tools/_session/contained.py', True, 'templates/skills/_lib/_session/contained.py', 'dev/tools/_session/contained.py'),
    ('skills', 'templates/skills/_lib/_session/interpreter.py', 'tools/_session/interpreter.py', True, 'templates/skills/_lib/_session/interpreter.py', 'dev/tools/_session/interpreter.py'),
    ('skills', 'templates/skills/_lib/_session/skill_copies.py', 'tools/_session/skill_copies.py', True, 'templates/skills/_lib/_session/skill_copies.py', 'dev/tools/_session/skill_copies.py'),
    ('skills', 'templates/skills/_lib/_session/end.py', 'tools/_session/end.py', True, 'templates/skills/_lib/_session/end.py', 'dev/tools/_session/end.py'),
    ('skills', 'templates/skills/_lib/_session/handoff.py', 'tools/_session/handoff.py', True, 'templates/skills/_lib/_session/handoff.py', 'dev/tools/_session/handoff.py'),
    ('skills', 'templates/skills/_lib/_session/lock.py', 'tools/_session/lock.py', True, 'templates/skills/_lib/_session/lock.py', 'dev/tools/_session/lock.py'),
    ('skills', 'templates/skills/_lib/_session/start.py', 'tools/_session/start.py', True, 'templates/skills/_lib/_session/start.py', 'dev/tools/_session/start.py'),
    ('skills', 'templates/skills/_lib/_session/git_state.py', 'tools/_session/git_state.py', True, 'templates/skills/_lib/_session/git_state.py', 'dev/tools/_session/git_state.py'),
    ('skills', 'templates/skills/_lib/_session/shared.py', 'tools/_session/shared.py', True, 'templates/skills/_lib/_session/shared.py', 'dev/tools/_session/shared.py'),
)

# Existing vendor wrapper aliases are keep-only, never additional move paths.
VENDOR_WRAPPER_ALIASES = ('CLAUDE.md', 'GEMINI.md', 'CODEX.md', 'CURSOR.md', 'COPILOT.md', 'QWEN.md')

# Recorded custom wrapper names are also keep-only; they cannot authorize a move.
RECORDED_WRAPPER_POLICY = "keep-only"
SKILL_FANOUT_ROOTS = (".agents/skills/", ".claude/skills/")

# Write E is outside the regular template lock inventory. Existing copies stay.
ONBOARDING_GUIDES = (
    ('docs/agent-team-onboarding.md', 'templates/onboarding/agent-team-onboarding.md', 'dev/modules/onboarding/agent-team-onboarding.md'),
    ('docs/dev-tour.md', 'templates/onboarding/dev-tour.md', 'dev/modules/onboarding/dev-tour.md'),
)

# Comparison evidence for the unlisted self-hosted code-map copy.
CODE_MAP_V070_COMMIT = "2f9fda2ba410077e2523547b8ef3c055257ea61d"
CODE_MAP_V070_BLOB = "a6c597921b0ec19884201ca15706b30f1784361d"
SELF_HOST_UNLISTED = (("module:architecture-review", "tools/code_map.py"),)

# Cairn source motion, distinct from adopter migration authority. Resolve the
# named overrides and installed destinations first, then ordered prefixes;
# expand against a trusted
# revision's tracked paths, not an adopter's lock or filesystem.
SOURCE_FILE_MOVES = (
    ('bootstrap/security_check.py', 'dev/release/security_check.py'),
    ('bootstrap/requirements-dev.txt', 'tests/requirements-dev.txt'),
    ('bootstrap/AST_BASELINE_RUNBOOK.md', 'release/AST_BASELINE_RUNBOOK.md'),
    ('bootstrap/REANCHOR_RUNBOOK.md', 'release/REANCHOR_RUNBOOK.md'),
    ('bootstrap/reanchor.sh', 'release/reanchor.sh'),
    ('bootstrap/reanchor-launcher.template.sh', 'release/reanchor-launcher.template.sh'),
    ('bootstrap/reanchor-values.example', 'release/reanchor-values.example'),
    ('scripts/repin.py', 'release/repin.py'),
    ('scripts/reanchor_ceremony.py', 'release/reanchor_ceremony.py'),
    ('scripts/check_release_publication.py', 'dev/release/check_release_publication.py'),
    ('scripts/check_release_test_members.py', 'dev/release/check_release_test_members.py'),
    ('tools/test_tiers.py', 'tests/tier_inventory.py'),
    ('templates/codebase-readiness-report.md', 'install/codebase-readiness-report.md'),
    ('docs/agent-team-onboarding.md', 'templates/onboarding/agent-team-onboarding.md'),
    ('docs/dev-tour.md', 'templates/onboarding/dev-tour.md'),
)
SOURCE_PREFIX_MOVES = (
    ('bootstrap/tests/', 'tests/'),
    ('bootstrap/', 'install/'),
    ('templates/phase-0/', 'install/phase-0/'),
    ('dimensions/', 'install/dimensions/'),
    ('on-ramp/', 'install/on-ramp/'),
    ('case-studies/', 'docs/case-studies/'),
    ('scripts/', 'tests/'),
    ('tools/', 'tests/'),
)
