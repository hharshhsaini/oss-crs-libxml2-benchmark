# OSS-CRS libxml2 CRS: Benchmark Report

Companion to the proposal · Harsh Saini · 13 December 2026

## What this report is

My maintainer asked for benchmarking alongside the proposal, not only a plan.
This is that snapshot. It says where things stand today, what I measured myself,
and what I will change during the mentorship. Every number below I ran on my own
machine or read from the OSS-CRS repository, and every measurement I took has a
reproducible script checked in under `proposal-evidence/`. Where I could not run
something yet, I say so plainly in section 7 rather than estimate it.

The project is to build a Cyber Reasoning System for one OSS domain (I chose
libxml2) and show it repairs recent vulnerabilities better than a baseline agent.
So "benchmarking" here means three things: the bar the baseline already clears,
the state of libxml2 as a target, and the measurements that tell me which cases
can actually score a run.

---

## 1. The bar to beat

OSS-CRS ships CRSBench, its own benchmark of AIxCC tasks. The bug-fixing results
are the bar my CRS has to clear. Numbers are from the repository's published
results (`site/src/components/crsbench/resultsData.js`), run at 3 trials per task,
a $30 budget and a 2h fix limit.

| Agent | Model | Delta mode | Full mode | Overall | Time | Cost |
|----|----|----|----|----|----|----|
| Codex | GPT-5.4 | 88.0% (544/618) | 85.7% (252/294) | **87.3%** | 589 s | $1.29 |
| Gemini CLI | Gemini 3.1 Pro | 87.9% (543/618) | 84.0% (247/294) | 86.6% | 1255 s | $0.89 |
| Claude Code | Opus 4.6 | 88.3% (546/618) | 82.0% (241/294) | 86.3% | 607 s | $1.43 |

Delta mode hands the agent the bug-introducing commit; full mode does not, so the
full-mode column is the harder and more honest one.

**Where the remaining ~13% goes.** This is the part that matters for a CRS, because
the headline rate hides *why* a run fails. Across all three agents (2,736 trials)
the outcomes are:

| Outcome | All agents | Codex alone |
|----|----|----|
| Accepted patch | 2373 | 796 |
| Functional test failure | 119 | 40 |
| Security still fails | 164 | 52 |
| No patch / build failure | 80 | 24 |

The failure mass is not "could not produce a patch" (80 of 2,736). It is patches
that build but **break a functional test or do not actually close the bug**
(283 of 2,736). That is the gap a CRS can attack: a patcher that checks its own
candidate against real documents before submitting should move cases out of the
"functional failure" and "still vulnerable" columns, which is exactly what the
proposal's control-vs-feedback experiment is designed to measure.

---

## 2. Current state of libxml2 as a target

### 2.1 Harness coverage: what runs today

libxml2's OSS-Fuzz project ships 11 harnesses. I read each harness source to see
which bug class it can actually reach (not which one it is named after).

| Harness | Reaches | Relevant to a recent fix? |
|----|----|----|
| regexp | xmlRegexpCompile / xmlRegexpExec | **Yes**, the NXT out-of-bounds read (2.15.4) |
| xpath | xmlXPathEval **and** xmlXPtrEval | **Yes**, the XPointer overflow (2.15.4) |
| schema | XSD only (xmlFuzzReadEntities + resource loader) | Partly: multi-file, but no RELAX NG |
| xml, html, reader, api, lint, uri, valid, xinclude | parser / tree paths | Background coverage |

Two facts drive the whole design. First, the RELAX NG recursion fixes (2.15.2),
which fit this project best as a bug class, sit in code **no shipped harness
reaches**: `lint.c` lists `--relaxng` as untested and `schema.c` covers XSD only.
Second, the bounds-check fixes (2.15.4) **are** reachable through `regexp` and
`xpath`, so the evaluation can start on those while the RELAX NG harness is built.

### 2.2 Advisory inventory: the case supply

| ID | Class | Component | Harness today |
|----|----|----|----|
| CVE-2026-0989 | Stack overflow, include recursion | RELAX NG | none |
| CVE-2026-0990 | Infinite recursion, delegate loop | Catalog | none |
| CVE-2026-0992 | Exponential time (CWE-400) | Catalog | none |
| CVE-2025-8732 | Uncontrolled recursion (disputed) | SGML catalog | none |
| (2.15.4) | Out-of-bounds read, NXT macro | regexp | **regexp** |
| (2.15.4) | Overflow in xmlXPtrEvalXPtrPart | XPointer | **xpath** |

The eligible-case count is small and honest: two advisories run on an existing
harness today, four more need a harness this project would add. Section 7 treats
the small sample as a real risk.

### 2.3 What does NOT run today

- The RELAX NG recursion CVEs have no harness, so `run-pov` cannot drive them yet.
- The builder sidecar logs the test step as a pass on libxml2 even when no test
  script is found: `run_tests.sh` exits 0, and `test_skipped` is never set by
  production code, so `server.py` always records `skipped=False`. A CRS that
  trusts that signal is trusting a test that never ran. This is PR 1 in section 4.

---

## 3. What I measured myself

### 3.1 RELAX NG differential: vulnerable vs fixed

I built `xmllint` from the v2.15.1 (vulnerable) and v2.15.2 (fixed) tags, release
build, macOS, 8 MB stack, and ran the same RELAX NG inputs on both.

| Input | v2.15.1 | v2.15.2 |
|----|----|----|
| Book schema that includes a title definition; valid document | exit 0 | exit 0 |
| Same schema, `<book/>` without a title | exit 3 | exit 3 |
| Chain of 1,000 nested includes | exit 0 | exit 0 |
| Chain of 1,001 nested includes | exit 0 | **rejected (exit 5)** |
| Two schemas that include each other | rejected (exit 5) | rejected (exit 5) |
| Chain of 100,000 nested includes | **segfault after 10 s (exit 139)** | rejected at once (exit 5) |

The crash is real and reproduces; a simple cycle was already caught before the fix,
so a proof-of-vulnerability input must be a deep chain, not a loop.

### 3.2 RELAX NG corpus agreement: the regression oracle, measured

The proposal's evaluation admits a case only if valid documents give the *same*
result on the vulnerable and fixed builds, so those documents can judge a candidate
patch. I measured how large that oracle actually is. I ran libxml2's own RELAX NG
corpus (`test/relaxng`) on both builds and compared exit codes on every
schema-document pair.

| Measure | Result |
|----|----|
| Schemas | 85 |
| Schema-document pairs | 159 |
| Pairs where v2.15.1 and v2.15.2 agree | **159 (100%)** |
| Pairs that disagree | 0 |

So the entire upstream corpus is a usable regression oracle: the fix changes the
result on **no** ordinary document. Separately, the fix *adds* four new adversarial
tests under `test/relaxng/include/` (`include-limit*.rng`) that do not exist in
2.15.1. Those are the boundary cases, and they are exactly where behavior changes.
This is the single most useful number in the report: it means a candidate patch
can be scored against 159 real documents, and any disagreement there is a genuine
regression, not corpus noise.

### 3.3 regexp NXT case: reproduced end to end

The 2.15.4 fix "xmlregexp: Prevent out-of-bounds read in NXT macro" (upstream
issue 1099) changed one macro:

```
-#define NXT(index) (ctxt->cur[index])
+#define NXT(index) (((size_t)(ctxt->cur + index - ctxt->string) < ctxt->len) ? ctxt->cur[index] : 0)
```

Inside a `[ ... ]` character group, a `\u` escape makes the parser look six bytes
ahead with `NXT(6)`. I built the vulnerable commit (tag v2.15.3) and the fix commit
with AddressSanitizer and compiled candidate inputs exactly as the `regexp` harness
does. I then isolated the trigger:

| Input | v2.15.3 (vulnerable) | Fix commit |
|----|----|----|
| `[\u`   | ASan heap-buffer-overflow, abort (SIGABRT) | compiles, exit 0 |
| `[\u00` | ASan heap-buffer-overflow, abort (SIGABRT) | compiles, exit 0 |
| `[\`, `[\x`, `[a-\u`, `[\p` | no crash (exit 0) | no crash (exit 0) |

Only the truncated `\u` branch crashes, which matches the `NXT(6)` read. And on the
ordinary regexp corpus (`test/regexp`, 29 patterns) the two builds **agree on all
29**: the fix changes nothing on normal input. So this case has a 3-byte
proof-of-vulnerability input, a one-commit fix, a harness OSS-CRS already builds,
and a clean before/after signal.

### 3.4 Reproducibility

| Measurement | Where | How |
|----|----|----|
| RELAX NG differential + corpus | `proposal-evidence/relaxng-local-check/` | meson release build of both tags; `corpus_bench.py` |
| regexp NXT case + corpus | `proposal-evidence/regexp-nxt-case/` | ASan static build of both commits; `rtest.c`, `regexp_bench.py` |

Build flags for the ASan runs: `-Db_sanitize=address,undefined -Ddefault_library=static`,
Apple clang 21. Exit `-6` in the scripts is SIGABRT from ASan; `139` is a raw segfault.

---

## 4. What I will change during the mentorship

Each item names the current state, the change, and the metric that will show it
worked. These mirror the proposal's PR plan.

1. **Honest skip reporting (builder sidecar).**
   *Now:* a missing test script is logged as a passing test (section 2.3).
   *Change:* propagate a real `test_skipped` from `run_tests.sh` through
   `docker_ops.py` into `server.py`.
   *Metric:* on libxml2 the event log shows `skipped=true` instead of a false pass;
   a unit test asserts it end to end, not by hand-passing the flag.

2. **RELAX NG harness.**
   *Now:* no harness reaches RELAX NG (section 2.1).
   *Change:* a harness that drives `xmlRelaxNGValidateDoc` with a resource loader,
   usable from a local OSS-Fuzz project copy via `--fuzz-proj-path`.
   *Metric:* `run-pov` reproduces CVE-2026-0989 on the vulnerable build and passes
   on 2.15.2; the 159-pair oracle from 3.2 runs through it unchanged.

3. **Specialized patcher with a control mode.**
   *Now:* the baseline patcher submits without a document-level compatibility check.
   *Change:* a forked patcher that, before submitting, checks its candidate against
   the agreeing documents and feeds back any document whose result changed; a
   control mode runs the same code path with the feedback replaced by a neutral
   message.
   *Metric:* the feedback-vs-control difference in accepted patches, with intervals.

4. **Evaluation harness and scorer.**
   *Now:* no repeatable experiment exists for libxml2.
   *Change:* a deterministic scorer that applies the admission gates and the
   fixed-order outcome rules, plus packaging so a run is rerunnable.
   *Metric:* every scheduled case lands in exactly one outcome bucket with no LLM
   judge; two independent reruns of a case agree on the bucket.

---

## 5. Benchmark methodology I will use

- **Admission gates.** A case counts only if it reproduces on the vulnerable build,
  is stable across repeats, has valid documents that agree across versions (the
  159-pair oracle is the worked example), and is dated.
- **Run types.** Four: the unchanged `crs-codex` baseline; `crs-claude-code` as a
  second unchanged baseline (different model, to see whether a broken-document
  failure is codex-specific or general); a control run of my patcher with feedback
  suppressed; and the full feedback run.
- **Repeats.** Three runs per run type per held-out case, because one run of an
  agent can pass where the next fails. With four held-out cases that is 48 scored
  runs. At CRSBench's averages ($1.29 codex, $1.43 claude-code) that is under $70
  of model spend; libxml2 runs may cost more, so I will track the real figure.
- **Reporting.** Repaired runs out of all runs per run type, an interval around that
  rate, wall time and cost. Primary comparison is feedback vs control. If two
  intervals overlap I report the difference as not measurable at this size, not as
  an improvement. The two baselines are compared on how often each breaks valid XML.

---

## 6. What is pending / blocked

- **The real OSS-CRS baseline run.** Building a case with ASan (section 3) is done.
  Running `crs-codex` / `crs-claude-code` *inside* OSS-CRS is not, because it needs
  Docker up and a provider key, and this machine (Apple M4, 16 GB) runs the
  amd64 fuzzing images under Rosetta, so resources are tight and I will fit the
  compose memory down per the macOS FAQ before the first run. The regexp case from
  3.3 is ready to be the first task when that environment is up.
- **Upstream harness merge.** Whether the RELAX NG harness lands in libxml2 or stays
  in a local OSS-Fuzz copy for the evaluation is an open question for the mentor; the
  evaluation does not depend on the merge, only on a runnable harness.

---

## 7. Honest limits

- **Small sample.** Two cases run on an existing harness today; four more need a
  harness. Four held-out cases is a small denominator, hence the intervals and the
  "not measurable" rule.
- **Training-data overlap.** These fixes are public, so an agent may have seen them.
  The experiment measures the effect of the compatibility feedback (feedback vs
  control on the same model and snapshot), which overlap does not confound.
- **Oracle gaps.** 100% corpus agreement means the fix does not change ordinary
  documents; it does not prove the corpus exercises every behavior a wrong patch
  could break. A candidate that passes all 159 pairs and the PoV can still be wrong
  in an untested way, which is why a functional-test failure stays its own outcome.
