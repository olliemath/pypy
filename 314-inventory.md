# PyPy 3.14 compatibility inventory

This is the Phase 1 work queue for the cumulative CPython 3.12 to 3.14
port.  The pinned target is CPython `v3.14.10`
(`b703b2c5e704341d61e367b9b940b77ed11dded0`).  The inherited implementation
is CPython 3.12.15-compatible code at tag `v3.12.15`
(`f9e83c56c657be0a74ede2b5c523de4f9191d117`).

The source of truth for a row is the named CPython "What's New" section and
the CPython files at the pinned tag.  References should not be silently
advanced to a later CPython release.

## Scope and audit method

The complete source delta was obtained with:

```console
git diff v3.12.15 v3.14.10 -- \
    Grammar Parser Python.asdl Python Objects Include Modules Lib Tools Misc
```

The audit contains 2 changed Grammar files, 27 Parser files, 125 Python files,
129 Objects files, 255 Include files, 531 Modules files, 1,595 Lib files,
210 Tools files, and 134 Misc files.  The large Lib and test count does not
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

| ID | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- |
| PC-01 | 3.13 `locals()` snapshots and implicit `exec`/`eval` namespaces (PEP 667) | implemented | parser/compiler + runtime | 3.13 `whatsnew313-locals-semantics`; `Python/bltinmodule.c`, `Python/frame.c` | `pypy/interpreter/pyframe.py`, `pypy/interpreter/pyopcode.py`, builtin and interpreter tests | Focused tests pass for optimized-scope snapshot identity/content, mutations, comprehensions, module/class mappings and implicit namespace isolation; live `f_locals` proxy work belongs to RT-01 |
| PC-02 | 3.13 docstring whitespace normalization | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/compile.c`, `Python/codegen.c` | `pypy/interpreter/astcompiler/codegen.py`, `astcompiler/test/` | CPython 3.14 edge cases pass for module, class, sync/async function `__doc__`, function constants, optimize=2 removal and non-docstring literals |
| PC-03 | 3.13 annotation-scope lambdas and comprehensions | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/symtable.c`, `Python/codegen.c` | `pypy/interpreter/astcompiler/symtable.py`, codegen, tests | CPython 3.14 cases pass for nested lambdas and all comprehension forms in class aliases, generic bases and bounds, while class/global and type-parameter closure resolution remain distinct |
| PC-04 | 3.13 relative `__future__` imports no longer activate futures | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/compile.c`, `Parser/` | `pypy/interpreter/pyparser/future.py`, parser/astcompiler tests | Existing `level == 0` behavior is pinned for one/multi-dot imports, annotations, unknown features, runtime imports and misplaced later absolute future statements |
| PC-05 | 3.13 `global` declaration in `except` with use in `else` | implemented | parser/compiler | 3.13 "Other Language Changes"; `Python/symtable.c` | `pypy/interpreter/astcompiler/symtable.py`, `test_symtable.py` | Existing symbol analysis is pinned for `except` and `except*`, including global reads in `else` and rejection when the global name is the handler target |
| PC-06 | 3.13 strict `ast.AST` construction and `_field_types` opt-in | test-only | runtime | 3.13 `ast`; `Parser/Python.asdl`, `Python/Python-ast.c`, `Lib/ast.py` | `pypy/interpreter/astcompiler/tools/Python.asdl`, `pypy/module/_ast/`, `lib-python/3/ast.py` | Port `test_ast` constructor defaults, warnings, subclasses and unknown keywords |
| PC-07 | 3.13 `ast.parse` / `compile` optimized-AST support | test-only | parser/compiler | 3.13 `ast`, `compile`; `Python/compile.c`, `Parser/asdl_c.py` | astcompiler and `pypy/module/__builtin__/test/apptest_compile.py` | Compare `PyCF_OPTIMIZED_AST` results for folds and explicitly requested optimization levels |
| PC-08 | 3.13 class metadata `__static_attributes__` / `__firstlineno__` | test-only | parser/compiler + runtime | 3.13 "Other Language Changes"; `Python/compile.c`, `Objects/typeobject.c` | astcompiler/codegen and type creation paths in `pypy/interpreter/typedef.py` | Port simple inheritance, slots, empty class and `self.x` access cases |
| PC-09 | 3.13 public opcode / disassembly contract | test-only | parser/compiler + stdlib | 3.13 `dis`, "CPython Bytecode Changes"; `Lib/opcode.py`, `Lib/dis.py` | `pypy/interpreter/pyopcode.py`, `lib-python/3/opcode.py`, `lib-python/3/dis.py` | Match observable logical labels, cache metadata and jump behavior; retain PyPy specialization differences |
| PC-10 | 3.13 executable code support in `marshal(..., allow_code=False)` | test-only | parser/compiler | 3.13 `marshal`; `Python/marshal.c`, `Lib/test/test_marshal.py` | `pypy/interpreter/pycode.py`, marshal module/tests and import consumers | Verify both dump and load reject code while retaining ordinary object support |
| PC-11 | 3.14 deferred annotations, PEP 649/749 and `annotationlib` boundary | test-only | parser/compiler + runtime | 3.14 `whatsnew314-deferred-annotations`; `Python/compile.c`, `Python/funcobject.c`, `Lib/annotationlib.py` | astcompiler, function/type/module initialization, `lib-python/3/annotationlib.py` | Port CPython's `test_annotationlib`, function/class/module formats, forward references, caching and future-annotations cases |
| PC-12 | 3.14 template-string grammar, AST, compiler and PEP 750 objects | test-only | parser/compiler + runtime | 3.14 `whatsnew314-template-string-literals`; `Grammar/python.gram`, `Python-ast.c`, `codegen.c` | pyparser grammar/generated artifacts, `Python.asdl`, astcompiler, `lib-python/3/string/templatelib` | Port `test_tstring` syntax, nesting, conversion, format spec, evaluation order and `Template`/`Interpolation` protocols |
| PC-13 | 3.14 bracketless multi-exception syntax, PEP 758 | test-only | parser/compiler | 3.14 `whatsnew314-bracketless-except`; `Grammar/python.gram`, parser tests | pyparser grammar/generator plus parser and astbuilder tests | Port valid `except A, B`, `except* A, B`, `as` rejection and precedence cases |
| PC-14 | 3.14 `finally` control-flow SyntaxWarning, PEP 765 | test-only | parser/compiler | 3.14 `whatsnew314-finally-syntaxwarning`; `Python/codegen.c` | astcompiler codegen/validation and warning plumbing | Compare warning text/category for `return`, `break`, `continue`, nested finally and warning filters |
| PC-15 | 3.14 syntax errors independent of optimization | test-only | parser/compiler | 3.14 "Other language changes"; `Python/compile.c`, `Python/ast_opt.c` | pyparser, astcompiler validation/optimization tests | Run invalid `__debug__`, `await`, and async-comprehension cases with `-O`, normal compile and `optimize=` |
| PC-16 | 3.14 3.13-to-3.14 bytecode, stack effects and metadata | test-only | parser/compiler | 3.14 "CPython bytecode changes" and "Pseudo-instructions"; `Include/opcode.h`, `Python/instruction_sequence.c`, `Lib/opcode.py` | `pypy/interpreter/pyopcode.py`, `pypy/interpreter/pycode.py`, codegen, dis/opcode stdlib | Add semantic compiler/disassembly cases; do not require numeric identity for PyPy-only opcodes |
| PC-17 | 3.14 code-position, line table and monitoring inputs | test-only | parser/compiler + runtime | 3.14 `symtable`, `sys.monitoring`, bytecode sections; `Python/codegen.c`, `Python/instrumentation.c` | astcompiler assemble/codegen, `pycode.py`, `pyframe.py`, monitoring paths | Differentially validate `co_positions`, trace/monitor events and branch positions |
| PC-18 | 3.14 import magic and marshal/code compatibility | test-only | parser/compiler + stdlib | 3.14 `Include/internal/pycore_magic_number.h`, `Python/marshal.c`, `Lib/importlib/_bootstrap_external.py` | `pypy/module/sys/version.py`, `lib-python/3/importlib/`, marshal and `.pyc` tests | Build 3.14-tagged bytecode, verify rejection/acceptance of old/new magic, and round-trip code/marshal |
| PC-19 | 3.14 command `-c` auto-dedent | test-only | parser/compiler + tooling | 3.14 "Command line and environment"; `Python/pythonrun.c`, `Modules/main.c` | `pypy/goal/targetpypystandalone.py`, parser entry points, command tests | Compare indented `-c` and stdin/script behavior, including tabs and malformed indentation |

## Interpreter runtime, object space and builtins

| ID | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- |
| RT-01 | 3.13 live `frame.f_locals` proxy and synchronization semantics (PEP 667) | test-only | runtime | 3.13 `whatsnew313-locals-semantics`; `Objects/frameobject.c`, `Python/ceval.c` | `pypy/interpreter/pyframe.py`, execution context, frame/type tests | Differential matrix of proxy mapping protocol, writes, deletes, closures, tracing and suspended frames; snapshot semantics are covered by PC-01 |
| RT-02 | 3.13 finalization exception and affected thread/fork/subprocess calls | test-only | runtime + stdlib | 3.13 `PythonFinalizationError`; `Python/errors.c`, `Modules/_threadmodule.c` | exception definitions, `_thread`, `posix`, subprocess app tests | Exercise finalization callbacks and verify exception class and message/type behavior |
| RT-03 | 3.13 `exec` and `eval` keyword globals/locals | test-only | runtime | 3.13 "Other Language Changes"; `Python/bltinmodule.c` | `pypy/module/__builtin__/`, app-level builtin tests | Port positional/keyword/duplicate argument cases for both builtins |
| RT-04 | 3.13 `property.__name__` and class metadata runtime access | test-only | runtime | 3.13 "Other Language Changes"; `Objects/descrobject.c` | descriptor code and `pypy/objspace/descroperation.py` tests | Verify construction, class access, subclassing, assignment and introspection |
| RT-05 | 3.13 frame clearing, chained classmethod removal and descriptor behavior | test-only | runtime | 3.13 removals; `Objects/frameobject.c`, `Objects/funcobject.c` | `pypy/interpreter/pyframe.py`, classmethod/descriptor implementation | Compare suspended/executing `frame.clear()` and chained classmethod/property failures |
| RT-06 | 3.13 I/O finalizer unraisable errors and file-descriptor bool warnings | test-only | runtime | 3.13 `io` and "Other Language Changes"; `_io`, `Modules/posixmodule.c` | `_io`, posix/fd validation and unraisablehook paths | Port failure injection for `close()`, warning category and representative fd-taking APIs |
| RT-07 | 3.13 `_thread` main-interpreter introspection contract | test-only | runtime + stdlib | 3.13 porting notes; `Modules/_threadmodule.c`, `Lib/threading.py` | thread module and `lib-python/3/threading.py` | Confirm `_is_main_interpreter` and threading initialization on the main and worker threads |
| RT-08 | 3.14 mixed real/complex arithmetic and C99 mixed-mode rules | test-only | runtime | 3.14 "Other language changes"; `Objects/complexobject.c`, float operations | numeric object-space operations and tests | Differential edge-case corpus for NaN, signed zero, infinity and precision |
| RT-09 | 3.14 pure-C slot wrapping change for type subclasses | test-only | runtime + C-API | 3.14 "Other language changes"; `Objects/typeobject.c` | `pypy/interpreter/typedef.py`, `pypy/module/cpyext/typeobject.py` | Validate inherited slots, explicit override and CPython extension subclass cases |
| RT-10 | 3.14 bytes/bytearray `fromhex` bytes-like input | test-only | object-space | 3.14 "Built-ins"; `Objects/bytesobject.c`, `bytearrayobject.c` | bytes/bytearray object and std tests | Test bytes, bytearray, memoryview and invalid ASCII/format inputs |
| RT-11 | 3.14 `float.from_number` / `complex.from_number` | test-only | object-space | 3.14 "Built-ins"; `Objects/floatobject.c`, `complexobject.c` | float/complex implementation and tests | Port real/custom numeric, complex rejection, overflow and NaN cases |
| RT-12 | 3.14 grouped fractional format specifiers | test-only | object-space | 3.14 "Built-ins"; `Objects/floatobject.c`, formatting code | float/string formatting implementation and tests | Compare `format` and f-string `_` / `,`, fill, width and precision combinations |
| RT-13 | 3.14 `int` conversion no longer calls `__trunc__` | test-only | object-space | 3.14 "Built-ins"; `Objects/longobject.c` | integer conversion paths and builtin/object tests | Test `__trunc__` only, `__int__`, `__index__`, precedence and deprecation history |
| RT-14 | 3.14 `map(strict=...)` | test-only | runtime | 3.14 "Built-ins"; `Python/bltinmodule.c` | builtin `map` app/interpreter implementation and tests | Port exhaustion ordering, exact exception, empty iterables and late exhaustion |
| RT-15 | 3.14 generic `memoryview` | test-only | object-space | 3.14 "Built-ins"; `Objects/memoryobject.c` | memoryview type, typing generic alias support | Validate subscription, `__class_getitem__`, typing and non-storage effects |
| RT-16 | 3.14 truth-testing `NotImplemented` now errors | test-only | object-space | 3.14 "Built-ins"; `Objects/object.c` | object-space truth and singleton test | Compare direct, `if`, `bool`, and operator dispatch behavior |
| RT-17 | 3.14 ternary `pow` reverse dispatch | test-only | object-space | 3.14 "Built-ins"; `Objects/longobject.c`, abstract operations | numeric slot dispatch and numeric model tests | Port `__pow__`/`__rpow__` return, ordering and modular exponentiation cases |
| RT-18 | 3.14 copyable/pickleable `super` | test-only | runtime | 3.14 "Built-ins"; `Objects/typeobject.c`, `Lib/copy.py`, `pickle.py` | super implementation and std tests | Port bound/unbound construction, copy, deepcopy and pickle round trips |
| RT-19 | 3.14 context-aware warnings and thread context inheritance | test-only | runtime + stdlib | 3.14 free-threaded improvements, `Lib/warnings.py`, contextvars/thread paths | warnings, contextvars, `_thread`, threading | On GIL-enabled PyPy verify default false, explicit opt-in semantics and warning filter isolation |
| RT-20 | 3.14 `sys.remote_exec` / external debugger interface | test-only | runtime | 3.14 PEP 768; `Python/remote_debugging.c`, `Modules/sysmodule.c` | platform-specific sys module and process signaling paths | Decide supported platforms and port safe-injection rejection/permission tests |
| RT-21 | 3.14 Python-level monitoring branch events and `sys.monitoring` additions | test-only | runtime | 3.14 `sys.monitoring`; `Python/instrumentation.c`, `Lib/test/test_monitoring.py` | `pypy/interpreter/pyframe.py`, pycode and sys monitoring module | Differential event order, registration, callbacks, disable/branch behavior |
| RT-22 | CPython free-threaded, tail-call and JIT execution engines | CPython-specific/not applicable | runtime | 3.13 PEP 703/744; 3.14 tail-call interpreter/free-threaded changes | no direct source port; expose only compatible observable APIs where retained above | Record as an implementation-specific divergence; do not copy CPython VM internals into PyPy |
| RT-23 | CPython incremental GC change reverted in 3.14.5 | intentional divergence | runtime | 3.14 "Garbage collection"; 3.14.10 uses the 3.13 generational model | PyPy's existing collector; only Python-visible `gc` behavior is in scope | Run `gc` regression corpus against 3.14.10; document intentionally different collector internals |
| RT-24 | 3.13/3.14 interactive shell, color, history and syntax highlighting | test-only | runtime + tooling | 3.13 better interactive interpreter; 3.14 default interactive shell; `Lib/_pyrepl/`, `Lib/_colorize.py` | `lib_pypy/pyrepl/`, interpreter startup, traceback and terminal output | Compare multiline history, `help`/quit commands, paste mode, color controls and 3.14 highlighting on a terminal fixture |

## Standard library, removals and test integration

Phase 4 will import an exact CPython `Lib/` vendor line and restore PyPy
adaptations.  The rows here prevent that vendor operation from substituting
for behavior review.

| ID | Origin / module family | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- |
| SL-01 | 3.13 new `dbm.sqlite3`, default dbm backend and clear methods | test-only | stdlib | 3.13 `dbm`; `Lib/dbm/` | `lib-python/3/dbm/`, sqlite optional dependency tests | Port CPython dbm suite with backend selection, transactions, clear and unavailable-sqlite cases |
| SL-02 | 3.13 new APIs in `argparse`, `base64`, `copy`, `glob`, `ipaddress`, `math`, `statistics` | test-only | stdlib | 3.13 improved modules; corresponding `Lib/*.py` | corresponding `lib-python/3` files and tests | Port each named new API and direct edge-case tests; include `copy.replace` object protocols |
| SL-03 | 3.13 `array('w')`, `MutableSequence` behavior and `re` naming | test-only | stdlib + runtime | 3.13 `array`, `re`; `Modules/arraymodule.c`, `Lib/re/` | array module, stdlib `re`, `test_array` / `test_re` | Port type-code, clear/registration and `PatternError` compatibility tests |
| SL-04 | 3.13 asyncio queue shutdown, server close, TaskGroup cancellation and task-factory behavior | test-only | stdlib | 3.13 `asyncio`; `Lib/asyncio/`, `Lib/test/test_asyncio/` | `lib-python/3/asyncio/` and matching tests | Port the 3.13 regression groups, with race-focused tests and platform-aware skips |
| SL-05 | 3.13 email safety, enum public `EnumDict`, fractions formatting | test-only | stdlib | 3.13 module sections; `Lib/email`, `enum.py`, `fractions.py` | matching stdlib modules/tests | Run focused CPython suites for generated-header validation, strict addresses and Enum/Fraction protocols |
| SL-06 | 3.13 importlib resource directory access and deprecation contract | test-only | stdlib | 3.13 `importlib`; `Lib/importlib/resources/` | `lib-python/3/importlib/resources/`, tests | Port `Traversable`, positional path components, encoding/errors signatures and warnings |
| SL-07 | 3.13 `marshal`, `mimetypes`, `mmap`, `pathlib`, `queue`, `random`, `shutil` changes | test-only | stdlib + runtime | 3.13 improved modules; corresponding `Lib/` and `Modules/` files | stdlib files plus native mmap/path/process support | Run module suites with Windows/POSIX conditional tests for trackfd, symlinks and worker selection |
| SL-08 | 3.13 `os`, `os.path`, `subprocess`, timerfd and process CPU count | test-only | runtime + stdlib | 3.13 `os`, `os.path`, `concurrent.futures`, `multiprocessing`, `subprocess`; `Modules/posixmodule.c` | posix module, `lib-python/3/os.py`, process/thread pool modules | Port Linux timerfd/process_cpu_count tests and platform-specific Windows path/process cases |
| SL-09 | 3.13 `sqlite3`, `ssl`, compression/archive metadata and ZIP64 | test-only | stdlib + platform/tooling | 3.13 module sections; `Modules/_sqlite`, `_ssl`, `_zipimport`, `Lib/zipfile.py` | corresponding modules in `pypy/module/` and `lib-python/3` | Run archive/compression, verify-flags, ResourceWarning and ZIP64 focused tests with native dependencies |
| SL-10 | 3.13 `typing` PEP 696/702/705/742, import performance and typing removals | test-only | stdlib | 3.13 typing features/removals; `Lib/typing.py`, `Lib/warnings.py` | `lib-python/3/typing.py`, warnings and tests | Port ReadOnly/TypeIs/default type-parameter/deprecated-decorator and removed namespace cases |
| SL-11 | 3.13 PEP 594 and other stdlib removals | test-only | stdlib + governance | 3.13 "Removed Modules And APIs"; `Lib/`, `Modules/` | `lib-python/3`, `pypy/module/`, `lib_pypy/` | Inventory each removed module/API, record intentional PyPy retention or remove at import, and test `ModuleNotFoundError`/AttributeError |
| SL-12 | 3.13 build/import removals and dependency shifts | test-only | platform/tooling + stdlib | 3.13 "Build Changes" and removals; `configure`, `Modules/Setup`, `pybuilddir.txt` | PyPy translation config, CFFI modules and external dependency build scripts | Record which CPython-only dependency changes affect PyPy and smoke-test relevant optional modules |
| SL-13 | 3.14 `annotationlib` | test-only | stdlib + runtime | 3.14 PEP 649/749; `Lib/annotationlib.py`, `Lib/test/test_annotationlib.py` | `lib-python/3/annotationlib.py`, runtime annotation producers | Port VALUE/FORWARDREF/STRING formats, ForwardRef and `get_annotations` behavior |
| SL-14 | 3.14 `concurrent.interpreters` / interpreter pool executor | test-only | stdlib + runtime | 3.14 PEP 734; `Lib/concurrent/interpreters/`, `_interpreters`, `Lib/test/test_interpreters/` | interpreter isolation support, concurrent.futures and app-level fallback decision | Decide support versus accepted divergence before stdlib import; port discovery/introspection tests for any supported subset |
| SL-15 | 3.14 `string.templatelib` | test-only | stdlib + runtime | 3.14 PEP 750; `Lib/string/templatelib.py`, `Objects/templateobject.c`, `Lib/test/test_tstring.py` | `lib-python/3/string/templatelib.py`, template runtime objects | Port constructor, iteration, equality, repr, interpolation conversion/specification and pickling tests |
| SL-16 | 3.14 `compression` package and zstd | test-only | stdlib + platform/tooling | 3.14 PEP 784; `Lib/compression/`, `Modules/_zstd/`, archive modules | `lib-python/3/compression/`, new native module/binding and native zstd dependency | Port pure API and streaming tests; record zstd library/version requirement and unsupported-platform behavior |
| SL-17 | 3.14 `asyncio` API additions and process introspection CLI | test-only | stdlib + runtime | 3.14 `asyncio`; `Lib/asyncio/`, `Lib/test/test_asyncio/` | asyncio, remote execution/task introspection support | Port ordinary Task/runner regressions separately from remote-inspection capability |
| SL-18 | 3.14 new/improved `argparse`, `calendar`, `concurrent.futures`, `configparser` and `contextvars` | test-only | stdlib | 3.14 improved module sections and matching `Lib/` tests | corresponding `lib-python/3` modules | Port each documented parameter/API and warning/compatibility case |
| SL-19 | 3.14 `ctypes`, `curses`, `datetime`, `decimal`, `difflib`, `errno` and `faulthandler` | test-only | stdlib + runtime | 3.14 module sections; matching `Lib/`, `Modules/` tests | native and app-level modules under `pypy/module/` and `lib-python/3` | Run module suites, especially Windows/POSIX branches, then isolate unavailable libc/platform cases |
| SL-20 | 3.14 `fnmatch`, `fractions`, `functools`, `getopt`, `getpass`, `graphlib`, `heapq`, `hmac` and `http` | test-only | stdlib | 3.14 improved modules and corresponding `Lib/` changes | corresponding `lib-python/3` modules/tests | Port documented signatures, new types and behavior changes rather than copying only examples |
| SL-21 | 3.14 `imaplib`, `inspect`, `json`, `linecache`, `logging.handlers`, `math`, `mimetypes`, `multiprocessing` | test-only | stdlib + runtime | 3.14 improved modules; `Lib/` and process/float native tests | corresponding stdlib and object-space integration | Run each CPython test module and focus on signatures, context managers, CLI and rounding |
| SL-22 | 3.14 `operator`, `os.path`, `pathlib`, `pickle`, `platform`, `pydoc`, `socket`, `struct` | test-only | stdlib + runtime | 3.14 improved modules; `Lib/` plus `Modules/_operator`, socket/struct | native modules and `lib-python/3` | Port protocol dispatch, path flavor, pickle compatibility and socket/struct layout tests |
| SL-23 | 3.14 `symtable`, `sysconfig`, `tarfile`, `threading`, `tkinter`, `turtle`, `types`, `unicodedata`, `unittest` | test-only | stdlib + runtime | 3.14 improved modules and matching `Lib/test` suites | compiler symtable boundary plus matching stdlib modules | Run each suite; specifically cover class symbol methods, thread context, archive filters and type/Unicode tables |
| SL-24 | 3.14 `typing` and warning behavior | test-only | stdlib + runtime | 3.14 `typing`, concurrent warnings; `Lib/typing.py`, `warnings.py` | typing/warnings and annotation runtime | Port new typing forms, annotation formats, deprecations and concurrent warning contexts |
| SL-25 | 3.14 `urllib`, `uuid`, `webbrowser`, `zipfile`; removed APIs across stdlib | test-only | stdlib | 3.14 improved/removed/deprecated sections; `Lib/urllib`, `uuid.py`, `zipfile.py` | corresponding stdlib files and tests | Port renamed/new APIs plus every documented removal/deprecation with warning category and version |
| SL-26 | 3.14 performance-only changes | test-only | governance | 3.14 "Optimizations"; matching `Lib/` implementations | only where PyPy stdlib adaptation imports CPython changes | Do not treat benchmark parity as compatibility; retain behavior tests and optionally compare reproducible microbenchmarks |
| SL-27 | PyPy adaptation preservation during stdlib import | test-only | stdlib + governance | `lib-python/stdlib-upgrade.txt` and local history; CPython 3.14 `Lib/test` | `lib-python/3`, `lib_pypy/`, `lib-python/stdlib-version.txt` | Produce pre/post adaptation diff, resolve every lost hunk, and record test pass/fail/skip deltas by module |
| SL-28 | CPython regression test reconciliation | test-only | stdlib + governance | 3.13/3.14 `Lib/test`; 1,024 files changed or added in the pinned delta | `lib-python/3/test/`, local object/module/app tests | Categorize each failure as PyPy defect, CPython-only internals, platform, dependency, flaky, or accepted divergence |
| SL-29 | Remaining 3.13 module deltas: `compileall`, `configparser`, `ctypes`, `doctest`, `itertools`, `pdb`, `site`, `tempfile`, `time`, `tkinter`, `traceback`, `types`, `unicodedata`, `venv`, `warnings` and `zipimport` | test-only | stdlib | 3.13 improved modules; corresponding `Lib/` and native `Modules/` source/tests | matching `lib-python/3` and native modules | Port the documented worker selection, unnamed sections, alignment, color/skip reporting, strict batching, debugger, file/ZIP, locale, deprecation and error-reporting cases |

## C API, ABI and extension compatibility

| ID | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- |
| CA-01 | 3.13 `PyTime` public C API | test-only | C-API | 3.13 "New C API"; `Include/cpython/pytime.h` | `pypy/module/cpyext/include/pytime.h`, `src/pytime.c`, API exports/tests | Port `_testcapi` symbol, clock, range and rounding cases |
| CA-02 | 3.13 monitoring and `PyMutex` APIs | test-only | C-API + runtime | 3.13 PEP 669/PyMonitoring/PyMutex sections; `Include/monitoring.h`, `Include/cpython/pyhash.h` | cpyext API/header/export definitions and interpreter event hooks | Compile symbol probes, then verify event identity/order and lock blocking/error semantics |
| CA-03 | 3.13 strong-reference and optional-item/attribute APIs | test-only | C-API | 3.13 dict/mapping/object APIs; `Include/cpython/*.h` | cpyext collection/object/frame modules and tests | Exercise present/missing/error values, reference ownership, NULL and exception state |
| CA-04 | 3.13 constants, finalization, list, int, module, hash and audit APIs | test-only | C-API | 3.13 "New C API"; matching `Include/` and `Objects/` implementations | cpyext API implementations, headers and focused C tests | One compile-and-behavior extension test per symbol family, including reference ownership and overflow |
| CA-05 | 3.13 managed dict, ref tracer, thread-state and type-name APIs | test-only | C-API | 3.13 new C API; `Include/internal`, `Objects/typeobject.c` | cpyext type/frame/refcount/thread APIs | Validate traverse/clear callbacks, get/clear tracer behavior, NULL thread state and qualified names |
| CA-06 | 3.13 argument parsing, keyword constness, Unicode name formats and hash/error behavior | test-only | C-API | 3.13 "Changed C APIs"; `Python/getargs.c`, Unicode/object headers | cpyext getargs, string/object and type API | Port C/C++ compile checks and `%T/%N`, borrowed error, non-ASCII keyword cases |
| CA-07 | 3.13 removed/deprecated C APIs and limited API promotion | test-only | C-API + governance | 3.13 removed/deprecated/limited C API sections; `Misc/NEWS.d/3.13.0*` | public/private headers, exports and compatibility stubs | Classify retained compatibility shims versus removals; compile Limited API examples |
| CA-08 | 3.13 PEP 667 frame C APIs and locals reference semantics | test-only | C-API + runtime | 3.13 PEP 667 C porting notes; `Include/cpython/frameobject.h` | cpyext frameobject and `pypy/interpreter/pyframe.py` | Compare borrowed/strong refs, snapshot versus proxy and mutation/write-through behavior |
| CA-09 | 3.14 PEP 741 PyInitConfig and runtime config APIs | test-only | C-API | 3.14 `whatsnew314-capi-config`; `Include/cpython/initconfig.h`, `Python/initconfig.c` | cpyext embedding/configuration headers and standalone embedding tests | Compile APIs, check option lists/types/errors, `AddModule` lifetime and initialization exit codes |
| CA-10 | 3.14 version packing, bytes join, file, hash and import-attribute APIs | test-only | C-API | 3.14 "New features in the C API"; `Include/`, `Objects/`, `Python/import.c` | cpyext bytes/file/hash/import modules and tests | Test macros, errors, references, path-like input and missing module/attribute handling |
| CA-11 | 3.14 `PyIter_NextItem`, int sign/conversion and PEP 757 native int layout/writer | test-only | C-API + runtime | 3.14 new C API; `Include/longobject.h`, `Include/cpython/longintrepr.h` | cpyext long/iterator implementation, public/limited headers | Port overflow, signed/unsigned boundaries, iterator ambiguity and native-layout ownership |
| CA-12 | 3.14 monitoring branch-left/right and type freeze/token APIs | test-only | C-API + runtime | 3.14 monitoring/type C APIs; `Include/monitoring.h`, `Objects/typeobject.c` | cpyext instrumentation/type object and event mappings | Test branch event order, freeze immutability, token lookup for base/derived types and errors |
| CA-13 | 3.14 Unicode equality and `PyUnicodeWriter` | test-only | C-API | 3.14 Unicode C APIs; `Include/cpython/unicodeobject.h`, `Objects/unicodeobject.c` | cpyext Unicode API and C tests | Port writer failure/discard paths, all encodings/format/repr operations and equality edge cases |
| CA-14 | 3.14 argument/build formats, free-threaded observability and immortal helpers | test-only | C-API | 3.14 C API changes; `Python/getargs.c`, `modsupport.c`, `Include/object.h` | cpyext argument, module and refcount APIs | Decide documented behavior and accepted stubs for PyPy; test NULL/error/reference guarantees |
| CA-15 | 3.14 Limited API 3.14 opacity/removals | test-only | C-API | 3.14 "Limited C API changes"; `Include/object.h`, `Include/` ABI headers | limited headers, `exports.h`, `api.py` and limited extension tests | Build with 3.12/3.13/3.14 `Py_LIMITED_API`; detect direct macro/layout use and missing symbols |
| CA-16 | 3.14 removed and deprecated C APIs | test-only | C-API + governance | 3.14 removed/deprecated C API sections | public/private cpyext headers and API declarations | Build positive tests for replacements and negative/compatibility policy tests for each removal |
| CA-17 | Header ABI/version metadata | test-only | C-API | 3.13/3.14 `patchlevel.h`, `pyport.h`, ABI data and `build-details.json` | `pypy/module/cpyext/include/`, `pypy/module/sys/version.py`, package config | Compile version probes, inspect ABI suffixes and validate advertised 3.14.10 values |

## Command-line, platform, build and governance

| ID | Origin / workstream | Status | Owner | CPython reference | Expected PyPy locations | Test plan |
| --- | --- | --- | --- | --- | --- | --- |
| PT-01 | 3.13 environment/CLI additions: frozen modules, perf JIT, history, CPU count | test-only | platform/tooling | 3.13 "Other Language Changes"; `Modules/main.c`, Python configuration | entry point/configuration, `sys.flags`, environment handling | Differential option precedence, accepted values, help and observable flags; mark CPython perf implementation details |
| PT-02 | 3.14 `-X importtime=2`, context/warning options and `-J` removal | test-only | platform/tooling + runtime | 3.14 command line and free-threaded improvements; `Python/initconfig.c`, import code | command/configuration, import time and warning modules | Capture repeated/cached import output, option inheritance and changed reserved-option handling |
| PT-03 | 3.14 safe external debugger and `-X disable-remote-debug` configuration | test-only | platform/tooling + runtime | 3.14 PEP 768; `Modules/main.c`, `Python/remote_debugging.c` | target entry point and sys/platform implementation | Security-focused acceptance/rejection and opt-out tests on supported platforms |
| PT-04 | 3.14 `build-details.json`, PEP 739 | test-only | platform/tooling | 3.14 `whatsnew314-build_details`; `Tools/build/generate-build-details.py`, `Makefile.pre.in` | PyPy build/package machinery; release packaging remains out of scope | Generate and validate schema/path metadata for a translated smoke build without making packaging a completion gate |
| PT-05 | CPython 3.13/3.14 mobile/Emscripten platform tier changes | CPython-specific/not applicable | platform/tooling | 3.13 PEP 730/738; 3.14 PEP 776/build changes | no automatic platform promise; existing PyPy platform matrix | Record unsupported/maintainer-dependent platforms rather than adopting CPython platform tiers |
| PT-06 | CPython Autoconf/compiler/safety/build flags and release-signing changes | CPython-specific/not applicable | platform/tooling | 3.13/3.14 "Build Changes"; CPython `configure.ac`, release tooling | only dependencies that are shared by PyPy extensions/CFFI | Audit extension/native module requirements; do not copy CPython configure or release policy |
| PT-07 | CPython-specific `_testcapi` internals and layout assumptions | test-only | C-API | 3.13/3.14 `Modules/_testcapimodule.c`, `Lib/test/test_capi/` | `lib_pypy/_testcapi*`, `extra_tests/`, CPython suite import | Make it compile, then annotate CPython-object-model assumptions instead of weakening behavior assertions |
| PT-08 | Validation provenance and discrepancy reporting | test-only | governance | this plan's Phase 7 and all CPython `Lib/test` references above | `314-plan.md`, later compatibility report/check-in data | For each executed row record commit, command, host, counts, timeout/crash, skip category and owner |

## Exit gate review

Phase 1 is complete when every planned CPython workstream has a row in this
document with:

1. a 3.13 or 3.14 CPython reference and pinned source area;
2. an owner role;
3. a concrete permanent-test plan;
4. an expected PyPy source or integration location; and
5. an initial compatibility status with a rule for changing it.

The matrix explicitly includes PEP 667, deferred annotations, template
strings, bracketless `except`, monitoring, 3.13 C API additions, 3.14
configuration/Unicode/long C APIs, all improved and removed standard-library
families, platform dependencies, and the CPython-only implementation details
that PyPy must not copy.  This is the handoff inventory for Phases 2 through 6;
execution evidence and compatibility counts remain the later phase exit
criteria.
