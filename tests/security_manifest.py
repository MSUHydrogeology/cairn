# SPDX-License-Identifier: MIT
"""The security test family, named file by file with an owner and a reason.

``SECURITY_FAMILY`` is the Mac release check's required set. Each member needs
one passing case. A member may skip only a test whose own ``native`` mark names
the other host, read by ``dev/release/check_release_test_members.py``. Any other
skip, and every xfail or xpass, fails the release check.

Promises:
- ``SECURITY_FAMILY`` is the single file-by-file membership and rationale source for the security suite.
"""

from __future__ import annotations

#: ``filename -> (owner, reason)``.  Owner is the surface the file defends, not
#: a person: this repository has one maintainer, and naming them would date.
SECURITY_FAMILY: dict[str, tuple[str, str]] = {
    "test_api_access_security.py": (
        "api-access module",
        "Shipped module that mediates outbound API credentials in an adopter "
        "tree.",
    ),
    "test_default_security_stance.py": (
        "default posture",
        "Asserts what an adopter gets before they configure anything -- the "
        "stance that applies to every install that never tunes it.",
    ),
    "test_portable_security_sweeps.py": (
        "portable-sweep trust root",
        "Resolves and executes a host `gitleaks` binary; AGENTS.md names it a "
        "high-risk executable trust root.",
    ),
    "test_security_capability_install.py": (
        "capability install",
        "Which security files the project receives and which checks it selected.",
    ),
    "test_security_check.py": (
        "release gate entry point",
        "dev/release/security_check.py itself -- the command the release ceremony "
        "runs. Unchanged by the split, and the reason the split is safe.",
    ),
    "test_security_finding_confidentiality.py": (
        "finding disclosure",
        "Governs what a security finding may reveal in a shared record.",
    ),
    "test_security_leaf.py": (
        "leaf module",
        "Smallest shipped security surface; included so the family is defined "
        "by kind and not by size.",
    ),
    "test_security_lint.py": (
        "Bandit gate",
        "The Bandit scan over the engine package and the shipped .py surface.",
    ),
    "test_security_net.py": (
        "security-net engine",
        "One installed network engine shared by the API and website commands.",
    ),
    "test_security_stack.py": (
        "composed stack",
        "How the shared audit coordinates content, integrity and Python checks.",
    ),
    "test_security_verification.py": (
        "verification activation",
        "security.py verify local -- whether the shipped verification "
        "actually runs in an adopter tree.",
    ),
    "test_skills_security.py": (
        "skills read-path",
        "The skills fan-out symlink self-heal, which writes into the adopter's "
        "tree.",
    ),
    "test_web_hosting_security.py": (
        "web-hosting module",
        "Shipped module governing an adopter's hosting surface.",
    ),
}
