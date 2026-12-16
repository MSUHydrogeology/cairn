# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Quality check findings and their report."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Finding:
    """One result from a static check.

    Promises:
    - Identify the check, severity, source location, and message.
    """

    sub_gate: str
    severity: str       # "fail" | "info"
    file: str           # repo-relative path; "" for sub-gate-level findings
    line: int           # 1-based; 0 if N/A
    message: str


@dataclass
class GateReport:
    """Results of the requested checks.

    Promises:
    - Keep the findings from all selected checks together.
    """

    findings: list[Finding] = field(default_factory=list)

    def add(self, *fs: Finding) -> None:
        """Promises:
        - Append the supplied findings in order.
        """
        self.findings.extend(fs)

    @property
    def failed(self) -> bool:
        """Promises:
        - Return true if any finding failed a check.
        """
        return any(f.severity == "fail" for f in self.findings)

    def by_sub(self) -> dict[str, list[Finding]]:
        """Promises:
        - Group findings by check, preserving order within each group.
        """
        out: dict[str, list[Finding]] = defaultdict(list)
        for f in self.findings:
            out[f.sub_gate].append(f)
        return dict(out)
