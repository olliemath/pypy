# PyPy 3.13 compatibility inventory

This is the Phase 1 work queue for the CPython 3.12 to 3.13 port.  The pinned target is CPython `v3.13.18`
(`0d4bd512fc429e3d4eacdd113c975e161f21644d`).  The inherited implementation
is CPython 3.12.15-compatible code at tag `v3.12.15`
(`f9e83c56c657be0a74ede2b5c523de4f9191d117`).

The source of truth for a row is the named CPython "What's New" section and
the CPython files at the pinned tag.  References should not be silently
advanced to a later CPython release.

## Scope and audit method

The complete source delta was obtained with:

```console
git diff v3.12.15 v3.13.18 -- \
    Grammar Parser Python.asdl Python Objects Include Modules Lib Tools Misc
```

The audit contains 2 changed Grammar files, 26 Parser files, 113 Python files,
113 Objects files, 224 Include files, 423 Modules files, 1,308 Lib files,
190 Tools files, and 103 Misc files.  The large Lib and test count does not
constitute independent work for each changed line: module rows below aggregate
the behavior that must survive the reviewed standard-library import.  Native
CPython internals that do not have observable Python, C-API, or build-contract
equivalents are recorded separately as not applicable.

An owner is a named workstream role, not yet a claim that a maintainer has
accepted the work:

| Owner | Responsibility |
| --- | --- |
| parser/compiler | tokenizer, PEG grammar, ASDL, symbol table, compiler, bytecode and import/marshal metadata |
| runtime | frames, functions, descriptors, exceptions, builtins and core object-space semantics |
| object-space | numeric, container, buffer, string, singleton and protocol implementations |
| stdlib | vendored `Lib/` integration, PyPy adaptations and CPython test reconciliation |
| C-API | headers, symbols, layouts, `_testcapi`, `cpyext` and extension compatibility |
| platform/tooling | command line, dependencies, test tooling and non-language build contracts |
| governance | decisions, exceptions, compatibility reporting and dependency coordination |

Compatibility status uses `test-only`, `implemented`, `blocked`, `intentional
divergence`, or `CPython-specific/not applicable`.  Phase 1 rows start as
`test-only`: the expected behavior is inventoried, but implementation and the
permanent test are still pending.  A row moves to `implemented` only after
its listed test is executable on PyPy.  `blocked` requires a named dependency;
the other terminal states require review notes.

## Parser, compiler, code and import

| ID | Complexity | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PC-01 | medium | 3.13 `locals()` snapshots and implicit `exec`/`eval` namespaces (PEP 667) | implemented | parser/compiler + runtime | 3.13 `whatsnew313-locals-semantics`; `Python/bltinmodule.c`, `Python/frame.c` | `pypy/interpreter/pyframe.py`, `pypy/interpreter/pyopcode.py`, builtin and interpreter tests | Focused tests pass for optimized-scope snapshot identity/content, mutations, comprehensions, module/class mappings and implicit namespace isolation; live `f_locals` proxy work belongs to RT-01 |
| PC-02 | low | 3.13 docstring whitespace normalization | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/compile.c`, `Python/codegen.c` | `pypy/interpreter/astcompiler/codegen.py`, `astcompiler/test/` | CPython 3.13 edge cases pass for module, class, sync/async function `__doc__`, function constants, optimize=2 removal and non-docstring literals |
| PC-03 | medium | 3.13 annotation-scope lambdas and comprehensions | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/symtable.c`, `Python/codegen.c` | `pypy/interpreter/astcompiler/symtable.py`, codegen, tests | CPython 3.13 cases pass for nested lambdas and all comprehension forms in class aliases, generic bases and bounds, while class/global and type-parameter closure resolution remain distinct |
| PC-04 | low | 3.13 relative `__future__` imports no longer activate futures | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/compile.c`, `Parser/` | `pypy/interpreter/pyparser/future.py`, parser/astcompiler tests | Existing `level == 0` behavior is pinned for one/multi-dot imports, annotations, unknown features, runtime imports and misplaced later absolute future statements |
| PC-05 | low | 3.13 `global` declaration in `except` with use in `else` | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/symtable.c` | `pypy/interpreter/astcompiler/symtable.py`, `test_symtable.py` | Existing symbol analysis is pinned for `except` and `except*`, including global reads in `else` and rejection when the global name is the handler target |
| PC-06 | medium | 3.13 strict `ast.AST` construction and `_field_types` opt-in | implemented | runtime | 3.13 `ast`; `Parser/Python.asdl`, `Python/Python-ast.c`, `Lib/ast.py` | generated `pypy/interpreter/astcompiler/ast.py`, `asdl_py.py`, `_ast` tests, `lib-python/3/ast.py` | Native optional/list/context defaults, required and unknown-field warnings, custom subclass opt-in, `_field_types` metadata, `ast.dump(show_empty=...)`, and reproducible generation pass |
| PC-07 | medium | 3.13 `ast.parse` / `compile` optimized-AST support | implemented | parser/compiler | 3.13 `ast`, `compile`; `Python/compile.c`, `Parser/asdl_c.py` | `lib-python/3/ast.py`, `_ast` flag export, compiler AST-only paths and optimizer | `PyCF_OPTIMIZED_AST` and `ast.parse(optimize=...)` optimize source and AST-object inputs while raw AST requests remain unchanged; `__debug__`, numeric/collection and percent-format folds are covered |
| PC-08 | medium | 3.13 class metadata `__static_attributes__` / `__firstlineno__` | implemented | parser/compiler + runtime | 3.13 "Other Language Changes"; `Python/compile.c`, `Objects/typeobject.c` | `pypy/interpreter/astcompiler/codegen.py`, `pypy/objspace/std/typeobject.py`, class compiler/runtime tests | Class namespaces expose sorted, deduplicated static assignments and first-line metadata; nested scope boundaries, metaclasses, direct `type(...)`, and `__module__` invalidation pass |
| PC-09 | high | 3.13 public opcode / disassembly contract | implemented | parser/compiler + stdlib | 3.13 `dis`, "CPython Bytecode Changes"; `Lib/opcode.py`, `Lib/dis.py` | `lib-python/3/dis.py`, `opcode.py`, `pypy/module/_opcode/`, PyPy code-object readers | 3.13 `Instruction`, labels, `show_offsets`, cache metadata, line-start `None`, exception labels and opcode export changes are covered while retaining PyPy opcode identities |
| PC-10 | medium | 3.13 executable code support in `marshal(..., allow_code=False)` | implemented | parser/compiler | 3.13 `marshal`; `Python/marshal.c`, `Lib/test/test_marshal.py` | `pypy/module/marshal/`, `pypy/objspace/std/marshal_impl.py`, import/C-API tests | All four marshal APIs accept keyword-only `allow_code`; nested code is rejected by dump/load paths while ordinary data and default/true behavior remain unchanged |

## Interpreter runtime, object space and builtins

| ID | Complexity | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RT-01 | high | 3.13 live `frame.f_locals` proxy and synchronization semantics (PEP 667) | test-only | runtime | 3.13 `whatsnew313-locals-semantics`; `Objects/frameobject.c`, `Python/ceval.c` | `pypy/interpreter/pyframe.py`, execution context, frame/type tests | Differential matrix of proxy mapping protocol, writes, deletes, closures, tracing and suspended frames; snapshot semantics are covered by PC-01 |
| RT-02 | high | 3.13 finalization exception and affected thread/fork/subprocess calls | implemented | runtime + stdlib | 3.13 `PythonFinalizationError`; `Python/errors.c`, `Modules/_threadmodule.c` | exception definitions, `_thread`, `posix`, subprocess app tests | Finalization begins before thread shutdown and `atexit`; the new exception hierarchy and guarded thread, fork, forkpty and preexec paths are pinned |
| RT-03 | low | 3.13 `exec` and `eval` keyword globals/locals | implemented | runtime | 3.13 "Other Language Changes"; `Python/bltinmodule.c` | `pypy/module/__builtin__/`, app-level builtin tests | Existing gateways pass keyword globals/locals, implicit counterpart behavior, duplicate arguments and invalid mappings; focused app tests pin the contract |
| RT-04 | low | 3.13 `property.__name__` and class metadata runtime access | implemented | runtime | 3.13 "Other Language Changes"; `Objects/descrobject.c` | `pypy/module/__builtin__/descriptor.py` and builtin descriptor tests | Property names come from `__set_name__` or the getter, can be overwritten/cleared, survive copies, and preserve missing/error behavior |
| RT-05 | medium | 3.13 frame clearing, chained classmethod removal and descriptor behavior | implemented | runtime | 3.13 removals; `Objects/frameobject.c`, `Objects/funcobject.c` | `pypy/interpreter/pyframe.py`, classmethod/descriptor implementation | Suspended generator frames raise `RuntimeError`, while executing frames remain blocked; classmethod no longer delegates its wrapped descriptor |
| RT-06 | medium | 3.13 I/O finalizer unraisable errors and file-descriptor bool warnings | implemented | runtime | 3.13 `io` and "Other Language Changes"; `_io`, `Modules/posixmodule.c` | `_io`, posix/fd validation and unraisablehook paths | Native and pure `_io` finalizers report `close()` failures; POSIX and path/file APIs warn for bool descriptors |
| RT-07 | low | 3.13 `_thread` main-interpreter introspection contract | implemented | runtime + stdlib | 3.13 porting notes; `Modules/_threadmodule.c`, `Lib/threading.py` | thread module and `lib-python/3/threading.py` | `_is_main_interpreter` is available on main/worker threads, and `threading.py` keeps the CPython fallback for modules without the helper |
| RT-22 | low | CPython 3.13 free-threaded and JIT execution engines | CPython-specific/not applicable | runtime | 3.13 PEP 703/744; PyPy `pypy/doc/faq.rst`, `pypy/doc/architecture.rst` | PyPy retains its GIL and its separate RPython tracing JIT; no direct CPython VM source port | Confirmed as a CPython-specific implementation detail. Observable C-API/threading contracts remain covered by CA-02 and runtime rows, not by this item. |
| RT-24 | high | 3.13 interactive shell, color and history | implemented | runtime + tooling | 3.13 better interactive interpreter; `pypy/doc/release-v7.3.17.rst`, `release-v7.3.18.rst` | inherited `lib_pypy/pyrepl/`, `lib-python/3/_colorize.py`, `site.py`, traceback and pyrepl tests | Backported before `py3.13`: multiline history, F1/F2/F3, bracketed paste, REPL commands, syntax coloring, `PYTHON_BASIC_REPL`, `PYTHON_HISTORY`, and color environment controls already exist with CPython-derived tests |

## Standard library, removals and test integration

Phase 4 will import an exact CPython 3.13 `Lib/` vendor line and restore PyPy
adaptations.  The rows here prevent that vendor operation from substituting
for behavior review.

| ID | Complexity | Origin / module family | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SL-01 | medium | 3.13 new `dbm.sqlite3`, default dbm backend and clear methods | implemented | stdlib | 3.13 `dbm`; `Lib/dbm/` | `lib-python/3/dbm/`, sqlite optional dependency tests | SQLite is the default new backend with `whichdb` detection; all backends support `clear`, and read/write, read-only, corruption and missing-file cases are covered |
| SL-02 | medium | 3.13 new APIs in `argparse`, `base64`, `copy`, `glob`, `ipaddress`, `math`, `statistics` | implemented | stdlib | 3.13 improved modules; corresponding `Lib/*.py` | corresponding `lib-python/3` files and tests | Deprecated argparse actions/subcommands, Z85, `copy.replace` protocols, glob regex translation, IPv4-mapped, `math.fma`, and KDE APIs are covered |
| SL-03 | medium | 3.13 `array('w')`, `MutableSequence` behavior and `re` naming | implemented | stdlib + runtime | 3.13 `array`, `re`; `Modules/arraymodule.c`, `Lib/re/` | array module, stdlib `re`, `test_array` / `test_re` | UCS-4 `array('w')`, Unicode conversion/pickling support, `clear()`, MutableSequence behavior, and `PatternError is error` are covered |
| SL-04 | high | 3.13 asyncio queue shutdown, server close, TaskGroup cancellation and task-factory behavior | implemented | stdlib | 3.13 `asyncio`; `Lib/asyncio/`, `Lib/test/test_asyncio/` | `lib-python/3/asyncio/` and matching tests | Queue shutdown/drain, active-client close/abort, TaskGroup cancellation counts/coroutine cleanup, and task-factory kwargs/name behavior are covered |
| SL-05 | medium | 3.13 email safety, enum public `EnumDict`, fractions formatting | implemented | stdlib | 3.13 module sections; `Lib/email`, `enum.py`, `fractions.py` | matching stdlib modules/tests | Existing generated-header/strict-address safeguards pass; `EnumDict` is public with member names, and general Fraction formatting supports sign/alignment/fill/grouping |
| SL-06 | medium | 3.13 importlib resource directory access and deprecation contract | implemented | stdlib | 3.13 `importlib`; `Lib/importlib/resources/` | `lib-python/3/importlib/resources/`, tests | Functional APIs accept multiple path components and directories, keyword encoding semantics and `contents` deprecation are pinned |
| SL-07 | high | 3.13 `marshal`, `mimetypes`, `mmap`, `pathlib`, `queue`, `random`, `shutil` changes | blocked | stdlib + runtime | 3.13 improved modules; corresponding `Lib/` and `Modules/` files | stdlib files plus native mmap/path/process support | Implemented `marshal` allow-code (PC-10), file MIME guessing, mmap `trackfd`/seek return/seekable, pathlib URI/parser/matching/symlink APIs, queue shutdown, random CLI and shutil chown flags; remaining blocker is Windows mmap access-violation hardening, which requires native Windows SEH/RPython work and validation |
| SL-08 | high | 3.13 `os`, `os.path`, `subprocess`, timerfd and process CPU count | blocked | runtime + stdlib | 3.13 `os`, `os.path`, `concurrent.futures`, `multiprocessing`, `subprocess`; `Modules/posixmodule.c` | posix module, `lib-python/3/os.py`, process/thread pool modules | Implemented `process_cpu_count` overrides/pool use, Linux timerfd APIs, Windows reserved-path/isabs semantics, and subprocess closefrom selection; remaining blockers are Windows chmod/lchmod/realpath native support and PyPy's missing `os.posix_spawn`/closefrom implementation and platform tests |
| SL-09 | high | 3.13 `sqlite3`, `ssl`, compression/archive metadata and ZIP64 | implemented | stdlib + platform/tooling | 3.13 module sections; `Modules/_sqlite`, `_ssl`, `_zipimport`, `Lib/zipfile.py` | corresponding modules in `pypy/module/` and `lib-python/3` | SQLite unclosed-connection warnings and filtered dumps, strict/partial-chain default SSL flags, compressed/archive `name`/binary `mode`, ZIP64 EOCD/extra fields and lazy invalidation are covered |
| SL-10 | high | 3.13 `typing` PEP 696/702/705/742, import performance and typing removals | implemented | stdlib | 3.13 typing features/removals; `Lib/typing.py`, `Lib/warnings.py` | `lib-python/3/typing.py`, warnings, type-parameter parser/compiler and tests | Type defaults now flow through AST, parser, lazy runtime introspection and generic/alias substitution; ReadOnly/TypeIs/protocol helpers, PEP 702 deprecations and 3.13 typing namespace/constructor removals are covered |
| SL-11 | medium | 3.13 PEP 594 and other stdlib removals | implemented | stdlib + governance | 3.13 "Removed Modules And APIs"; `Lib/`, `Modules/` | `lib-python/3`, `pypy/module/`, `lib_pypy/` | Removed the PEP 594 modules, `lib2to3` and `tkinter.tix` plus PyPy audioop/crypt helpers, and removed legacy regex, locale, metadata, unittest, urllib, turtle, configparser and webbrowser APIs with focused tests and dependency cleanup |
| SL-12 | high | 3.13 build/import removals and dependency shifts | implemented | platform/tooling + stdlib | 3.13 "Build Changes" and removals; `configure`, `Modules/Setup`, `pybuilddir.txt` | PyPy translation config, CFFI modules and external dependency build scripts | SQLite CFFI builds now enforce 3.15.2+, while removed audioop/crypt build hooks are gone; CPython-specific Autoconf/libmpdec/mimalloc/trace-ref/pkg-config/limited-API and platform tier changes are recorded as inapplicable to PyPy's RPython build |
| SL-27 | high | PyPy adaptation preservation during stdlib import | implemented | stdlib + governance | `lib-python/stdlib-upgrade.txt` and local history; CPython 3.13 `Lib/test` | `lib-python/3`, `lib_pypy/`, `lib-python/stdlib-version.txt` | Baseline-to-HEAD marker audit and paired regression runs found no lost source adaptations; the removed marker files are the intentionally deleted PEP 594 modules, while `dis` and SQLite retain their PyPy-specific paths |
| SL-28 | high | CPython regression test reconciliation | implemented | stdlib + governance | 3.13 `Lib/test`; 830 files changed or added in the pinned delta | `lib-python/3/test/`, local object/module/app tests | A 477-file full run reconciled the failures; source defects in dumb DBM, venv upgrade, type aliases, locale exports and `_io` test teardown were fixed, with every residual assigned to native/prebuilt, mixed-layout, or CPython-internal capability categories below |
| SL-29 | medium | Remaining 3.13 module deltas: `compileall`, `configparser`, `ctypes`, `doctest`, `itertools`, `pdb`, `site`, `tempfile`, `time`, `tkinter`, `traceback`, `types`, `unicodedata`, `venv`, `warnings` and `zipimport` | implemented | stdlib | 3.13 improved modules; corresponding `Lib/` and native `Modules/` source/tests | matching `lib-python/3` and native modules | Worker/unnamed-section, doctest skip/color, strict batching, immediate PDB, Tk widget/image APIs, traceback metadata, namespace initialization, Unicode 15.1 and SCM-ignore behavior are covered; already-landed ctypes/site/tempfile/warnings/ZIP64 behavior is retained |

### SL-27 adaptation audit

The comparison baseline is `6a564c27a3c44b06dc4df8739267975fc85c73dd`, the inherited
3.12 tip. The explicit-marker inventory moved from 325 markers in 121 production
files to 316 markers in 118 files. The only marker files removed are `aifc`,
`sunau`, `_crypt`, and `audioop`, all intentionally deleted by PEP 594 in SL-11;
`sqlite3.dump` gained a PyPy fallback for malformed foreign-key schema probes.
The `dis` markers moved during the 3.13 disassembly port but all PyPy opcode and
cache branches remain.

| Module | Inherited `pypy3.12` | Checkout 3.13 source | Disposition |
| --- | --- | --- | --- |
| `bz2` | pass | pass | retained buffer-view adaptation |
| `hashlib` | pass | source-tree run blocked | `_blake2`/`_sha3` CFFI companions are not present in the prebuilt interpreter checkout, not a source regression |
| `pathlib` | pass | pass | retained recursion/cache adaptations |
| `lzma` | 1 failure | pass | uninitialized decompressor path now uses the local fixed source |
| `wave` | pass | pass | buffer-view adaptation retained by the module still shipped |
| `functools` | pass | pass | hidden-applevel and instance-check adaptations retained |
| `pickle` | pass | pass | `__pypy__` builders/buffer paths retained |
| `code` | pass | pass | PyPy traceback routing retained |
| `trace` | 3 failures | pass | local PyPy tracing adaptations retained and the 3.13 suite reconciled |
| `types` | pass | pass | PyPy descriptor definitions retained |
| `dis` | 61 failures | old prebuilt `_opcode` lacks `ENABLE_SPECIALIZATION` | translated source exposes the symbol; this is not a stdlib adaptation loss |
| `sqlite3` | pass | pass | PyPy backend remains compatible with the new dump contract |

### SL-28 regression reconciliation

The full checkout run used the prebuilt `pypy3.12` plus
`PYTHONPATH=lib-python/3:lib_pypy` and executed 477 test files: 39,886 cases,
32 assertion failures, 4,230 skips, five environment-change reports, one
no-tests file, and nine resource denials. After fixing dumb DBM backup creation,
venv upgrades of symlinked executables, type-alias metadata/argument
preservation, `locale.__all__`, and explicit GC/skip handling for `_io`
finalizers, four deterministic suites passed on rerun. Two transient
concurrent/HTTP failures also cleared, leaving 37 classified failures (5,752
cases, 27 assertion failures, 460 skips, one environment-change report).

| Category | Residual suites |
| --- | --- |
| PyPy runtime/native behavior gaps | `test.test_asyncio.test_futures`, `test.test_asyncio.test_runners`, `test_builtin`, `test_complex`, `test_coroutines`, `test_exception_group`, `test_frozen`, `test_gc`, `test_generators`, `test_genericalias`, `test_os`, `test_peepholer`, `test_posix`, `test_range`, `test_warnings`, `test_with` |
| Prebuilt interpreter or optional native capability mismatch | `test___all__`, `test_ast`, `test_compile`, `test_dict_version`, `test_dis`, `test_embed`, `test_getpath`, `test_hashlib`, `test_stable_abi_ctypes`, `test_symtable`, `test_type_comments`, `test_type_params`, `test_unparse`, `test_zipfile`, `test_zipimport` |
| Mixed installed/prebuilt and checkout source/test layout | `test.test_inspect.test_inspect`, `test.test_pydoc.test_pydoc`, `test_importlib`, `test_sys`, `test_tabnanny`, `test_unittest` |

The native mismatch group is not a success-shaped fallback: it records the exact
old-prebuilt gaps (`ENABLE_SPECIALIZATION`, AST default fields, `_symtable`,
`gc.get_debug`, `_testcapi` version APIs, `_opcode`/frozen zipimport, missing
`_blake2`/`_sha3` companions, CPython C API expectations, generator-throw
warnings and interpreter position/error behavior). The mixed-layout group comes
from subprocesses resolving the installed 3.12 stdlib/support while the parent
test process resolves checkout 3.13 source. No remaining failure was classified
as a lost PyPy stdlib adaptation.

### PT-01 environment and command-line audit

`PYTHON_CPU_COUNT` and `-X cpu_count=N` override both `os.cpu_count()` and
`os.process_cpu_count()`; `-X` takes precedence and `-I` ignores the environment.
`PYTHON_HISTORY` changes the PyREPL/readline history path, `PYTHON_BASIC_REPL`
disables PyREPL, and `PYTHON_COLORS`, `NO_COLOR`, and `FORCE_COLOR` control
terminal colorization.

PyPy parses `-X frozen_modules=...` and `-X perf_jit` into `sys._xoptions`, as it
does other implementation-specific options, but neither changes runtime
behavior. CPython's frozen-loader switch and frame-pointer-free perf support are
tied to CPython's bootstrap importer and JIT implementation; they are not a
portable PyPy compatibility contract. PyPy likewise does not consume
`PYTHON_FROZEN_MODULES` or `PYTHON_PERF_JIT_SUPPORT`. These should be described
as accepted CPython-specific divergences rather than release promises.

### SL-29 remaining-module audit

| Module | 3.13 implementation |
| --- | --- |
| `compileall` | CLI concurrency defaults to worker auto-selection, exercising `os.process_cpu_count` through `ProcessPoolExecutor` |
| `configparser` | `allow_unnamed_section` and `UNNAMED_SECTION` parse, mutate and round-trip top-level options |
| `ctypes` / `tempfile` | Existing PyPy metaclass and `0o700` directory-creation implementations already satisfy the observable contract; focused suites pass |
| `doctest` | `TestResults.skipped` is recorded while two-item unpacking remains compatible, and failures use the shared color policy |
| `itertools` | `batched(..., strict=True)` rejects an incomplete final batch |
| `pdb` | `set_trace()` enters at the current call frame, and debugger scripts retain `-P`/safe-path behavior |
| `site` | UTF-8-first `.pth` decoding was already present |
| `time` | Windows wall time uses `GetSystemTimePreciseAsFileTime`; monotonic time already delegates to the 3.13 PyTime implementation using `QueryPerformanceCounter` |
| `tkinter` | Busy/after-info APIs, enhanced WM and text-count results, and `PhotoImage` copy/read/data/write options were added |
| `traceback` | `exc_type_str`, `save_exc_type`, deprecated `exc_type`, and recursive `show_group` formatting are available |
| `types` | `SimpleNamespace` accepts one mapping or iterable of pairs |
| `unicodedata` | Generated and selected Unicode 15.1 database; `stringprep` is pinned to 15.1 |
| `venv` | Opt-in/opt-out SCM ignore file API and `--without-scm-ignore-files` create `.gitignore` |
| `warnings` / `zipimport` | PEP 702 decorator and ZIP64/cache behavior were already implemented in SL-10 and SL-09 |

The direct checkout validation used the pre-3.13 prebuilt interpreter, so the
native-only updates (`itertools`, `SimpleNamespace`, Windows clock selection,
Tkinter CFFI and frozen zipimport) compile in source or run focused RPython
tests but require a translated 3.13 interpreter for end-to-end execution.

## C API, ABI and extension compatibility

| ID | Complexity | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CA-01 | medium | 3.13 `PyTime` public C API | test-only | C-API | 3.13 "New C API"; `Include/cpython/pytime.h` | `pypy/module/cpyext/include/pytime.h`, `src/pytime.c`, API exports/tests | Port `_testcapi` symbol, clock, range and rounding cases |
| CA-02 | high | 3.13 monitoring and `PyMutex` APIs | test-only | C-API + runtime | 3.13 PEP 669/PyMonitoring/PyMutex sections; `Include/monitoring.h`, `Include/cpython/pyhash.h` | cpyext API/header/export definitions and interpreter event hooks | Compile symbol probes, then verify event identity/order and lock blocking/error semantics |
| CA-03 | high | 3.13 strong-reference and optional-item/attribute APIs | test-only | C-API | 3.13 dict/mapping/object APIs; `Include/cpython/*.h` | cpyext collection/object/frame modules and tests | Exercise present/missing/error values, reference ownership, NULL and exception state |
| CA-04 | high | 3.13 constants, finalization, list, int, module, hash and audit APIs | test-only | C-API | 3.13 "New C API"; matching `Include/` and `Objects/` implementations | cpyext API implementations, headers and focused C tests | One compile-and-behavior extension test per symbol family, including reference ownership and overflow |
| CA-05 | high | 3.13 managed dict, ref tracer, thread-state and type-name APIs | test-only | C-API | 3.13 new C API; `Include/internal`, `Objects/typeobject.c` | cpyext type/frame/refcount/thread APIs | Validate traverse/clear callbacks, get/clear tracer behavior, NULL thread state and qualified names |
| CA-06 | high | 3.13 argument parsing, keyword constness, Unicode name formats and hash/error behavior | test-only | C-API | 3.13 "Changed C APIs"; `Python/getargs.c`, Unicode/object headers | cpyext getargs, string/object and type API | Port C/C++ compile checks and `%T/%N`, borrowed error, non-ASCII keyword cases |
| CA-07 | medium | 3.13 removed/deprecated C APIs and limited API promotion | test-only | C-API + governance | 3.13 removed/deprecated/limited C API sections; `Misc/NEWS.d/3.13.0*` | public/private headers, exports and compatibility stubs | Classify retained compatibility shims versus removals; compile Limited API examples |
| CA-08 | high | 3.13 PEP 667 frame C APIs and locals reference semantics | test-only | C-API + runtime | 3.13 PEP 667 C porting notes; `Include/cpython/frameobject.h` | cpyext frameobject and `pypy/interpreter/pyframe.py` | Compare borrowed/strong refs, snapshot versus proxy and mutation/write-through behavior |
| CA-17 | medium | Header ABI/version metadata | test-only | C-API | 3.13 `patchlevel.h`, `pyport.h` and ABI data | `pypy/module/cpyext/include/`, `pypy/module/sys/version.py`, package config | Compile version probes, inspect ABI suffixes and validate advertised 3.13.18 values |

## Command-line, platform, build and governance

| ID | Complexity | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PT-01 | medium | 3.13 environment/CLI additions: frozen modules, perf JIT, history, CPU count | implemented | platform/tooling | 3.13 "Other Language Changes"; `Modules/main.c`, Python configuration | entry point/configuration, `sys.flags`, environment handling | CPU-count overrides, configurable history, basic-REPL selection and color controls are supported; frozen-loader and perf-JIT switches are accepted `-X` names but intentional CPython-specific divergences |
| PT-05 | low | CPython 3.13 mobile and WebAssembly platform tier changes | CPython-specific/not applicable | platform/tooling | 3.13 PEP 730/738 and 3.13 build changes | no automatic platform promise; existing PyPy platform matrix | Record unsupported/maintainer-dependent platforms rather than adopting CPython platform tiers |
| PT-06 | low | CPython 3.13 build flags and release tooling changes | CPython-specific/not applicable | platform/tooling | 3.13 "Build Changes"; CPython `configure.ac`, release tooling | only dependencies that are shared by PyPy extensions/CFFI | Audit extension/native module requirements; do not copy CPython configure or release policy |
| PT-07 | high | CPython-specific `_testcapi` internals and layout assumptions | test-only | C-API | 3.13 `Modules/_testcapimodule.c`, `Lib/test/test_capi/` | `lib_pypy/_testcapi*`, `extra_tests/`, CPython suite import | Make it compile, then annotate CPython-object-model assumptions instead of weakening behavior assertions |
| PT-08 | low | Validation provenance and discrepancy reporting | implemented | governance | this plan's Phase 7 and all CPython `Lib/test` references above | `313-testing.md`, `313-plan.md`, compatibility check-in data | `313-testing.md` records untranslated, RPython, translated, CFFI-smoke and extra-test commands, counts, fixes, environment gaps, and deferred runtime/platform follow-up |

## Complexity triage

Complexity is implementation/validation risk, independent of status.

- **low:** localized, directly differential work with few dependencies.
- **medium:** bounded work spanning several files or generated output.
- **high:** cross-layer, ABI/layout, translation/runtime, native dependency, or
  unresolved architectural work requiring a separate branch.

Low items do not require a scope review before implementation. Medium and high
items do. Medium work stays on `py3.13` only when independently reviewable and
translation-risk bounded; high work uses a separate topic branch.

Counts: **10 low**, **19 medium**, and **19 high**.

## Exit gate review

Phase 1 is complete when every planned CPython 3.13 workstream has a row in this
document with:

1. a 3.13 CPython reference and pinned source area;
2. an owner role;
3. a concrete permanent-test plan;
4. an expected PyPy source or integration location; and
5. an initial compatibility status with a rule for changing it.

The matrix explicitly includes PEP 667, compiler/AST and bytecode changes, 3.13 runtime behavior, all improved and removed standard-library families, C API additions and removals, platform dependencies, and CPython-only implementation details that PyPy must not copy.  This is the 3.13 handoff inventory for Phases 2 through 6;
execution evidence and compatibility counts remain the later phase exit
criteria.

## Optional future optimization work

This section is deliberately outside the 3.13 compatibility exit gates. The
items here must remain behaviorally neutral and need evidence of a measurable
memory or performance benefit before implementation.

| ID | Dependency | Optional work | Evidence required |
| --- | --- | --- | --- |
| OPT-01 | PC-08 | Evaluate `__static_attributes__` as a hint for PyPy map-dict or instance-storage preallocation, analogous to CPython's shared-key prepopulation. Do not use it to restrict attributes or replace `__slots__` semantics. | Representative allocation/memory benchmarks show a stable benefit across small and large classes, with no behavior change when metaclasses or user code alter the tuple. |
