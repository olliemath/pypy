import io


def _branching_function(value):
    if value:
        return 1
    return 2


def test_instruction_313_shape():
    import dis

    instructions = list(dis.get_instructions(_branching_function))
    first = instructions[0]
    assert dis.Instruction._fields == (
        'opname', 'opcode', 'arg', 'argval', 'argrepr', 'offset',
        'start_offset', 'starts_line', 'line_number', 'label',
        'positions', 'cache_info',
    )
    assert first.oparg == first.arg
    assert first.baseopcode == first.opcode
    assert first.baseopname == first.opname
    assert first.start_offset <= first.offset
    assert isinstance(first.starts_line, bool)
    assert first.line_number is None or isinstance(first.line_number, int)
    assert first.cache_offset == first.offset + 2
    assert first.end_offset >= first.cache_offset
    assert first.cache_info is None
    assert str(first)

def test_logical_jump_labels():
    import dis

    instructions = list(dis.get_instructions(_branching_function))
    jumps = [instruction for instruction in instructions
             if instruction.jump_target is not None]
    assert jumps
    for jump in jumps:
        assert jump.label is None
        assert jump.argval == jump.jump_target
        assert "to L" in jump.argrepr
        targets = [instruction for instruction in instructions
                   if instruction.offset == jump.jump_target]
        assert len(targets) == 1
        assert targets[0].label is not None
        assert targets[0].is_jump_target

def test_disassembly_offsets_are_opt_in():
    import dis

    default = dis.Bytecode(_branching_function).dis()
    with_offsets = dis.Bytecode(
        _branching_function, show_offsets=True).dis()
    default_first = next(line for line in default.splitlines()
                         if 'LOAD_FAST' in line)
    offset_first = next(line for line in with_offsets.splitlines()
                        if 'LOAD_FAST' in line)
    assert 'to L' in default
    assert offset_first != default_first
    assert '0' in offset_first

    output = io.StringIO()
    dis.dis(_branching_function, file=output, show_offsets=True)
    assert output.getvalue() == with_offsets

def test_show_caches_does_not_add_instructions():
    import dis

    normal = list(dis.get_instructions(_branching_function))
    with_caches = list(dis.get_instructions(
        _branching_function, show_caches=True))
    assert [instruction.opname for instruction in with_caches] == [
        instruction.opname for instruction in normal]
    assert all(instruction.cache_info is None for instruction in normal)

def test_exception_table_uses_labels():
    import dis

    def function():
        try:
            return 1 / 0
        except ZeroDivisionError:
            return 1

    bytecode = dis.Bytecode(function)
    output = bytecode.dis()
    assert "ExceptionTable:" in output
    assert "-> L" in output
    assert bytecode.exception_entries
    for entry in bytecode.exception_entries:
        assert entry.start_label
        assert entry.end_label
        assert entry.target_label

def test_opcode_private_specialization_exports():
    import _opcode
    import opcode

    assert _opcode.ENABLE_SPECIALIZATION
    assert not hasattr(opcode, "ENABLE_SPECIALIZATION")
    assert not hasattr(opcode, "is_pseudo")
    assert not hasattr(opcode, "MIN_PSEUDO_OPCODE")
    assert not hasattr(opcode, "MAX_PSEUDO_OPCODE")
