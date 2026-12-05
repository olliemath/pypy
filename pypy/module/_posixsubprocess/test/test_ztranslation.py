from pypy.objspace.fake.checkmodule import checkmodule
from pypy.module._posixsubprocess import interp_subprocess
from pypy.interpreter.error import OperationError
import py, sys
import pytest

if sys.platform == 'win32':
    py.test.skip("not used on win32", allow_module_level=True)

def test_posixsubprocess_translates():
    # make sure the spaces don't mix
    interp_subprocess.preexec.space = None
    checkmodule('_posixsubprocess')


def test_preexec_during_finalization(space):
    w_preexec = space.appexec([], "(): return lambda: None")
    old_finalizing = space.sys.finalizing
    space.sys.finalizing = True
    try:
        with pytest.raises(OperationError) as exc:
            interp_subprocess.fork_exec(
                space,
                space.w_None, space.w_None, space.w_False, space.newtuple([]),
                space.w_None, space.w_None,
                0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                space.w_None, space.w_None, space.w_None, space.w_None,
                0, w_preexec, 0)
    finally:
        space.sys.finalizing = old_finalizing
    assert exc.value.match(space, space.w_PythonFinalizationError)
    assert "preexec_fn not supported at interpreter shutdown" in str(exc.value)
