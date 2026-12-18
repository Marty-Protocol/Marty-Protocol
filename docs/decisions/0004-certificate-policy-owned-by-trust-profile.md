# ADR-0004: Certificate policy is owned by the selected Trust Profile

**Date:** 2026-12-13  
**Status:** Proposed  
**Deciders:** Protocol and verification maintainers  
**Tags:** security, schema, trust, verification

## Context

The runtime's named key-size, KeyUsage, path-depth, and self-issued-target
controls need an explicit protocol contract. Certificate validators also need
defined handling of configured certificate-form anchors and exact target pins.
An independent verifier configuration would allow a Flow's declared trust to
diverge from the policy actually used for certificate verification.

## Decision

Keep the existing scalar controls at the top level of `TrustProfile`. Add one
closed, typed `certificate_policy` property for the three remaining anchor/pin
choices. Require explicit choices before governed X.509 verification. Keep the
existing flow/presentation references, trust sources, algorithm policy, time
policy, and revocation configuration as their owners.

Bind each operation to the actual selected profile and material using the
existing `VerificationProfileReference`. Emit positive profile evidence only
after verification under that exact binding succeeds.

## Rationale

This follows the Trust Profile rule that validation parameters are named schema
properties and cannot be an opaque `validation_rules` envelope. Protocol
adapters can compile the same policy into their validator without exposing
library-specific settings or changing trust when a profile is synchronized.

## Alternatives considered

| Alternative | Reason not selected |
|-------------|---------------------|
| Independent process settings | Can disagree with the Flow's declared trust |
| Opaque validation wrapper or Flow extension | Hides unsupported fields and has no portable validation contract |
| Implicit compatibility defaults for the new choices | Makes a missing migration indistinguishable from an intentional trust decision |
| Profile ID alone as evidence | Does not identify the policy/material that actually ran |

## Consequences

Certificate consumers must explicitly migrate profiles and reject unsupported
sources or controls. Existing DID-only profiles remain valid schema documents.
Generated bindings describe the shape; consumers must still validate raw JSON,
authorize organization/purpose, resolve material, and execute the checks.

No algorithm, certificate library, provider, or device implementation is certified
by this schema change. Current consumers may implement a documented subset and
must fail closed for the remainder.

## Related

- [Trust Profile certificate validation](../../protocol/trust-profile/SPECIFICATION.md#certificate-validation)
- [CertificatePolicy schema](../../schemas/certificate-policy.json)
- [VerificationProfileReference schema](../../schemas/verification-profile-reference.json)
- [RFC 5280 §6.1](https://www.rfc-editor.org/rfc/rfc5280.html#section-6.1)
