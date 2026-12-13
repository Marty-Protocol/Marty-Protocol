# Trust Profile — Entity Specification

**Entity:** Trust Profile
**Version:** 0.4.1
**Stability:** Stable
**Section in root spec:** §5

---

## Purpose

A Trust Profile defines **who is trusted** and **how cryptographic validation occurs**. It is the security root for all issuance and verification operations that reference it. Without a Trust Profile, credentials cannot be issued or verified.

## What It Contains

| Dimension | Description |
|-----------|-------------|
| Trust Sources | Certificate roots, DID registries, trust list URLs, or pinned issuer URLs |
| Algorithms | Accepted cryptographic signature algorithms |
| Formats | Accepted credential encoding formats |
| Revocation | Optional link to a Revocation Profile |
| Time Policy | Clock skew, freshness windows |

## Properties

### Core Fields

| Property | Type | Required | Constraint |
|----------|------|----------|------------|
| `id` | UUID | Yes | Unique |
| `organization_id` | UUID | Yes | Must reference existing organization |
| `name` | string | Yes | 1–128 characters |
| `description` | string | No | Max 1024 characters |
| `status` | string | Yes | `draft`, `active`, `suspended`, or `archived`; canonical lowercase |
| `profile_type` | TrustProfileType | Yes | See enum |
| `trust_purposes` | TrustPurpose[] | No | Explicit trust roles; absent means `CREDENTIAL_ISSUER` |
| `trust_sources` | TrustSource[] | Yes | At least one entry required |
| `allowed_issuers` | string[] | No | Explicit allowlist of issuer DID, HTTPS issuer URL, or issuer domain |
| `denied_issuers` | string[] | No | Explicit denylist of issuer DID, HTTPS issuer URL, or issuer domain |
| `allowed_algorithms` | Algorithm[] | Yes | At least one; from `validation-algorithms` enum |
| `min_key_size_rsa` | integer | No | Minimum selected RSA key size in bits; default 2048 |
| `min_key_size_ec` | integer | No | Minimum selected EC/EdDSA named-curve size in bits; default 256 |
| `require_key_usage` | boolean | No | Require CA KeyUsage presence; default `true` |
| `max_chain_depth` | integer | No | Maximum complete selected path length; default 5 |
| `allow_self_signed` | boolean | No | Admit self-issued targets for validation; default `false`; does not establish trust |
| `certificate_policy` | CertificatePolicy | Conditional | Required for governed X.509 verification; explicit pin and anchor choices |
| `supported_formats` | CredentialFormat[] | Conditional | Required for credential-issuer trust |
| `trusted_assertion_formats` | string[] | Conditional | Required for non-credential trust purposes |
| `compliance_status` | ComplianceStatus | Yes | Default `SETUP_REQUIRED` |
| `revocation_profile_id` | UUID | No | Must reference existing RevocationProfile |
| `time_policy` | TimePolicy | No | See below |
| `auto_generated` | boolean | No | Default `false` |
| `created_at` | datetime | Yes | ISO 8601; set on creation |
| `updated_at` | datetime | No | ISO 8601; updated on write |

### TrustSource Fields

| Property | Type | Required | Constraint |
|----------|------|----------|------------|
| `source_type` | TrustSourceType | Yes | From `trust-source-types` enum |
| `enabled` | boolean | No | Default `true`; a disabled source confers no authority |
| `url` | string | Conditional | HTTPS URI; required for `TRUST_LIST` and `PKD_URL`, and MAY be used as a pinned issuer URL for web-native badge issuers |
| `certificate_pem` | string | Conditional | PEM-encoded cert; required for `ROOT_CA` and `PINNED_ISSUER` when no URL |
| `issuer_did` | string | Conditional | DID URI; required for DID-based trust |
| `organization_id` | UUID/string | No | Organization scope for issuer DID resolution |
| `verification_method_ids` | DID URL[] | No | Pinned DID verification methods accepted for this issuer |
| `did_resolution` | DidResolutionPolicy | No | Resolver strategy and cache/fallback policy |
| `purposes` | TrustPurpose[] | No | Optional narrowing of profile-level purposes |
| `description` | string | No | Human-readable label |
| `registry_sync` | object | No | Explicit pull configuration for a source implementing Marty Trust Registry Sync v1 |

Exactly one of `url`, `certificate_pem`, or `issuer_did` MUST be present per TrustSource.

Entries in `allowed_issuers` and `denied_issuers` MAY be issuer DIDs, HTTPS issuer URLs, or issuer domains. Verifiers SHOULD match exact issuer identifiers and normalized aliases (for example, matching an issuer URL by its domain, or deriving the host domain from a `did:web` issuer) so badges encountered in public ecosystems such as Canvas Credentials remain trustable without requiring a second trust model.

For `PINNED_ISSUER` entries with `issuer_did`, verifiers SHOULD set `organization_id` when the issuer is managed by the relying party's tenant or platform. When `organization_id` is present, verification MUST resolve the DID through the organization's issuer identity registry before using public DID resolution. Public fallback is allowed only when `did_resolution.allow_public_fallback` is true or `resolver_type` is `PUBLIC_DID` / `ORGANIZATION_REGISTRY_WITH_PUBLIC_FALLBACK`.

`registry_sync`, when present, requires an HTTPS `url`, a `source_type` of
`TRUST_LIST` or `PKD_URL`, the protocol identifier
`MARTY_TRUST_REGISTRY_SYNC_V1`, and a refresh interval from 1 through 720
hours. The field identifies the wire contract served by the URL; it MUST NOT
be used to claim that a native ICAO PKD, EU LoTL, AAMVA, or other raw registry
format has been implemented.

In protocol version 0.4.1, URL-based `TRUST_LIST` and `PKD_URL` sources MUST
declare `registry_sync`. A URL without a supported, explicit wire adapter is
not an effective trust source and implementations MUST reject it rather than
silently treating the profile as unrestricted.

### DidResolutionPolicy Fields

| Property | Type | Default | Constraint |
|----------|------|---------|------------|
| `resolver_type` | enum | `ORGANIZATION_REGISTRY` | `ORGANIZATION_REGISTRY`, `PUBLIC_DID`, `ORGANIZATION_REGISTRY_WITH_PUBLIC_FALLBACK` |
| `allow_public_fallback` | boolean | `false` | Fail closed unless explicitly enabled |
| `cache_ttl_seconds` | integer | `300` | >= 0 |

### TimePolicy Fields

| Property | Type | Default | Constraint |
|----------|------|---------|------------|
| `clock_skew_seconds` | integer | 300 | 0–3600 |
| `require_not_before` | boolean | true | Require an authenticated credential validity start |
| `require_expiration` | boolean | true | Require an authenticated credential expiry |
| `max_credential_age_seconds` | integer | null | Positive or null |
| `require_freshness` | boolean | false | |
| `freshness_window_seconds` | integer | null | Must be set when `require_freshness` is true |

Credential validity and issuance claims MUST be authenticated by the credential's
native signature. Certificate validity MUST NOT substitute for these claims.
Setting a presence requirement to `false` does not disable checking a bound that
is present. A format adapter that cannot establish a required claim MUST return
an unsupported-policy error; it MUST NOT report the requirement as satisfied.

## Machine and attestation trust purposes

Trust Profiles may separately trust credential issuers, machine identity CAs, manufacturer endorsers, attestation verifiers, deployment authorities, and evidence signers. A trust source accepted for one purpose MUST NOT be reused for another purpose unless both purposes are explicit.

Legacy profiles without `trust_purposes` retain credential-issuer semantics and continue to require `supported_formats`. A profile with any non-credential purpose requires `trusted_assertion_formats`.

This purpose separation permits MIP to verify machine identity and attestation assertions without treating an equipment manufacturer or attestation verifier as a credential issuer.

## Constraints

1. `trust_sources` MUST NOT be empty.
2. `allowed_algorithms` MUST NOT be empty.
3. `supported_formats` MUST NOT be empty when `trust_purposes` is absent or includes `CREDENTIAL_ISSUER`; non-credential trust purposes instead require a non-empty `trusted_assertion_formats` array.
4. A Trust Profile with `compliance_status: SETUP_REQUIRED` MUST NOT be referenced by an active Flow.
5. If `revocation_profile_id` is set, the referenced RevocationProfile MUST exist in the same organization.
6. When `time_policy.require_freshness` is `true`, `time_policy.freshness_window_seconds` MUST be a positive integer.
7. DID-backed `PINNED_ISSUER` sources MUST match the credential issuer DID and, when `verification_method_ids` are present, the credential signing method/kid MUST be one of those DID URLs.
8. URL-based `TRUST_LIST` and `PKD_URL` sources MUST identify the supported wire contract through `registry_sync`.

## Validation Configuration — Normative Field Placement

Validation configuration is expressed as discrete top-level fields (`profile_type`, `allowed_algorithms`, `revocation_policy`, `time_policy`, `supported_formats`), not as a generic `validation_rules` wrapper object.

Implementations MUST NOT introduce a `validation_rules` envelope. All validation parameters must map to one of the named top-level properties. If a validation need arises that does not map to an existing property, a new top-level property MUST be added to the schema — the schema MUST NOT be extended via an opaque `validation_rules` bag.

The `profile_type` field (`ICAO` | `AAMVA` | `EUDI` | `CUSTOM`) determines the default trust anchor set and certificate chain validation rules applicable when the Trust Profile is instantiated. Implementations MUST apply profile-type-specific validation logic before evaluating the remaining fields.

### Certificate validation

The named certificate controls above and the closed
[`CertificatePolicy`](../../schemas/certificate-policy.json) object belong to the
selected Trust Profile. They MUST NOT be supplied by the credential presenter,
stored in a `Flow.extension`, or independently overridden by a verifier process
configuration. A Flow and its Presentation Policy continue to select trust
through their existing `trust_profile_id` references.

`min_key_size_rsa` and `min_key_size_ec` apply to every key in the selected path:
target, intermediate CAs, and configured anchor. Unsupported algorithms and
unrecognized curves MUST fail. `max_chain_depth` counts all certificates in that
path, including an anchor omitted by the presenter. A target that is itself the
configured anchor counts once. The ranges are 1–65535 bits and 1–255 certificates.

`require_key_usage: false` permits an absent CA KeyUsage extension. It MUST NOT
permit a present extension that is malformed or lacks `keyCertSign`, or disable
the document format's target `digitalSignature` requirement. Duplicate extension
OIDs, malformed extensions, invalid signatures, unsupported critical extensions,
and required path constraints MUST NOT become optional through these fields.

`allow_self_signed` governs admission of a self-issued target (equal issuer and
subject names) for subsequent verification. Even when true, it does not make a
presented certificate trusted. Trust MUST come from the selected profile's
authenticated sources. This legacy field name does not make equal names proof
of a valid self-signature.

`certificate_policy` has three required properties with no implicit defaults:

| Property | Values | Meaning |
|----------|--------|---------|
| `trust_anchor_validity` | `SUPPLIED_ONLY`, `ALWAYS` | Whether a configured anchor's certificate validity is enforced only when it also appears in the presented path, or also when omitted |
| `trust_anchor_constraints` | `SUPPLIED_ONLY`, `ALWAYS` | Whether certificate-form anchor constraints are enforced only when it also appears in the presented path, or also when omitted |
| `direct_pin_self_signature` | `REQUIRE`, `NOT_REQUIRED` | Whether an exactly pinned target must also verify a self-signature |

These are application choices concerning independently configured trust input;
they do not alter the required validation of path certificates described by
[RFC 5280 §6.1](https://www.rfc-editor.org/rfc/rfc5280.html#section-6.1).
`SUPPLIED_ONLY` MUST NOT disable target or intermediate validation, configured
depth/key-size limits, or malformed extension rejection for a configured anchor.

A certificate-form `PINNED_ISSUER` source identifies an exact target certificate
by its complete DER encoding. A matching subject name, issuer name, serial
number, or public key alone is not an exact certificate pin. `NOT_REQUIRED`
permits that authenticated identity pin to establish trust without treating the
certificate as its own issuer. The actual credential/document signature and all
other configured validation requirements still apply. `ROOT_CA` sources retain
their role as path anchors; a presenter cannot convert its own certificate into
either role.

Unknown fields, unsupported choices, unresolved trust sources, or a missing
`certificate_policy` MUST cause governed certificate verification to fail before
an affirmative trust result. Existing DID-only profiles remain valid documents
without this object. Consumers MUST NOT fall back from an unsupported selected
profile to a global anchor store or to their former certificate defaults.

The existing `allowed_algorithms`, `time_policy`, `revocation_policy`,
`revocation_services`, and `revocation_profile_id` remain the sources for those
decisions. Certificate policy does not duplicate or bypass them. A successful
path check alone MUST NOT be reported as a completed revocation check.

### Certificate policy binding and migration

At operation start, resolve the selected profile within the authorized
organization and purpose, and retain that exact value and its trust material
throughout verification. A later profile edit or sync MUST NOT change a running
operation's policy. Use the existing
[`VerificationProfileReference`](../../schemas/verification-profile-reference.json)
to bind the profile ID, immutable revision, and canonical content digest in the
verification evidence. The digest MUST cover the actual evaluated profile and
resolved material. An ID copied from the request is not evidence that the profile
was applied.

Where the owning service has no independent immutable revision identifier, a
content-addressed revision MAY use the 64 lowercase hexadecimal digest characters
as `version`, with `sha256:` plus those characters as `content_digest`. This is an
opaque content revision, not a new numeric version or an `updated_at` timestamp.
Only a successful validation under that bound profile may establish
`trust_profile_verified`; failed and unsupported evaluations MUST NOT do so.

Migration is explicit. Operators must review and populate the five existing
top-level scalar controls and all three `certificate_policy` choices before a
profile is used for governed certificate verification. The combination
`SUPPLIED_ONLY`, `SUPPLIED_ONLY`, `NOT_REQUIRED` preserves supplied-anchor checks
and exact-pin identity semantics; deployments requiring every configured
anchor's certificate validity and constraints must choose `ALWAYS`. A service
may translate its own known persisted legacy representation during migration,
but MUST reject ambiguous/conflicting fields and emit the canonical top-level
representation. An opaque public `validation_rules` bag remains prohibited.

See [ADR-0004](../../docs/decisions/0004-certificate-policy-owned-by-trust-profile.md)
for the ownership decision and compatibility implications.

## Cross-References

| Referencing Entity | Reference Field | Behavior |
|--------------------|-----------------|----------|
| Credential Template | `trust_profile_id` | Optional — validates issuer trust |
| Presentation Policy | `trust_profile_id` | Optional — validates credential issuer trust |
| Deployment Profile | `trust_profile_id` | Required — validates credentials at this deployment |
| Flow | `trust_profile_id` | Required — root of trust for the flow |

## Lifecycle

Lifecycle state and compliance state are separate. Implementations MUST emit
the lifecycle `status` exactly as a lowercase value from the schema. A newly
created profile is `draft`; successful activation changes it to `active`.

```text
draft -> active -> suspended -> active
  +-------------------------------> archived
```

Compliance state is evaluated independently:

```
SETUP_REQUIRED → (configure trust_sources + algorithms) → COMPLIANT
COMPLIANT      → (trust source expires)                 → NEEDS_ATTENTION
NEEDS_ATTENTION → (updated)                             → COMPLIANT
```

## Examples

### Minimal Trust Profile (AAMVA MDL)

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "organization_id": "org-001",
  "name": "AAMVA mDL Trust",
  "status": "active",
  "profile_type": "AAMVA",
  "trust_sources": [
    {
      "source_type": "TRUST_LIST",
      "url": "https://trust-list.aamva.org/current",
      "description": "AAMVA IACA trust list"
    }
  ],
  "allowed_algorithms": ["ES256", "ES384"],
  "supported_formats": ["MDOC"],
  "compliance_status": "COMPLIANT",
  "created_at": "2026-03-11T00:00:00Z"
}
```

## See Also

- Root specification: [§5 Trust Profile](../../SPECIFICATION.md#5-trust-profile)
- Schema: [../../schemas/trust-profile.json](../../schemas/trust-profile.json)
- Enums: [../../enums/trust-source-types.json](../../enums/trust-source-types.json), [../../enums/validation-algorithms.json](../../enums/validation-algorithms.json)
- Design decisions: [DESIGN.md](./DESIGN.md)
