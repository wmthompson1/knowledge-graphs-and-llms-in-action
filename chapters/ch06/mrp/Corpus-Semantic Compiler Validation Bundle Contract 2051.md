
# Corpus Semantic Compiler: Validation Bundle Contract 2051

**Contract identifier: `corpus-validation-bundle/v1`. Status: proposed,
not implemented or approved for adoption.** This specification develops
the file-based handoff in the [Integration Boundary Assessment 2051](<Corpus-Semantic Compiler Integration Boundary Assessment 2051.md>).
It does not change the standalone validator, its inputs, its exit codes,
canonical ontology files, or any activation workflow.

The [Corpus Architecture Policy](Corpus-Architecture-Policy.md#approved-poc-decisions)
and [Framework 1041](<Corpus-Framework 1041 - ROBOT for the Corpus Semantic Compiler (md).md#2026-12-27--independent-projection-lineage-poc>)
record prior approval for the five-gate fail-closed POC and a separately
scoped projection evaluation that preserves canonical authority. Those
decisions do not approve this bundle format, authenticate an exact release
baseline or transformation, or authorize Windows deployment or publication.
The identity format, staging rules, receipts, and approval verification
described below are new proposals.

## 1. Handoff and compatibility

One bundle identifies one ontology entrypoint and its complete reachable
local import closure. It contains exact file bytes, the validator manifest,
and a separate versioned envelope. It is not a Knowledge Loop database or
graph export. Query IDs, OBDA evidence, SHACL results, and structural
snapshots may be referenced in supporting evidence but are not OWL payloads
or substitutes for any of the five gates.

Pass the strict manifest and staged input root to the existing
[validator](../../../kb/ontology_pipeline/canonical_validation.py), along
with its existing tool arguments and projection source when applicable. Do
not pass the bundle envelope, receipt, or approval reference as validator
inputs. The manifest has exactly these fields:

| Location | Existing fields |
| --- | --- |
| Root | `scope`, `entrypoint`, `catalog`, `ontologies` |
| `catalog` | `path`, `sha256` |
| Each member of `ontologies` | `iri`, `path`, `sha256` |

`scope` remains `fixture`, `canonical`, or `projection`. Do not add a bundle
ID, schema version, provenance, report, or approval to this manifest. For
the current manufacturing projection verification, stage the exact
`projection-evidence.json` alongside the projected inputs and supply a
separately staged canonical root via `--projection-source`, as the runner
expects. This contract does not expand the runner's supported OWL inventory
or the [lineage checker's](../../../kb/ontology_pipeline/projection_lineage.py)
supported recipes.

## 2. Deterministic identity and exact bytes

The envelope has three required fields: `bundle_id`, `identity`, and
`manifest_file_sha256`. A projection also requires `projection_evidence_sha256`.
The `*_sha256` fields are 64 lowercase hexadecimal digits; `bundle_id` is
`sha256:` followed by those digits. The envelope's `identity` has exactly
`contract`, `unit`, `manifest`, `ontology_versions`, and `origin`. A
non-projection envelope must not carry `projection_evidence_sha256`.

### Architectural identity invariants

| Identity | What it identifies | What it must not imply |
| --- | --- | --- |
| **Bundle**: `bundle_id` | The content and provenance of exactly one validation unit revision. The same canonical identity bytes produce the same ID across hosts. A re-staged manifest may have a different raw file digest without changing the bundle ID. | No execution, evidence freshness, approval, or authority to publish. |
| **Execution**: trusted `runner_id` plus `run_id`, bound to the exact receipt digest | One attempt by a particular runner. The runner allocates a fresh ID for every attempt, including retries of the same bundle on the same host. A different receipt at the same runner/run key is a conflict, not a revision. | Receipt identity is not bundle identity. Reusing an identical report, toolchain, or bundle never makes two attempts the same run. |
| **Approval**: configured authority ID plus immutable `record_id` and exact record digest | One independently verifiable decision record binding the bundle and exact execution receipt to a named action and scope. A replacement decision gets a new record ID; current validity is checked at use. | A decision is not deduced from a hash, copied to a new run, or converted from evaluation to release. It does not change the report or authorize a different action. |

1. `unit` is a stable, authority-assigned logical validation unit name, using
   lowercase ASCII letters, digits and internal hyphens. `identity.manifest`
   is the strict manifest's parsed value, with its ontology array sorted by
   ascending UTF-8 bytes of the exact ontology IRI. `ontology_versions`
   maps each of those IRIs to its declared `owl:versionIRI` or `null` when
   absent; ambiguous or mismatched declarations are rejected. Compare IRIs
   exactly; do not case-fold or normalize them.
2. Reject invalid UTF-8, BOMs in JSON, duplicate object keys (before parsing
   collapses them), invalid Unicode, unknown fields or contract versions,
   and duplicate or ambiguous file or ontology identities. Encode the
   resulting `identity` object as UTF-8 using
   [RFC 8785 JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785)
   without a BOM or trailing newline. JCS sorts object keys recursively by
   unsigned UTF-16 code units; the UTF-8 ordering in step 1 applies **only**
   to the ontology array before JCS. JCS preserves all array orders and
   does not normalize Unicode. For v1, identity values use strings, booleans,
   null, arrays and objects, not JSON numbers. The ID is
   `sha256:` followed by the lowercase SHA-256 of those canonical bytes.
   `bundle_id` is not part of its own preimage.
3. Verify `manifest_file_sha256` against the exact manifest file passed to
   the runner. Its parsed content must match the identity manifest after
   the specified sort. Formatting or array order can change the raw
   manifest hash without changing the bundle ID; the run receipt binds the
   exact manifest bytes it used. Report, approval, and run metadata are
   not identity inputs. Host paths, usernames, timestamps, case folding,
   and checkout settings never enter the identity.
4. The catalog and ontology hashes cover the **raw file bytes**. Copy or
   extract in binary mode from the named commit or verified build artifact
   into a protected staging root. Do not normalize line endings, character
   encodings or BOMs, rewrite the catalog, or reserialize RDF. The
   assessment found CRLF working copies whose Git revision's LF bytes
   matched the manufacturing manifest. A CRLF-converted copy does not
   qualify under that manifest: stage the committed bytes, not a repaired
   substitute. Check all hashes before execution and recheck the staged
   inputs before accepting a receipt or using it for an authorized action.

Use flat portable payload basenames: lowercase ASCII letters, digits,
hyphens, underscores and interior periods, ending in `.ttl` for an ontology
or `.xml` for the catalog. Require a letter or digit first; reject Windows
reserved device stems even with an extension, case-insensitive collisions,
trailing dots or spaces, path separators, drive or alternate-stream syntax,
links and reparse points. Apply checks to resolved staging paths as well as
the manifest names. The local XML catalog must map exactly the declared IRIs
to the declared files and cover the entire reachable closure, with no
ambiguous mappings, unused entries, or network fallback. Do not run if the
approved backend cannot enforce offline execution.

The checked-out contract filename is
[`Corpus-Semantic Compiler Validation Bundle Contract 2051.md`](<Corpus-Semantic Compiler Validation Bundle Contract 2051.md>).
A colon in its heading is not part of the filename. A static scan of Git
index and non-ignored working-tree paths found no Windows-invalid components
or case-fold collisions. This does not certify absolute path lengths,
reparse points, or native Windows execution. The current backend still uses
Linux `unshare` and a colon-separated Java classpath; on Windows, the
classpath separator is `;`. A selected backend must also test full staged
paths, including checkout and temp roots with spaces.

## 3. Source and transformation provenance

| Scope | Required `identity.origin` | Verification |
| --- | --- | --- |
| `canonical` | `kind: "canonical"`, repository identifier, full immutable commit ID, `source_paths` mapping each payload basename to its exact repository-relative path. | Resolve the repository through configured source authority, verify the revision, and compare the committed bytes for every mapped file. Reject ambiguous paths, revisions or unresolved source authority. `canonical` denotes the designated source, not a technical pass or release. |
| `projection` | `kind: "projection"`, `canonical_bundle_id`, and `recipe` containing `id`, immutable `version`, `definition_sha256`, and explicit `parameters`. | Verify the canonical bundle and bind the actual recipe and parameters, the projected output bytes, and exact transformation evidence. Independently check preserved, added, and omitted axioms against the recipe, including each loss, and bind the verified projection bytes to the observer input. A claimed generator hash alone does not prove which executable ran; require trusted build provenance if execution identity is relied on. |
| `fixture` | `kind: "fixture"` and the same repository, commit and `source_paths` fields as canonical. | Verify bytes and fixture designation against the trusted test source. An unverified or caller-supplied fixture label gives no right to route real inputs around canonical or projection checks. A fixture result cannot authorize publication. |

The origin kind must equal the manifest scope. The same ontology IRIs, even
with identical bytes, cannot make canonical and projected bundles share an
ID: scope and origin are in the identity. A changed canonical baseline,
recipe definition or parameter, catalog, or ontology file also changes
identity. Keep projection evidence outside the identity but pin its raw bytes
in the envelope and receipt; a refreshed evidence attachment cannot inherit
an earlier receipt or approval. These references authenticate nothing by
themselves: use separate trusted records when an authority claim is required.

## 4. Report binding and independent approval

An approved runner would emit a receipt, separate from the unchanged
validator JSON. The non-projection receipt has exactly the fields in §5:
`contract` is `corpus-validation-receipt/v1`; `runner_id` is the configured
runner's stable identifier; `run_id` is a nonempty identifier unique under
that runner; `bundle_id` uses the bundle ID format; the digest fields use
the raw SHA-256 format; `exit_code` is the validator's integer exit code.
The toolchain record identifies the validator, observer, backend/runtime and
pinned dependency versions and fingerprints. The execution context record
also binds effective invocation options, the selected backend's isolation
policy and observed input inventory. Neither record enters bundle identity.
A projection receipt adds `canonical_bundle_id` and
`projection_evidence_sha256`; verified lineage and the observer-input
binding must refer to those exact artifacts. Other receipts must omit them.

Report, referenced record, receipt, and evidence digests cover exact file
bytes, not reserialization. Verify the runner identity through trusted
transport or a protected evidence store; a self-declared `runner_id` is not
authentication. Cross-check report scope, input fingerprints, available tool
evidence and gate/exit outcomes. A usable `BLOCKED` report can have a valid
diagnostic receipt without conferring release eligibility. If the validator
emits no usable report, retain a separate invocation failure record, not a
validation receipt or fabricated gate results.

An approval reference has exactly `contract`, `record_id` and
`record_sha256`. The contract is `corpus-validation-approval-reference/v1`;
`record_id` is an opaque nonempty identifier under a configured approval
authority; `record_sha256` is the exact record digest. Deployment policy
selects the authority for the action before lookup. Neither the bundle nor
the runner can select it, and an ambiguous lookup fails. Resolve and verify
the record independently of both (for example through an authenticated,
access-controlled decision service). Check the authority, reviewer identity and role,
decision, designated action and scope, validity and revocation, exact
bundle ID and receipt digest. For a projection also check the canonical
bundle ID, exact recipe and parameters, and the explicitly accepted loss
inventory. Require all reviewer roles prescribed for the action; neither
an inline `"approved"` flag nor possession of a matching digest grants
authority. A technical review decision cannot be replayed as a release
approval. Approval never changes a validator status or overrides a failed
or unrun gate.

## 5. Representative JSON

The examples use a synthetic `demo` ontology, illustrative payload hashes
and record references. They are specifications of shape and binding, not
evidence that any run or approval occurred.

**Unchanged validator manifest** (UTF-8, LF, final LF for the example hash):

```json
{
  "scope": "canonical",
  "entrypoint": "https://example.org/corpus/demo",
  "catalog": {
    "path": "catalog-v001.xml",
    "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "ontologies": [
    {
      "iri": "https://example.org/corpus/demo",
      "path": "demo.ttl",
      "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    }
  ]
}
```

**Separate canonical envelope** (the `bundle_id` is computed by §2):

```json
{
  "bundle_id": "sha256:fc59a7fb377ccc98a507293ecc8cab79d5991b79108b3b92da17002248bff856",
  "identity": {
    "contract": "corpus-validation-bundle/v1",
    "unit": "demo",
    "manifest": {
      "scope": "canonical",
      "entrypoint": "https://example.org/corpus/demo",
      "catalog": {
        "path": "catalog-v001.xml",
        "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "ontologies": [
        {
          "iri": "https://example.org/corpus/demo",
          "path": "demo.ttl",
          "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        }
      ]
    },
    "ontology_versions": {
      "https://example.org/corpus/demo": null
    },
    "origin": {
      "kind": "canonical",
      "repository": "https://example.org/repos/corpus",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "source_paths": {
        "catalog-v001.xml": "demo/catalog-v001.xml",
        "demo.ttl": "demo/demo.ttl"
      }
    }
  },
  "manifest_file_sha256": "b2ba54f9aa389e248fcba17e9b779e28c822639fb0e373c0c8650dfa834bc1b6"
}
```

**Projection `identity.origin` fragment.** A projected envelope uses
`scope: "projection"` in its own strict manifest, recomputes both bundle ID
and manifest hash, and pins its evidence via `projection_evidence_sha256`.
This example recipe is illustrative and not supported by the current runner:

```json
{
  "kind": "projection",
  "canonical_bundle_id": "sha256:fc59a7fb377ccc98a507293ecc8cab79d5991b79108b3b92da17002248bff856",
  "recipe": {
    "id": "demo-date-range-omission",
    "version": "1",
    "definition_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "parameters": {
      "declarations_only": false
    }
  }
}
```

**Run receipt and separate approval reference.** The receipt records exit
`1` without declaring release success. The approval reference is a locator,
not a decision body; if unresolved or unverifiable, it grants no permission.

```json
{
  "contract": "corpus-validation-receipt/v1",
  "runner_id": "demo-runner",
  "run_id": "demo-run-001",
  "bundle_id": "sha256:fc59a7fb377ccc98a507293ecc8cab79d5991b79108b3b92da17002248bff856",
  "manifest_file_sha256": "b2ba54f9aa389e248fcba17e9b779e28c822639fb0e373c0c8650dfa834bc1b6",
  "report_sha256": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "toolchain_record_sha256": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
  "execution_context_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
  "exit_code": 1
}
```

```json
{
  "contract": "corpus-validation-approval-reference/v1",
  "record_id": "demo-evaluation-review-001",
  "record_sha256": "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
}
```

## 6. Rejection and acceptance criteria

Fail closed at the boundary that detects the problem. Before execution,
reject malformed, missing, altered, ambiguous, or unauthorized run inputs;
identify the artifact and check that failed. Do not issue or accept a receipt
for a missing, untrusted, or mismatched report. An inconclusive but usable
report can be bound for diagnostics; it is not sufficient for activation.
An explicitly authorized evaluation may retain a blocked technical report
without release approval; an unauthorized action must leave the active
snapshot unchanged. Preserve stdout, stderr,
exit status and any original report under the evidence policy, without
overwriting validator statuses or doing automatic repair, retry with relaxed
checks, fallback resolution, or relabeling to `fixture`.

| Check | Positive acceptance criterion | Negative acceptance criterion |
| --- | --- | --- |
| Identity | Identical origin, closure bytes and version IRIs yield the same ID on Linux and Windows under different root paths. Reordering manifest keys or ontology entries leaves the ID unchanged. | Change one payload byte, entrypoint, version IRI, scope, source revision or recipe parameter: the old ID must not verify. Duplicate JSON keys, unknown versions and ambiguous IRIs are rejected. |
| Bytes and imports | A binary transfer of the intact local closure passes integrity checks without rewriting any file. | Change LF to CRLF, remove an import, add a second mapping, introduce an unreachable ontology, resolve a link outside the root, or supply case-colliding names: reject before invoking the validator. |
| Provenance | Fetch the authoritative commit bytes for canonical input; independently verify the exact baseline, recipe, candidate and loss inventory for a projection. Identical ontology IRIs remain separately scoped. | A branch name substituted for a commit, an untrusted source, an undeclared loss, or a stale projection evidence file cannot verify. Relabeling a canonical input as a fixture does not authorize it. |
| Report | Given a trusted receipt, confirm the exact manifest, staged inputs, toolchain and unmodified report belong to the same run and scope. | Swap reports between runs or scopes, alter bytes, omit observer-input binding for a verified projection, or lose the report due to timeout: no usable receipt for activation. |
| Approval | For an otherwise eligible action, verify authorized and current decisions scoped to the exact bundle and receipt. | Reject missing, expired, revoked or mismatched approvals, or an evaluation-only decision replayed for release. No active pointer changes. An approval cannot make a blocked report pass. |
| Status regression | Match the recorded canonical and projection statuses below without modifying the validator or canonical artifacts. | A projection pass must not imply canonical compliance, turn `NOT_RUN` into `PASS`, or clear either overall `BLOCKED` status. |

### Independent RFC 8785 and SHA-256 conformance

Before adoption, pin a shared vector set with literal expected UTF-8 bytes
and lowercase SHA-256 digests. Derive the expected bytes from the RFC and
cross-check them with a separately maintained RFC 8785 implementation,
not the component under test. Run the same corpus natively on Linux and
Windows using independent implementations in two runtimes, not two
wrappers around one library. Check both the canonical bytes and the digest
against the fixed expectations on each host. Cross-check hashing with an
independent SHA-256 provider. A platform-to-platform match alone is
insufficient; both could make the same mistake.

| Vector | Required observation |
| --- | --- |
| Hash primitive | Exact bytes `61 62 63` (no newline) hash to `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. |
| RFC object-key order | For `{"\uFFFD":null,"\uD83D\uDE00":true}`, U+1F600 sorts before U+FFFD under UTF-16, unlike UTF-8. Expect UTF-8 hex `7b22f09f9880223a747275652c22efbfbd223a6e756c6c7d` and SHA-256 `ca52fbad8e8e8a20a0b56543a106e214a8631c8bc0a3f5efe639af6f4490b1f1`. Also run the published RFC 8785 §3.2.3 sorting example. |
| Bundle ordering and identity | Use the canonical bundle ID in §5 and a two-ontology fixture whose IRIs end in U+FFFD and U+1F600. The ontology array must order U+FFFD first by UTF-8, while the corresponding `ontology_versions` object keys use the opposite JCS order. Permute only manifest key order, whitespace and ontology input order: bundle bytes and ID stay fixed, raw manifest bytes/hash can differ. Do not sort other arrays. |
| Unicode and input rejection | An escaped character and its literal Unicode equivalent produce the same bytes. Composed U+00E9 and decomposed U+0065 U+0301 are distinct. Reject duplicate decoded keys (including `"a"` versus `"\u0061"`), lone surrogates, invalid UTF-8, JSON BOMs, and numbers in v1 identity. |
| Transfer and run boundaries | Stage byte-identical payloads under different native roots and confirm the same bundle ID. Mutate only payload newline bytes and require the old identity to fail integrity. Execute the same bundle twice in a future backend interoperability test: retain distinct execution IDs and reject replay of a receipt-bound decision on the other run. |

These are proposed tests. The published examples have been checked for
shape and reference consistency, not executed as a bundle or used to
authenticate a receipt or approval.

## 7. Decisions required before implementation

| Approval-dependent decision | Required owner or review |
| --- | --- |
| Ratify v1 identity and field schemas, including canonical source-blob policy versus generated assets not checked into Git, and publish versioning rules and the reference vector set. | Corpus architecture, ontology/source owners and validation steward. |
| Approve authoritative repository and unit namespaces, supported projection recipes and allowed losses. Decide which generator claims require independent build provenance. | Corpus architecture and affected ontology/domain owners. |
| Select an isolation backend and trusted runner/receipt format, approve the toolchain and execution-context record schemas, and designate the evidence store, access and retention rules. Native Windows and a Windows client using an isolated Linux worker are distinct options. | Validation, security and Windows operations. |
| Select the approval authority, immutable record schema and current-status verification mechanism; define action scopes, reviewer-role rules, revocation and release eligibility. An existing `BLOCKED` POC report remains non-publishable. | Corpus architecture, security and release authority, with domain/SME review where applicable. |

Until these decisions are approved, the contract remains a design, not an
implementation-ready publication boundary.

### Unchanged POC baseline

| Recorded run | Integrity | Imports | Preservation | OWL 2 DL | HermiT | Overall |
| --- | --- | --- | --- | --- | --- | --- |
| Canonical manufacturing closure | `PASS` | `PASS` | `PASS` | `FAIL` (nine `xsd:date` ranges) | `NOT_RUN` | `BLOCKED` (exit 1) |
| Independently checked manufacturing projection | `PASS` | `PASS` | `PASS` | `PASS` | `PASS` | `BLOCKED` (exit 1) |

Technical projection lineage passed in the recorded run, but its approval
check remained `BLOCKED`. The logical result applies only to the projection
that omits those nine canonical date-range axioms.