# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Consent fields specific to conversation logs."""

import re

from . import CONVERSATION_LOG_FILENAME
from ...core.config import (
    ATTRIBUTION_LEAD_FACTOR, MAX_ATTRIBUTION_BYTES, MAX_ATTRIBUTION_ENTRIES,
    windows_component,
)

_LOG_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.jsonl\Z")
_CACHE_READ_FIELD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
_ANTIGRAVITY_EXCLUDED_FIELDS = frozenset({
    "input_tokens", "output_tokens", "created_at", "type", "model",
    "conversationId", "conversation_id", "usage",
})


def validate_settings(ag):
    """Check the optional conversation reader settings.

    Promises:
    - Reject unknown fields, unsafe names and limits above the shared allowances.
    - Fill defaults for absent settings and preserve a disabled cache field.
    """
    ag_defaults = {
        "log_filename": CONVERSATION_LOG_FILENAME,
        "cache_read_field": "cache_read_tokens",
        "lead_factor": ATTRIBUTION_LEAD_FACTOR,
        "max_bytes": MAX_ATTRIBUTION_BYTES,
        "max_entries": MAX_ATTRIBUTION_ENTRIES,
    }
    allowed_ag = {"log_filename", "cache_read_field", "lead_factor",
                  "max_bytes", "max_entries"}
    if type(ag) is not dict or set(ag) - allowed_ag:
        raise ValueError
    if "log_filename" in ag:
        filename = ag["log_filename"]
        if (not isinstance(filename, str)
                or not _LOG_FILENAME_RE.fullmatch(filename)):
            raise ValueError
        windows_component(filename)
        ag_defaults["log_filename"] = filename
    if "cache_read_field" in ag:
        field = ag["cache_read_field"]
        if field is not None:
            if (not isinstance(field, str)
                    or not _CACHE_READ_FIELD_RE.fullmatch(field)
                    or field in _ANTIGRAVITY_EXCLUDED_FIELDS):
                raise ValueError
        ag_defaults["cache_read_field"] = field
    if "lead_factor" in ag:
        lf = ag["lead_factor"]
        if type(lf) is not int or lf < 2 or lf > 1_000:
            raise ValueError
        ag_defaults["lead_factor"] = lf
    if "max_bytes" in ag:
        mb = ag["max_bytes"]
        if type(mb) is not int or mb < 1 or mb > MAX_ATTRIBUTION_BYTES:
            raise ValueError
        ag_defaults["max_bytes"] = mb
    if "max_entries" in ag:
        me = ag["max_entries"]
        if type(me) is not int or me < 1 or me > MAX_ATTRIBUTION_ENTRIES:
            raise ValueError
        ag_defaults["max_entries"] = me
    return ag_defaults
