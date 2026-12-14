# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Decode token records and launch evidence from conversation logs."""

import re
from datetime import datetime, timezone
from pathlib import PurePosixPath

from . import NAME
from ...core.config import cache_read_marker, checked_counter, identity_digest, safe_alias, checked_timestamp
from ...core.facts import FactReader, event_record, short_session_digest, usage_values
from ...core.linereader import canonical_uuid
from ...core.pricing import unknown_kinds
from ...core.stages import run_key_from_raw, scoped_run_key, utc_stamp


def _usage(record, *, cache_read_field=None):  # vendor-ok: normalize the supported input protocol
    """The kinds of one antigravity token record, or None when it holds neither token field.

    One field, or a number that is not a non-negative whole number (a boolean
    included), raises ValueError. Both cache kinds stay unknown (None) unless a
    configured `cache_read_field` is present on the record.
    """
    names = ("input_tokens", "output_tokens")
    present = [name in record for name in names]
    if not any(present):
        return None
    if not all(present):
        raise ValueError
    kinds = unknown_kinds()
    kinds["fresh_input"] = checked_counter(record["input_tokens"])
    kinds["output"] = checked_counter(record["output_tokens"])
    if cache_read_field is not None and cache_read_field in record:
        kinds["cache_read"] = checked_counter(record[cache_read_field])
    return kinds


def _conversation_id(conversation, relative=None):  # vendor-ok: the conversation a log belongs to
    """The canonical conversation id of a batch, or None when there is no usable one.

    The `conversation` keyword (synthetic lines) wins; otherwise the id is the
    second part of the stream's relative path (`brain/<id>/...`).
    """
    value = conversation
    if value is None and isinstance(relative, str):
        parts = PurePosixPath(relative).parts
        value = parts[1] if len(parts) >= 2 else None
    try:
        return canonical_uuid(value)
    except (ValueError, TypeError):
        return None


def _attribution(entry):  # vendor-ok: one conversation's attribution
    """A conversation's attribution, `(project alias, None)` or `(None, reason)`; else ValueError."""
    if not isinstance(entry, tuple) or len(entry) != 2:
        raise ValueError
    alias, reason = entry
    if (alias is None) == (reason is None):
        raise ValueError
    if alias is not None:
        safe_alias(alias)
    elif not isinstance(reason, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", reason):
        raise ValueError
    return alias, reason


def conversation_key(conversation):
    """Promises:
    - Return the digest of a valid conversation ID, or None for an invalid one.
    """
    identity = _conversation_id(conversation)
    return identity_digest(NAME, identity) if identity is not None else None


class Reader(FactReader):
    """Promises:
    - Read conversation replies with a complete token record and known time.
    """

    def __init__(self, batch):
        """Promises:
        - Identify the conversation from this batch alone and start without a parent.
        """
        super().__init__(batch)
        self.identity = _conversation_id(batch.conversation, batch.relative)
        self.parent = self.started = self.model = None

    def decode(self, record, ordinal, *, replay):
        """Promises:
        - Read parent evidence only from the first message.
        - Emit a reply only for the identified conversation and preserve its
          recorded model or the most recent named model in the conversation.
        - Mark an absent configured cache-read field without guessing a count.
        """
        if ordinal == 1 and self.identity is not None:
            self._read_parent(record)
        if replay:
            return
        batch = self.batch
        cache_read_field = batch.cache_read_field
        # A reply needs both token fields and a zone-aware time.
        try:
            kinds = _usage(record, cache_read_field=cache_read_field)
            if kinds is not None:
                timestamp = checked_timestamp(record.get("created_at"))
                if "model" in record:
                    model = safe_alias(record["model"])
                    model_provenance = "usage_record"
                    effective_model = model
                    self.model = model
                else:
                    model = self.model
                    model_provenance = "unknown" if model is None else "selected_context"
                    effective_model = None
        except (ValueError, TypeError, OverflowError):
            batch.issues.add("invalid_record")
            return
        if kinds is None:
            if usage_values(record):
                batch.issues.add("unsupported_usage_contract")
            return
        if self.identity is None:
            batch.issues.add("invalid_record")
            return
        if any(name in record and record[name] != self.identity
               for name in ("conversationId", "conversation_id")):
            batch.issues.add("conflicting_binding")
            return
        attribution = batch.attribution
        try:
            folder_alias, folder_reason = _attribution(
                attribution.get(self.identity) if isinstance(attribution, dict) else None)
        except ValueError:
            batch.issues.add("invalid_record")
            return
        reasons = set()
        if cache_read_field is not None and kinds["cache_read"] is None:
            reasons.add(cache_read_marker(cache_read_field))
        # Treat different spellings of the same instant as one reply.
        instant = datetime.fromisoformat(timestamp).astimezone(timezone.utc).isoformat()
        event_key = identity_digest(NAME, self.identity, instant, kinds["fresh_input"], kinds["output"])
        bound = None
        if folder_alias is None:
            reasons.add(folder_reason)
        else:
            if batch.approved:
                bound = next((item for item in batch.projects if item["alias"] == folder_alias), None)
            if bound is None:
                reasons.add("project_path_unapproved")
        run_key = run_key_from_raw(self.identity)
        run_kind = ("unknown" if run_key is None
                    else "subagent" if self.parent is not None else "session")
        candidate = event_record(
            tool=NAME, event_key=event_key, aliases=batch.aliases,
            thread=self.identity, session=self.identity,
            session_digest=short_session_digest(self.identity),
            timestamp=timestamp, time_known=True, kinds=kinds, reasons=reasons,
            model=model, model_provenance=model_provenance, effective_model=effective_model,
            project_alias=bound["alias"] if bound else None,
            project_state="current_local_verified" if bound else "unknown",
            ownership="proven" if bound else "unknown",
            run_key=run_key, run_kind=run_kind,
            run_scope=scoped_run_key(NAME, "conversation", self.identity))
        if self.parent is not None and candidate["run_scope"] is not None:
            candidate["delegation"] = {"parent_scope": self.parent, "started_at": self.started}
        batch.candidates.append((candidate, ordinal))

    def _read_parent(self, record):
        content = record.get("content")
        found = re.search(r"\[Message\][^\n]*? sender=([0-9A-Fa-f-]{36})",
                          content if isinstance(content, str) else "")
        try:
            parent = canonical_uuid(found.group(1)) if found else None
            self.started = utc_stamp(record.get("created_at"))
        except (ValueError, TypeError, OverflowError):
            parent = None
        if parent not in (None, self.identity):
            self.parent = scoped_run_key(NAME, "conversation", parent)
