# Python 3.13 testing ledger

This file records validation layers, results, fixes, and deferred follow-up for
the `py3.13` compatibility work. It complements `313-inventory.md`: the
inventory describes feature status, while this ledger records how that status
was exercised.

## Environment

- Branch: `py3.13`
- Host commit: updated at each checkpoint below
- Translation host: PyPy 2.7.18 / PyPy 8.1.1
- Untranslated fallback: Python 2.7.18
- Prebuilt source-overlay runtime: `/home/oliver/bin/pypy3.12`
- Platform: Linux x86-64

## Classification

- **pass**: required behavior verified
- **fixed**: failure attributable to the port and corrected during testing
- **prebuilt gap**: requires a translated 3.13 interpreter/native companion
- **platform**: requires another OS or unavailable native capability
- **CPython-specific**: intentionally not applicable to PyPy
- **deferred**: actionable but not safe to fix without a separate runtime/build
  phase

## Checkpoint 1: test infrastructure

The available Python 2 host and an existing `pypy/goal/pypy-c` were identified.
The goal binary is still Python 2 and is not a translated 3.13 test target.

## Layer 1: untranslated and interpreter-level

- **pass**: parser/AST/symtable:
  `pypy pytest.py -q pypy/interpreter/pyparser/test/test_pyparse.py
  pypy/interpreter/astcompiler/test/test_astbuilder.py
  pypy/interpreter/astcompiler/test/test_symtable.py`
  -> 286 passed.
- **pass**: Unicode 15.1 and itertools:
  `pypy pytest.py -q rpython/rlib/unicodedata/test/test_unicodedata.py
  pypy/module/itertools/test/apptest_itertools.py`
  -> 44 passed.
- **pass**: namespace compatibility smoke -> 2 passed.
- **pass**: compiler app-level PEP 695/static/docstring selection -> 2 passed.
- **fixed**: AST constructor translation used builtin `any()`, descriptor
  warning code used invalid specialization, format optimization mixed `None`
  and integers/strings, static-attribute collection used non-RPython `set`,
  `sorted`, and opaque AST union accesses, and memoryview error formatting
  passed list objects to `%s`. Each issue was reproduced during a full
  translation and made RPython-compatible.

## Layer 2: direct app-level

The historical `-D/-A` harness is not usable for this checkout:

- `-D` imports `apptest_itertools.py` on the Python 2 host and fails on
  `itertools.pairwise`.
- `-A --python=/home/oliver/bin/pypy3.12` reaches the legacy
  `TinyObjSpace`, which lacks `_cached_compile`.

This is a **tooling gap**, not a product failure. Equivalent app behavior was
instead exercised with source-overlay regression suites and the translated
interpreter.

## Layer 3: RPython subsystem tests

- `testrunner/runner.py` requires `PYTHONPATH` and an explicit logfile; direct
  positional file invocation is not supported.
- **fixed**: the Unicode 15.1 generator copied leading spaces from
  `EastAsianWidth.txt`, causing `U+231A` to report `N` instead of `W`.
  Generation strips fields now.
- **pass** after regeneration: itertools + unicodedata RPython files -> 34
  passed.

## Layer 4: translated executable

Command:

```text
PYTHONPATH=$PWD pypy rpython/bin/rpython -Ojit \
  pypy/goal/targetpypystandalone.py
```

The full translation completed in 1342.7 seconds. It still reports
`Python 3.12.15` from existing version metadata, so executable work is not yet
evidence for the advertised 3.13 version bump.

The generated binary is `pypy3.12-c`. Stale ignored bytecode from the prebuilt
3.12 runtime caused bad-magic imports and CFFI failures; after removing only
untracked `.pyc`/empty `__pycache__` files, the binary started and all CFFI
companions rebuilt successfully.

Translation initially failed in annotation/Rtyping and exposed four port-side
issues, all fixed:

- invalid `specialize.arg` on the file-descriptor boolean warning helper;
- AST constructor use of builtin `any()` and mixed `None`/integer/string return
  types in percent-format optimization;
- RPython access/narrowing and sorting for type parameters/static class
  attributes;
- list arguments passed to `oefmt("%s")` in the `__pypy__.newmemoryview`
  validation path.

The second complete build finished in 1,349.3 seconds and all CFFI companions
built without being skipped.

First translated focused run: 10 files, 1,323 tests.

- `test_compileall`: two failures were a test-environment artifact because the
  parent command exported `PYTHONDONTWRITEBYTECODE`; rerunning normally passed
  143 tests with 6 skips.
- `test_ctypes`: cannot run native `_ctypes_test` cases because that companion
  is not built; excluded from the pure-Python gate.
- `test_doctest`: source CLI unpacking was fixed for the new three-field
  `TestResults`; residual failures are two runtime divergences:
  classmethod/property chaining and PyPy traceback filename/whitespace detail.
- `test_itertools`: found a real `batched` signature issue. `strict` is now
  keyword-only via gateway `__kwonly__`; source tests pass, but the translated
  binary required a rebuild to exercise this correction.

Final translated focused run after the rebuild: 8 files, 1,205 tests, 212
skips, 2 failures. The only failures are `test_doctest`:

- chained `@classmethod @property` still returns a bound method instead of
  evaluating the property;
- one doctest output assertion depends on CPython traceback filename/indent
  formatting.

All other focused translated suites passed, including `test_itertools`
strict/keyword-only behavior and `test_compileall`.

## Layer 5: translated extras

- **pass**: relevant extra tests (`itertools`, generic alias, structseq,
  traceback suggestions, venv, os, startup, PyREPL) -> 72 passed, 1 skipped.
- **pass**: translated native-companion smoke imported SQLite, SSL, lzma,
  hashlib/BLAKE2, gdbm, curses, syslog, grp and resource.
- **deferred**: `extra_tests/test_unicode.py` cannot collect until Hypothesis
  is installed in the translated/prebuilt Python environment.

## Remaining

- Treat chained `classmethod`/`property` and traceback formatting as RT-layer
  runtime divergences until a dedicated frame/descriptor port decides whether
  exact CPython behavior is required.
- Complete RT-01 live `frame.f_locals` proxy testing in a later runtime layer.
- SL-07 Windows mmap SEH hardening and SL-08 Windows chmod/realpath plus
  `posix_spawn` remain platform blockers.
- Version metadata and a full translated regression baseline still depend on
  the intended 3.13 version-bump/build phase.

