import lldb

target = lldb.debugger.GetSelectedTarget()
funcs = [
    "Similarity::Similarity(TermIndex**, unsigned int)",
    "Similarity::TermScaleFactor(TermInfo**)",
    "Similarity::SlowLog(unsigned int)",
    "Similarity::SlowScale(unsigned int)",
    "Similarity::TotalDocCount(TermInfo**)",
    "IADefaultTextAnalysisCreate",
    "StemUnicode",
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
