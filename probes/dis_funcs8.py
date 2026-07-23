import lldb

target = lldb.debugger.GetSelectedTarget()
funcs = [
    "TIAAccessor::Query(OpaqueIATextStreamRef*, unsigned int, unsigned int, void*, unsigned char (*)(void*, OpaqueIAIndexRef*, OpaqueIADocKeyRef*), unsigned char (*)(void*, OpaqueIAIndexRef*, long))",
]
interp = lldb.debugger.GetCommandInterpreter()
result = lldb.SBCommandReturnObject()
for fn in funcs:
    interp.HandleCommand('disassemble -n "%s"' % fn, result)
    out = result.GetOutput()
    safe = fn.split("(")[0].replace(":", "_")
    with open("/tmp/skdis_%s.txt" % safe, "w") as f:
        f.write(out)
    print("WROTE", fn, len(out.splitlines()), "lines")
