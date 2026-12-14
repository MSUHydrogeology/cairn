# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Prices: the project price file, model tiers and the weighting of tokens.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction
from decimal import Decimal
from pathlib import Path

from .config import (
    MAX_CONFIG_BYTES,
    MAX_COUNTER,
    Unavailable,
    read_account_json,
    reject_constant,
    safe_alias,
    unique_object,
)


# The form of a price table's version label.
RATIO_VERSION_FORM = re.compile(r"cairn-api-token-index/[0-9]{4}-[0-9]{2}-[0-9]{2}")


def fraction_text(value):
    """Promises:
    - Render a token ratio as decimal text and preserve an unknown value.
    """
    if value is None:
        return None
    decimal = Decimal(value.numerator) / Decimal(value.denominator)
    return format(decimal, "f")
MODELS_CONFIG_SCHEMA = "cairn-meter-models/1"
DEFAULT_MODELS_TIERS = ("high", "medium", "low")
MAX_MODELS_ENTRIES = 128
MAX_MODEL_PREFIXES = 32
MAX_TIER_RULES = 128
MAX_TIER_COUNT = 32
_TIER_NAME_RE = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
_RESERVED_TIERS = frozenset({"unknown", "unspecified"})
_SEGMENT_RE = re.compile(r"[a-z0-9]{1,32}\Z")


def _parse_ratio_weight(pair):
    if type(pair) is not list or len(pair) != 2:
        raise ValueError
    num, den = pair
    if (type(num) is not int or type(den) is not int
            or num < 0 or num > MAX_COUNTER or den < 1 or den > MAX_COUNTER):
        raise ValueError
    return [num, den]


def _check_non_overlapping_prefixes(prefixes):
    if len(prefixes) != len(set(prefixes)):
        raise ValueError
    ordered = sorted(prefixes)
    for left, right in zip(ordered, ordered[1:]):
        if right.startswith(left):
            raise ValueError


class _ModelsConfigRefused(Unavailable):
    def __init__(self, part):
        self.part = part
        super().__init__("config_invalid")


def validate_models_config_bytes(raw):
    """Promises:
    - Read bounded price settings and identify the part refused for an invalid file.
    """
    part = "file"
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_CONFIG_BYTES:
            raise ValueError
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=reject_constant)
        required = {"schema", "ratio_version", "models"}
        optional = {"tiers", "tier_rules"}
        if (type(value) is not dict or not required <= set(value)
                or set(value) - required - optional):
            raise ValueError
        part = "schema"
        if value["schema"] != MODELS_CONFIG_SCHEMA:
            raise ValueError
        part = "ratio_version"
        ratio_version = value["ratio_version"]
        if (not isinstance(ratio_version, str)
                or not RATIO_VERSION_FORM.fullmatch(ratio_version)):
            raise ValueError
        part = "tiers"
        if "tiers" in value:
            raw_tiers = value["tiers"]
            if (type(raw_tiers) is not list
                    or not 1 <= len(raw_tiers) <= MAX_TIER_COUNT):
                raise ValueError
            tiers = []
            for item in raw_tiers:
                if (not isinstance(item, str)
                        or not _TIER_NAME_RE.fullmatch(item)
                        or item in _RESERVED_TIERS):
                    raise ValueError
                tiers.append(item)
            if len(tiers) != len(set(tiers)):
                raise ValueError
        else:
            tiers = list(DEFAULT_MODELS_TIERS)
        tier_set = frozenset(tiers)
        part = "models"
        raw_models = value["models"]
        if type(raw_models) is not dict or len(raw_models) > MAX_MODELS_ENTRIES:
            raise ValueError
        models = {}
        all_model_prefixes = []
        model_req = {"fresh_input", "cache_read", "output", "cache_write_mode"}
        model_opt = {"cache_write_5m", "cache_write_1h", "long_prompt", "tier", "prefixes"}
        lp_req = {"over_tokens", "fresh_input", "cache_read", "output"}
        lp_opt = {"cache_write_5m", "cache_write_1h"}
        for raw_name, spec in raw_models.items():
            name = safe_alias(raw_name)
            if (type(spec) is not dict or not model_req <= set(spec)
                    or set(spec) - model_req - model_opt):
                raise ValueError
            mode = spec["cache_write_mode"]
            if mode not in {"ttl_split", "unbilled"}:
                raise ValueError

            def _parse_level(src, check_over=False):
                out = {
                    "fresh_input": _parse_ratio_weight(src["fresh_input"]),
                    "cache_read": _parse_ratio_weight(src["cache_read"]),
                    "output": _parse_ratio_weight(src["output"]),
                }
                if check_over:
                    over = src["over_tokens"]
                    if type(over) is not int or over < 1 or over > MAX_COUNTER:
                        raise ValueError
                    out["over_tokens"] = over
                if mode == "ttl_split":
                    if "cache_write_5m" not in src or "cache_write_1h" not in src:
                        raise ValueError
                    out["cache_write_5m"] = _parse_ratio_weight(src["cache_write_5m"])
                    out["cache_write_1h"] = _parse_ratio_weight(src["cache_write_1h"])
                else:
                    if (src.get("cache_write_5m") is not None
                            or src.get("cache_write_1h") is not None):
                        raise ValueError
                    out["cache_write_5m"] = None
                    out["cache_write_1h"] = None
                return out

            normalized_entry = _parse_level(spec)
            normalized_entry["cache_write_mode"] = mode
            if "long_prompt" in spec:
                lp = spec["long_prompt"]
                if (type(lp) is not dict or not lp_req <= set(lp)
                        or set(lp) - lp_req - lp_opt):
                    raise ValueError
                normalized_entry["long_prompt"] = _parse_level(lp, check_over=True)
            if "tier" in spec:
                tier = spec["tier"]
                if not isinstance(tier, str) or tier not in tier_set:
                    raise ValueError
                normalized_entry["tier"] = tier
            if "prefixes" in spec:
                raw_prefixes = spec["prefixes"]
                if (type(raw_prefixes) is not list
                        or len(raw_prefixes) > MAX_MODEL_PREFIXES):
                    raise ValueError
                prefixes = [safe_alias(prefix) for prefix in raw_prefixes]
                normalized_entry["prefixes"] = prefixes
                all_model_prefixes.extend(prefixes)
            models[name] = normalized_entry
        _check_non_overlapping_prefixes(all_model_prefixes)
        if any(prefix in models for prefix in all_model_prefixes):
            raise ValueError
        part = "tier_rules"
        tier_rules = []
        if "tier_rules" in value:
            raw_rules = value["tier_rules"]
            if type(raw_rules) is not list or len(raw_rules) > MAX_TIER_RULES:
                raise ValueError
            rule_prefixes = []
            rule_segments = set()
            forbidden_segments = tier_set | _RESERVED_TIERS
            for rule in raw_rules:
                if type(rule) is not dict:
                    raise ValueError
                tier = rule.get("tier")
                if not isinstance(tier, str) or tier not in tier_set:
                    raise ValueError
                if set(rule) == {"prefix", "tier"}:
                    prefix = safe_alias(rule["prefix"])
                    rule_prefixes.append(prefix)
                    tier_rules.append({"prefix": prefix, "tier": tier})
                elif set(rule) == {"segment", "tier"}:
                    segment = rule["segment"]
                    if (not isinstance(segment, str)
                            or not _SEGMENT_RE.fullmatch(segment)
                            or segment in forbidden_segments
                            or segment in rule_segments):
                        raise ValueError
                    rule_segments.add(segment)
                    tier_rules.append({"segment": segment, "tier": tier})
                else:
                    raise ValueError
            _check_non_overlapping_prefixes(rule_prefixes)
        return {
            "schema": MODELS_CONFIG_SCHEMA,
            "ratio_version": ratio_version,
            "tiers": tiers,
            "models": models,
            "tier_rules": tier_rules,
        }
    except (Unavailable, ValueError, TypeError, KeyError, UnicodeError, RecursionError,
            OverflowError, AttributeError):
        raise _ModelsConfigRefused(part) from None


def _read_project_models(project):
    """Read one project's own price file, `dev/.cairn/meter-models.json`, never through a link.

    Returns `(weights, status, refused_part)`. Status is `"ok"`, `"absent"` (no file) or `"refused"`
    (a link at the project folder, `dev`, `dev/.cairn` or the file, a path that does
    not resolve to itself, an oversized, linked-twice, invalid file or one that
    sets how logs are read). Only a refusal has a part name.
    """
    root = Path(project["path"])
    target = root / "dev" / ".cairn" / "meter-models.json"
    try:
        raw = read_account_json(target, MAX_CONFIG_BYTES, missing_ok=True,
                                 reason="config_invalid", root=root)
        if raw is None:
            return None, "absent", None
        return validate_models_config_bytes(raw), "ok", None
    except _ModelsConfigRefused as exc:
        return None, "refused", exc.part
    except (Unavailable, OSError, ValueError):
        return None, "refused", "file"


def load_project_models(config, *, refused_parts=None):
    """Return `(weights_by_alias, status_by_alias)` for every consented project.

    When supplied, `refused_parts` records the part name by refused project alias.

    Promises:
    - Each project's weights come only from that project's own file, found by
      its consent path; no other file, account file or built-in table applies.
    - A project with no file or a refused file has `None` weights: its usage is
      counted and its weighted tokens are `unknown`, never zero.
    """
    weights, status = {}, {}
    for project in config["projects"]:
        alias = project["alias"]
        weights[alias], status[alias], part = _read_project_models(project)
        if refused_parts is not None and part is not None:
            refused_parts[alias] = part
    return weights, status


def models_for(book, project_alias):
    """Promises:
    - Use only the named project’s model prices, leaving a missing price book unknown.
    """
    if not book or project_alias is None:
        return None
    return book.get(project_alias)


_EVENT_KIND_NAMES = ("fresh_input", "cache_read", "cache_write", "output")


def unknown_kinds():
    """Promises:
    - Return a fresh set of token counts with all four kinds unknown.
    """
    return {name: None for name in _EVENT_KIND_NAMES}


def _lookup_model_weights(model, models_config):
    """Return configured weight spec for `model`, failing ambiguous prefix matches closed."""
    if models_config is None or model is None:
        return None
    models = models_config["models"]
    exact = models.get(model)
    if exact is not None:
        return exact
    matches = [
        entry
        for entry in models.values()
        if any(model.startswith(prefix) for prefix in entry.get("prefixes", ()))
    ]
    return matches[0] if len(matches) == 1 else None


def resolve_model_tier(model, models_config):
    """Promises:
    - Resolve the configured model tier and return unknown for absent or ambiguous matches.
    """
    if models_config is None or model is None:
        return "unknown"
    models = models_config["models"]
    exact = models.get(model)
    if exact is not None:
        tier = exact.get("tier")
        if tier is not None:
            return tier
    else:
        prefix_tiers = [
            entry["tier"]
            for entry in models.values()
            if entry.get("tier") is not None
            and any(model.startswith(prefix) for prefix in entry.get("prefixes", ()))
        ]
        if len(prefix_tiers) > 1:
            return "unknown"
        if len(prefix_tiers) == 1:
            return prefix_tiers[0]
    rules = models_config.get("tier_rules", ())
    rule_prefix_matches = [
        rule["tier"]
        for rule in rules
        if "prefix" in rule and model.startswith(rule["prefix"])
    ]
    if len(rule_prefix_matches) > 1:
        return "unknown"
    if len(rule_prefix_matches) == 1:
        return rule_prefix_matches[0]
    segments = {part.lower() for part in model.split("-") if part}
    rule_segment_matches = [
        rule["tier"]
        for rule in rules
        if "segment" in rule and rule["segment"] in segments
    ]
    if len(rule_segment_matches) == 1:
        return rule_segment_matches[0]
    return "unknown"


def has_unknown_kind(event, models_config=None):
    """Promises:
    - Count missing token kinds as unknown except for explicitly unbilled cache writes.
    """
    model = event["effective_model"]
    if model is None and event["model_provenance"] == "selected_context":
        model = event["model"]
    weights = _lookup_model_weights(model, models_config)
    unbilled = weights is not None and weights["cache_write_mode"] == "unbilled"
    return any(value is None and not (unbilled and name == "cache_write")
               for name, value in event["kinds"].items())


def weighted_reference_tokens(event, models_config=None):
    """Promises:
    - Apply the selected project prices to known counts, preserving unknown costs.
    """
    model = event["effective_model"]
    if model is None and event["model_provenance"] == "selected_context":
        model = event["model"]
    weights = _lookup_model_weights(model, models_config)
    if weights is None:
        return {name: None for name in (*_EVENT_KIND_NAMES, "total")}
    kinds = event["kinds"]
    level = weights
    long_level = weights.get("long_prompt")
    if long_level is not None:
        counts = [kinds["fresh_input"], kinds["cache_read"]]
        if weights["cache_write_mode"] == "ttl_split":
            counts.append(kinds["cache_write"])
        if None in counts:
            return {name: None for name in (*_EVENT_KIND_NAMES, "total")}
        if sum(counts) > long_level["over_tokens"]:
            level = long_level
    components = {}
    for name in ("fresh_input", "cache_read", "output"):
        weight = level[name]
        count = kinds[name]
        components[name] = None if weight is None or count is None else (
            Fraction(*weight) * count)
    writes = kinds["cache_write"]
    if weights["cache_write_mode"] == "unbilled":
        if (writes in (None, 0)
                and all(kinds[name] is not None
                        for name in ("fresh_input", "cache_read", "output"))):
            components["cache_write"] = Fraction(0)
        else:
            components["cache_write"] = None
    elif writes is None:
        components["cache_write"] = None
    elif writes == 0:
        components["cache_write"] = Fraction(0)
    else:
        ttl = event["cache_write_ttl"]
        if ttl["five_minute"] is None:
            components["cache_write"] = None
        else:
            short, long = level["cache_write_5m"], level["cache_write_1h"]
            if short is None or long is None:
                components["cache_write"] = None
            else:
                components["cache_write"] = (
                    Fraction(*short) * ttl["five_minute"]
                    + Fraction(*long) * ttl["one_hour"])
    total = (None if any(value is None for value in components.values())
             else sum(components.values(), Fraction(0)))
    return {name: fraction_text(value) for name, value in
            {**components, "total": total}.items()}
