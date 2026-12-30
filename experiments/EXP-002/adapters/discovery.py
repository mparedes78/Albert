"""Provider-neutral normalization utilities for EXP-002 Phase B."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

STATUSES = {"known", "unknown", "unavailable", "unsupported", "error", "conflict"}


def utcnow():
    return datetime.now(timezone.utc)


def stamp(value):
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class Probe:
    data: Any = field(repr=False)
    started: datetime
    finished: datetime
    status: str = "known"
    reason: str = ""
    version: str = "unknown"

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError("invalid result status")
        if self.started.utcoffset() != timedelta(0) or self.finished.utcoffset() != timedelta(0):
            raise ValueError("UTC timestamps required")
        if self.finished < self.started:
            raise ValueError("invalid provider window")
        if self.status != "known" and (self.data is not None or not self.reason):
            raise ValueError("non-known result requires reason and null data")


@dataclass(frozen=True)
class Field:
    value: Any = None
    status: str = "known"
    reason: str = ""


def absent(status="unknown", reason="not-reported"):
    return Field(None, status, reason)


def number(value, multiplier=1):
    if value is None:
        return absent()
    if type(value) is bool:
        return absent("error", "malformed-integer")
    try:
        text = str(value)
        if not text.isascii() or not text.isdecimal():
            raise ValueError
        n = int(text)
        return Field(n * multiplier)
    except (ValueError, TypeError):
        return absent("error", "malformed-integer")


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 256 or any(ord(c) < 32 for c in value):
        return absent("unknown", "missing-or-invalid-label")
    return Field(value.strip())


def read_field(probe, field):
    if probe.status != "known":
        return absent(probe.status, probe.reason)
    if not isinstance(probe.data, dict):
        return absent("error", "malformed-provider-result")
    return probe.data.get(field)


def sourced(probe, parser, key):
    value = read_field(probe, key)
    return value if isinstance(value, Field) else parser(value)


@dataclass
class Fragment:
    entities: list = field(default_factory=list)
    providers: list = field(default_factory=list)
    observations: list = field(default_factory=list)
    # Sensitive identity matching input is held separately from serialization.
    private_device_ids: dict = field(default_factory=dict, repr=False)

    def provider(self, provider_id, scope, probe):
        self.providers.append({
            "id": provider_id, "version": probe.version, "status": probe.status,
            "scope": scope, "started_at": stamp(probe.started),
            "finished_at": stamp(probe.finished), "evidence_ref": provider_id + "-evidence",
        })

    def observe(self, subject, scope, metric, category, unit, provider_id, probe, field, source_field=None, source_unit=None):
        result = {
            "subject_id": subject, "scope": scope, "metric": metric,
            "category": category, "unit": unit, "provider_id": provider_id,
            "status": field.status, "value": field.value,
            "observed_at": stamp(probe.finished), "provenance": "observed",
            "evidence_ref": provider_id + "-evidence",
        }
        if category == "dynamic":
            result["valid_until"] = stamp(probe.finished + timedelta(seconds=30))
        if field.status != "known":
            result["reason_code"] = field.reason
        if source_field:
            result["source_field"] = source_field
        if source_unit:
            result["source_unit"] = source_unit
        self.observations.append(result)
