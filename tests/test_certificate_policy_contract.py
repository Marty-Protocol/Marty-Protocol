"""TrustProfile owns explicit certificate policy; arbitrary wrappers are rejected."""

from __future__ import annotations

import copy
import json

import pytest
from jsonschema import ValidationError

from .helpers import REPO_ROOT, validate_instance


SCHEMA = REPO_ROOT / "schemas/trust-profile.json"
CERTIFICATE_POLICY_SCHEMA = REPO_ROOT / "schemas/certificate-policy.json"
POLICY = {
    "trust_anchor_validity": "SUPPLIED_ONLY",
    "trust_anchor_constraints": "ALWAYS",
    "direct_pin_self_signature": "NOT_REQUIRED",
}


def profile() -> dict:
    result = json.loads(
        (REPO_ROOT / "conformance/valid/trust-profile.json").read_text()
    )
    result.update(
        min_key_size_rsa=2048,
        min_key_size_ec=256,
        require_key_usage=True,
        max_chain_depth=5,
        allow_self_signed=False,
        certificate_policy=copy.deepcopy(POLICY),
    )
    return result


def test_named_certificate_fields_are_part_of_the_existing_trust_profile() -> None:
    validate_instance(SCHEMA, profile())


def test_disabled_source_is_preserved_as_explicit_configuration() -> None:
    candidate = profile()
    candidate["trust_sources"][0]["enabled"] = False
    validate_instance(SCHEMA, candidate)
    candidate["trust_sources"][0]["enabled"] = "false"
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


def test_credential_time_presence_is_explicit_and_closed() -> None:
    candidate = profile()
    candidate["time_policy"] = {
        "clock_skew_seconds": 30,
        "require_not_before": False,
        "require_expiration": False,
        "require_freshness": False,
    }
    validate_instance(SCHEMA, candidate)
    candidate["time_policy"]["require_expiration"] = "false"
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


@pytest.mark.parametrize("field", POLICY)
def test_each_certificate_policy_choice_must_be_explicit(field: str) -> None:
    candidate = profile()
    del candidate["certificate_policy"][field]
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


@pytest.mark.parametrize("field", POLICY)
def test_unsupported_certificate_policy_values_are_not_silently_ignored(field: str) -> None:
    candidate = profile()
    candidate["certificate_policy"][field] = "DISABLED"
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


def test_certificate_policy_is_closed_and_not_an_opaque_validation_bag() -> None:
    candidate = profile()
    candidate["certificate_policy"]["skip_signature_verification"] = True
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)

    candidate = profile()
    candidate["validation_rules"] = {"max_chain_depth": 255}
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


@pytest.mark.parametrize(
    ("field", "invalid"),
    [
        ("min_key_size_rsa", 0),
        ("min_key_size_ec", 65536),
        ("max_chain_depth", 0),
        ("max_chain_depth", 256),
        ("require_key_usage", "false"),
        ("allow_self_signed", 1),
    ],
)
def test_certificate_controls_reject_invalid_types_and_bounds(field: str, invalid: object) -> None:
    candidate = profile()
    candidate[field] = invalid
    with pytest.raises(ValidationError):
        validate_instance(SCHEMA, candidate)


def test_legacy_noncertificate_profiles_remain_valid_documents() -> None:
    candidate = profile()
    del candidate["certificate_policy"]
    validate_instance(SCHEMA, candidate)


def test_generated_bindings_publish_a_typed_certificate_policy() -> None:
    expected = {
        "reference/python/mip_types/models.py": "certificate_policy: CertificatePolicy | None",
        "reference/rust/src/models.rs": "pub certificate_policy: Option<CertificatePolicy>",
        "reference/typescript/src/models.ts": "certificate_policy?: CertificatePolicy",
    }
    for path, declaration in expected.items():
        assert declaration in (REPO_ROOT / path).read_text()
    validate_instance(CERTIFICATE_POLICY_SCHEMA, POLICY)
