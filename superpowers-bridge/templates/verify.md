# Verification report

The machine-readable sections are self-reported; guard success does not prove
tests ran, review independence, or human acceptance. Paste the final candidate digest.

## Candidate

<final candidate SHA-256>

## Mandatory checks

- [ ] structural
- [ ] tests
- [ ] review

## Overall Decision

- [ ] PASS

## Evidence and outstanding gaps

<!-- For each linked pair, cite the policy test and observed RED/GREEN on this candidate. Distinguish historical characterization or a decision source from proof of the approved result. In that task's evidence.json record, include one entry per pair, for example: -->
<!-- "rule_scenarios":[{"rule":"BR-LIMIT","scenario":"AC-OVER","proof":"policy_test"}] -->
<!-- For declared pure characterization, link the observations from running the same command and identical test/fixtures on the explicit Git base and candidate; the independent reviewer confirms unchanged behavior and the test-only delta. Use characterization task records and review.characterization_tasks as documented in the bundle README. -->
<!-- Prefer execution records with completion, counts, exit code and the expected assertion mismatch for RED; use observation for domain results. Existing valid details records remain readable. The reviewer checks the actual runner output and assertions. -->
<!-- For recognized test reports in details, record effective execution results even when the summary has no separators or duration. Positive collection may accompany results; collection, warnings and deselections alone are not results. A pass tally without a failure tally cannot support RED. Apply the same result checks to both characterization observations. -->

Record commands, results, review identity and candidate, spec/design coherence,
and deferred work. Unverified mandatory checks block PASS. Optional checks do
not replace mandatory acceptance without owner approval. Put typed task, test,
structural and reviewer records in evidence.json as described in the README;
run guard verify. OpenSpec validate <change-id> --strict checks delta grammar
separately from Bridge planning and Git-backed checks. For 2.1 declare Candidate
coverage in plan.md, pass --require-coverage to preflight, candidate and verify,
and require complete scoped coverage for candidate and verify. The manifest must
cover the actual implementation scope; completeness is limited to the authorized
declared scope and does not attest test execution or review.
