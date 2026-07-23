import lldb

target = lldb.debugger.GetSelectedTarget()
funcs = [
    "SummaryCreate",
    "SummaryBuildSentenceInfo",
    "DoSummary",
    "SummarySortCompare(void const*, void const*)",
    "SummaryOrderedSentenceComparator",
    "IASummaryCreateWithQuery",
    "IASummaryGetNthRankedSentence",
    "VectorScorer::Score(TFVector*, Similarity*)",
    "StemEnglishWord",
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
