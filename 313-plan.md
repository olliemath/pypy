# PyPy 3.13 implementation plan

## Goal and scope

Create and maintain a `py3.13` development line forked from `py3.12` that
implements CPython 3.13 language, standard-library, runtime, and C-API
behavior against the latest stable CPython 3.13.x patch release available when
implementation starts.

The completion target is a maintainable translated interpreter and a measured
CPython compatibility baseline. Release packaging, binary distribution,
release-note production, and promotion of `py3.13` to the official active line
are deliberately out of scope.

## Implementation status

- Phase 0 baseline completed on a supported host at inherited `py3.12` tip
  `6a564c27a3c44b06dc4df8739267975fc85c73dd`.
- Local `py3.13` is forked from that same `py3.12` tip; it is the dedicated
  line for the 3.12-to-3.13 port. `py3.14` remains a separate paused line.
- CPython baseline pinned to tag `v3.13.18`, commit
  `0d4bd512fc429e3d4eacdd113c975e161f21644d` (Python.org release dated
  2026-10-25).
- Host baseline: PyPy 2.7.18 / PyPy 8.0.1 with CFFI
  `1.18.0.dev0`; repository `requirements.txt` installed successfully.
- Initial inherited Python 2 host baseline passes:
  `pypy pytest.py pypy/interpreter/pyparser/test/test_pyparse.py
  pypy/interpreter/astcompiler/test/test_astbuilder.py -q`
  (`235 passed`).
- The inherited 3.12 `-Ojit` translation completed in 1966.6 seconds and
  reported CPython 3.12.15 / PyPy 8.1.2-alpha0; preserve it as the pre-port
  regression baseline until a translated 3.13 baseline exists.
- Initial 3.13 implementation items PC-01 through PC-05 are complete and are
  maintained on `py3.13`: PEP 667 snapshots, docstring normalization, PEP 695
  annotation-scope nesting, relative `__future__` semantics, and global
  declarations in exception handlers. They were cherry-picked from the
  original 3.14 exploration line as `3e7da2aab0`, `f364a80a59`,
  `6220ccfd46`, `0f5240d801`, and `837dad629e`; the implementation trees on
  `py3.13` and the exploration line match.
- PC-06 is complete: generated AST classes expose CPython 3.13 field metadata
  and default semantics, with warning-based compatibility for incomplete or
  arbitrary construction and matching `ast.dump(show_empty=...)` behavior.
- PC-07 is complete: `ast.PyCF_OPTIMIZED_AST` and `ast.parse(optimize=...)`
  route both source and AST-object inputs through PyPy's AST optimizer while
  preserving raw `PyCF_ONLY_AST` behavior.
- PC-08 is complete: class statements expose `__firstlineno__` and
  sorted `__static_attributes__`, and updating `__module__` invalidates stale
  first-line metadata. PyPy does not yet consume static attributes as an
  object-storage optimization.
- PC-10 is complete: marshal dump/load APIs propagate keyword-only
  `allow_code` through recursive streams and reject nested code objects when
  requested, while all internal callers retain the default code-enabled path.
- PC-09 is complete as the final PC-stream item: `dis` exposes the 3.13
  labeled output and `Instruction` contract, and specialization metadata moves
  from `opcode` to `_opcode` while PyPy retains its own bytecode identities.
- RT-22 is confirmed `CPython-specific/not applicable`: regular PyPy has a
  GIL and its own RPython tracing JIT, so CPython's free-threaded and JIT
  engine internals must not be ported. Observable API contracts remain in
  separate C-API/runtime work.
- RT-24 was already inherited: PyPy 3.12 had backported CPython 3.13 pyrepl
  and `_colorize`, including multiline history, F1/F2/F3, bracketed paste,
  `PYTHON_HISTORY`, `PYTHON_BASIC_REPL`, and color environment controls.
- Core translation succeeded in the original baseline, but optional CFFI
  companion modules required native development dependencies. Install those
  before Phase 7 extension and stdlib validation.

## Current repository conventions

### Branches

- `main` is the 2.7 implementation line plus shared RPython, tooling, and
  documentation work.
- `py3.N` is the active language development line. `py3.12` is the current
  development branch.
- Release work uses `release-pypy3.N-vX.x`; these branches are long-lived
  release-maintenance lines once cut.
- `branch/*` names are migration artifacts from Mercurial and must not be
  targeted.
- For this work, create `py3.13` from its immediate implementation ancestor,
  `py3.12`, not from `main`. Merge `py3.12` into `py3.13` regularly so
  bug fixes, RPython changes, and backports continue to arrive. During active
  development the intended flow is:
  `main -> py3.12 -> py3.13`.
- Keep feature branches in the contributor's fork and make them small and
  descriptive (historically
  `py3.12-<topic>` is common). Before an upstream `py3.13` branch is agreed,
  open independently mergeable language/runtime PRs against `py3.12`; after
  branch creation, larger 3.13-only work can target `py3.13`. Shared
  RPython/tooling fixes should target `main` first whenever they can be
  separated, then flow into `py3.13` through `py3.12`.
- Branch cutover and release-branch creation are separate decisions. `py3.13`
  does not replace `py3.12` merely because it translates.

### Contributor requirements

- Discuss substantial work before “just hacking a feature”; PyPy has strict
  layer boundaries and a large build.
- Use test-driven, incremental changes. Small commits that add a failing
  test, implement one semantic step, or fix one translation issue match
  existing history.
- Follow surrounding style and PEP 8 where practical. Preserve Python 2
  compatibility in RPython/interpreter-level source because the translation
  host is Python 2.
- Respect interpreter/application-level boundaries. Wrapped application
  objects use `w_` names and are manipulated through `space`; application-level
  implementations are preferred where they do not compromise translation.
- Do not copy C/CPython implementation details blindly into RPython. Match
  observable behavior while retaining PyPy's object model and RPython
  restrictions.
- CPython stdlib files are a patched fork. Never replace them directly in
  `py3.13`: import clean upstream files on a vendor branch, merge the PyPy
  branch on an integration branch, resolve/restore PyPy adaptations, and then
  merge that integration branch into `py3.13`.
- PRs must state which validation tier ran and must record intentional
  discrepancies from CPython instead of silently skipping failures.

### Testing

The tests form distinct tiers:

1. **Untranslated unit/app tests** run with the repository's vendored pytest
   and a Python 2 host:
   `pypy -m pip install -r requirements.txt` followed by
   `pypy pytest.py <target> -v`.
   Test focused files or subdirectories, not the entire repository.
2. **Direct app-level comparison** runs compatible tests against CPython or
   another translated interpreter with `-D/--direct-apptest` and mixed tests
   with `-A/--runappdirect`; these are valuable for first proving expected
   behavior against CPython.
3. **RPython suites** use `pypy testrunner/runner.py` with
   `pypy/testrunner_cfg.py` and are split by subsystem/platform in CI.
4. **Translated CPython regression tests** run from the built interpreter,
   normally `./pypy3-c -m test.<module>` or direct
   `lib-python/3/test` paths. Full-suite results need an explicit baseline and
   categorized skips/failures.
5. **Translated extra/C-API tests** use `extra_tests`, `_testcapi`, and the
   imported CPython `test_capi` suite. These are required to catch ABI and
   extension regressions that untranslated tests cannot.

Current CI also enforces pre-commit and the Python-3-distance ratchet for
`rpython/`. Translation CI runs object-space tests, an RPython translation,
packaging, and a multi-platform matrix. The 3.13 plan reuses those gates but
does not promise release packaging is a completion criterion.

### Build, debug, and run

- The preferred translation host remains PyPy 2.7. CPython 2.7 can translate
  the code but is substantially slower. Keep interpreter-level code parseable
  and runnable on Python 2 throughout the port.
- Use `pypy get_externals.py` where the platform requires external
  dependencies. Install `requirements.txt` in the host environment.
- The CI-equivalent translation command is:
  `pypy rpython/bin/rpython -Ojit pypy/goal/targetpypystandalone.py`.
  `-O2` is the no-JIT equivalent and `--revdb` is the reverse-debug option.
- Translation is resource intensive; use targeted untranslated tests before a
  full build. Expect a translation to require at least 6 GB on 64-bit Linux.
- The translated binary is produced in the working directory and can be moved
  to `pypy/goal/`; run the CPython and `extra_tests` suites with that exact
  binary.
- For debugger-friendly translated code, rebuild the generated Makefile with
  `make lldebug` or `make lldebug0`. To inspect PyPy before translation, use
  `pypy/bin/pyinteractive.py`; tracing and interpreter-level inspection are
  available as documented in `pypy/doc/contributing.rst`.
- Build and CFFI dependencies include a C compiler, make, libffi/pkg-config,
  zlib, bz2, sqlite, OpenSSL, ncurses, gdbm, Tk, liblzma, and Boehm GC for
  untranslated tests.

## Historical migration map

The 3.10, 3.11, and 3.12 histories show overlapping phases rather than a
linear “bump the version and copy CPython” operation.

### Python 3.10

- **Language/compiler work preceded the branch cut.** Pattern matching tests
  and implementation began in March–September 2022 (`ce47aca3fc`,
  `e349aa40fc`, `00cff7199c`). PEP 604 union support and AST changes also
  landed feature-first (`3d4005b4a1`, `eb7dbe4a9b`).
- **Branch bootstrap combined version and C-API state with a clean stdlib.**
  `3ea89a0b0f` changed version metadata and C headers in January 2023.
  `51768410d4` vendored CPython 3.10.9's standard library, then
  `6421efbb2b` merged the vendor line to start `py3.10`.
- **C-API resynchronization was immediate and test driven.** January 2023
  work added/synchronized CPython headers and APIs (`4613f6ca6a`,
  `e9a41abc90`, `cbf12e2e55`) and continued as failures exposed missing
  symbols and ABI differences.
- **Compatibility cleanup continued after import.** Runtime, extension, and
  CPython-safe test changes remained active through the first 3.10 release
  candidates and later patch-level stdlib updates.

### Python 3.11

- **Parser, AST, and semantic work started on a topic line.** January 2024
  imported 3.11 AST/parser changes (`ac3312ebd5`, `a3e30c579a`); exception
  groups and `except*` followed in separate implementation/test commits.
- **A stdlib integration point arrived after the language core.**
  `448d5e4ad3` ported the CPython 3.11 stdlib, explicitly retaining PyPy
  changes. Earlier/later branch merges show that the old stdlib was kept
  usable while the core implementation stabilized.
- **C-API work accelerated after the stdlib could exercise it.** From late
  October 2024 onward, commits added 3.11 functions, resynchronized headers,
  enabled `_testcapi`, and handled frame, thread-state, GC, Unicode, float,
  and buffer semantics (`407bd958cc`, `af8bd60626`, `f4a8dcddb4`,
  `810afa7a32`).
- **The tail was CPython regression driven.** Remaining work fixed, moved, or
  deliberately skipped stdlib/CPython tests and repeatedly retested Cython and
  C API consumers.

### Python 3.12

- **Tokenizer/parser work dominated the bootstrap.** From May 2025 the branch
  refactored the tokenizer and implemented PEP 701-compatible f-string lexing
  and grammar (`5acec54245`, `2092412dd8`, `cc7ff50b5a`, `9c37ec277a`).
  Ported CPython f-string tests followed (`60bcce2e15`).
- **Stdlib import occurred on a vendor/integration branch.**
  `9429f81e65` imported CPython 3.12.13 and `bd7469ebab` merged that line in
  June 2026. Follow-ups explicitly restored PyPy adaptations lost during the
  import (`92d61b15e2`, `ca41f68838`).
- **C API work started with making CPython's test module usable.** Starting
  in June 2026, commits made `_testcapi` compile/import and then added 3.12
  APIs, managed-dict/buffer/type-watcher/vectorcall behavior, ABI3 shims,
  exception normalization, and null-argument hardening (`54fa28698e`,
  `328e4aa865`, `7513073b7d`, `c08d4213e1`).
- **The branch periodically merged the previous active line.** `py3.12`
  repeatedly merged `main` and `py3.11`; these merges carried both shared fixes
  and previous-version fixes forward. In October 2026 repository PR targeting
  was changed to `py3.12` (`23d471db85`).

### Lessons for 3.13

- Start feature work with direct CPython differential tests, before changing
  the advertised language version.
- Import the new stdlib only after a reviewed inventory of PyPy local patches
  and preserve its provenance in `stdlib-version.txt`.
- Do not require PyPy bytecode to numerically mirror CPython specialization.
  Preserve PyPy semantics while updating AST/compiler output, stack effects,
  `dis`/`opcode`, marshal compatibility, code-object positions, and magic
  numbers as externally required.
- Treat `_testcapi`, extension compilation, and translated stdlib regressions
  as first-class implementation drivers, not a final compatibility pass.
- Start with a complete 3.12→3.13 inventory and label every item as a
  3.13-originated observable change or a CPython-specific internal detail.

## Implementation phases

### 0. Establish governance and a reproducible baseline

- Record the selected CPython 3.13.x patch release and commit/tag; freeze that
  baseline for the first port.
- Create `py3.13` in the contributor's fork from `origin/py3.12`; verify a clean translated 3.12 baseline
  on a supported Linux64 host before changing behavior.
- Coordinate upstream before changing contribution targeting or creating an
  upstream `py3.13` branch. In the interim, keep feature PRs independently
  mergeable into `py3.12` (or `main` for shared work); update CI branch patterns
  only once an upstream `py3.13` line exists.
- Add a 3.13 compatibility matrix with status categories:
  `implemented`, `test-only`, `blocked`, `intentional divergence`, and
  `CPython-specific/not applicable`.
- Establish command aliases/scripts only if they reduce divergence from
  current CI; use the workflow commands as source of truth.

**Exit gate:** a contributor can identify the target branch, required host,
build command, test tiers, baseline CPython tag, and source of truth for each
known test failure.

### 1. Build the 3.13 delta inventory

- Diff CPython 3.12.x→selected 3.13.x release for grammar/tokenizer/PEG
  grammar, ASDL, AST semantics, compiler, bytecode, code-object and
  instrumentation APIs, import/marshal, builtins, core types, stdlib, public
  and limited C API, internal C API needed by vendored tests, and platform
  dependency changes.
- Classify every item as parser/compiler, interpreter runtime, module,
  object-space, stdlib, C API/ABI, test-only, or tooling.
- Turn PEPs and CPython “What’s New” material into observable PyPy tests;
  examples alone are not sufficient acceptance tests.
- Explicitly inventory all 3.13 behavior, including interpreter/runtime and
  C-API changes.

**Exit gate:** no 3.13 workstream exists without a tracked CPython reference,
owner, test plan, and expected source locations.

**Status:** complete. `313-inventory.md` records the pinned 3.12.15 to 3.13.18
source delta and maps every parser/compiler, runtime, stdlib, C-API,
test-integration, tooling and platform workstream to an owner role, CPython
reference, permanent-test plan and expected PyPy location. CPython-specific
implementation details are explicitly classified rather than becoming
accidental PyPy requirements. Every item also has a low/medium/high complexity
classification and branch-handling policy.

### 2. Bootstrap language version and compiler surfaces

Primary surfaces:

- `pypy/module/sys/version.py`
- `pypy/module/cpyext/include/patchlevel.h`
- `pypy/interpreter/pyparser/`
- `pypy/interpreter/astcompiler/`
- `pypy/interpreter/pycode.py`
- `pypy/interpreter/pyopcode.py`
- `pypy/interpreter/pyframe.py`
- `lib-python/3/opcode.py` and import/marshal consumers

Work:

- Port tokenizer/parser/grammar and generated parser changes in small
  test-backed steps. Keep generator artifacts reproducible from their inputs.
- Update ASDL/AST nodes, validation, symbol-table analysis, optimization, and
  code generation.
- Implement new control-flow and bytecode needed by PyPy's own execution
  engine, including stack effects and line/table metadata.
- Update code-object construction, positions, `dis` behavior, compile API
  semantics, import magic, and marshal compatibility without blindly adopting
  CPython's specialization implementation.
- Keep the advertised version at 3.12 until the minimum grammar/runtime subset
  and import machinery can operate with 3.13 metadata.

**Exit gate:** focused parser/compiler/interpreter suites pass on the Python 2
host, direct CPython 3.13 differential cases pass, and an untranslated 3.13
space can compile and execute the new-language smoke corpus.

### 3. Port runtime and built-in module semantics

- Work through the 3.13 inventory by subsystem: exceptions, frames and
  generators, functions, annotations and evaluation timing, types, data-model
  changes, descriptors, collections, numeric/text behavior, warnings,
  threading, importlib, and platform modules.
- Prefer app-level implementations for new behavior where RPython restrictions
  allow them; add interpreter-level tests for object-space internals.
- Port required CPython tests into local app/objspace/module tests rather than
  relying only on a future stdlib import.
- Identify dependencies on newer native libraries early and isolate platform
  work from language-semantics work.

**Exit gate:** each runtime item in the inventory has an implementation or an
accepted divergence, and focused direct/translated smoke comparisons show
CPython 3.13 behavior for the new language and builtin APIs.

### 4. Vendor and integrate the CPython 3.13 stdlib

- Create a vendor branch containing an exact `Lib/` import from the selected
  CPython tag, with accurate rename/copy handling as described in
  `lib-python/stdlib-upgrade.txt`.
- Record the exact source tag in `lib-python/stdlib-version.txt`.
- Merge `py3.13` into an integration branch and restore all PyPy adaptations
  lost in modules and `lib-python/3/test`.
- Port CPython 3.13 stdlib and test-support additions; audit removals and
  renamed modules against PyPy-provided counterparts in `lib_pypy`.
- Import native or generated artifacts only when their build source and
  license/provenance are clear.
- Treat every skip as reviewable: distinguish unsupported platform, CPython
  implementation detail, known PyPy limitation, and temporary port blocker.

**Exit gate:** the stdlib integration has a reproducible CPython provenance,
translation succeeds, and baseline pass/fail/skip counts are captured by test
module with no unexplained wholesale adaptations removed.

### 5. C API, ABI, and extension compatibility

Primary surfaces:

- `pypy/module/cpyext/`
- `pypy/module/cpyext/include/` and generated/public headers
- `lib_pypy/_testcapi*`
- `extra_tests/test_capi.py`
- CPython `lib-python/3/test/test_capi/`
- packaging/module discovery paths that embed version/ABI names

Work:

- Diff 3.12→3.13 public API, stable/limited API, feature macros, type slots,
  frame/code/function APIs, exception/thread-state APIs, buffer protocol,
  Unicode, GC/refcount observability, and platform headers.
- First make `_testcapi` and CPython's C-API tests compile and import. Use
  these failures as the symbol and struct-layout work queue.
- Add focused C extension tests for semantics as well as symbol presence:
  borrowed/owned references, errors, NULL handling, GC, buffers, and slots.
- Recheck Cython and representative extension builds on supported Linux
  before declaring the API usable. Use 32-bit/limited-API failures to expose
  layout and export assumptions.

**Exit gate:** `_testcapi` builds, the applicable CPython 3.13 C-API suite runs,
representative native extensions import and execute, and remaining ABI gaps
are explicitly tracked by API symbol/behavior rather than as a generic
failure.

### 6. Port and reconcile test suites

- Port relevant CPython 3.13 regression cases into local tests before or
  alongside implementation changes.
- Restore PyPy-specific stdlib test modifications after the import; never
  erase a skip or adaptation without confirming it no longer applies.
- Run behavior tests directly on CPython 3.13 and PyPy where possible. A test
  that passes both is stronger evidence than a copied expected result.
- Track compatibility results by category and subsystem. Separate actual
  PyPy defects, test implementation assumptions, CPython-only internals,
  unsupported optional dependencies, flaky tests, and platform-specific gaps.
- Add focused fuzz/differential campaigns for parser recovery, compiler
  output, string/annotation behavior, collections, serialization, and
  C-API boundary inputs. Keep minimized reproducers as permanent tests.

**Exit gate:** the 3.13 compatibility matrix is populated from executed tests,
not estimates, and all actionable regressions have either an issue/owner or a
permanent focused test.

### 7. Translated compatibility validation

Run in increasing cost:

1. Focused untranslated parser/compiler/runtime suites with PyPy2.
2. Direct app-level tests with CPython 3.13 for differential confirmation.
3. CI-equivalent RPython shard suites and `py3-distance`.
4. Linux64 JIT and `-O2` translations.
5. Translated CPython regression suite and `extra_tests`.
6. Cython/representative extension build and C-API tests.
7. Platform smoke translations where maintainers can provide the existing
   Linux32, ARM64, macOS, Windows, and reverse-debug infrastructure.

For each tier, capture command, commit, host/build options, exact counts,
timeouts, crashes, and known skips. Use the passing 3.12 branch as the
regression baseline where 3.13 adds no behavioral change.

**Final exit gate:** the branch can build a translated PyPy reporting the
selected CPython 3.13.x version, execute a documented smoke corpus, run the
untranslated and translated core suites, compile/load C-API test extensions,
and publish a subsystem-level CPython compatibility baseline with remaining
gaps classified and owned. Release packaging and official branch promotion
remain separate work.

## PR decomposition and dependency order

1. Baseline/governance and CPython delta inventory.
2. Parser/tokenizer and AST/grammar ports.
3. Compiler/code-object/bytecode/import/marshal ports.
4. Runtime and builtin semantics, normally one subsystem per PR.
5. Stdlib vendor import, followed by PyPy-adaptation restoration as reviewable
   integration commits.
6. C-API header/symbol batches, followed by semantic C-API fixes.
7. Test-port/fuzz/compatibility fix batches.
8. Compatibility report and translated validation hardening.

Keep branch-merge conflict fixes close to the commits that introduce
divergence. Shared RPython/tooling fixes should be landed on `main` and merged
down, not copied into isolated 3.13-only commits.

## Risks and controls

- **Very large CPython jump:** enforce the cumulative 3.12→3.13 inventory and
  require provenance for each behavior.
- **Translation-host constraints:** reject Python 3-only syntax in
  interpreter-level/RPython paths; keep `py3-distance` and untranslated tests
  as early gates.
- **Stdlib patch loss:** require a clean vendor branch plus restoration review;
  compare PyPy-specific hunks before and after the merge.
- **Bytecode overfitting:** test observable semantics and external artifacts,
  not CPython opcode numeric identity.
- **C-API “symbol success” masking behavioral gaps:** require C extension
  behavior, layout, error, reference, buffer, and ABI tests in addition to
  compilation.
- **Test-suite noise:** record CPython-direct baselines and categorize skips;
  do not present “passes on CPython” or skipped tests as PyPy success.
- **Branch drift:** merge `py3.12` regularly and keep shared work flowing from
  `main`.
- **Resource-heavy long tail:** prioritize Linux64 and untranslated
  testability first, then use existing platform CI for release-adjacent
  confidence.

## Notes from the approved scope

- Target: maintainable translated compatibility branch, not a release.
- Lineage: `py3.13` forked from `py3.12`, with `py3.12` merged regularly.
- Baseline: latest stable CPython 3.13.x at implementation start.
- Remote workflow: develop/push on the contributor's fork; seek maintainer
  agreement before requesting an upstream `pypy/py3.13` integration branch.
- Compatibility requirement: implement the complete observable 3.12→3.13
  delta on the dedicated `py3.13` line.
