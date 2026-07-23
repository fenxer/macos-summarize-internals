import lldb

target = lldb.debugger.GetSelectedTarget()
funcs = [
    "VectorScorer::VectorScorer(IAQuery*, VectorAccessor*, unsigned int)",
    "IABooleanQueryTermNode::SetUpQuery(InvertedAccessor*, Similarity*, Progress*)",
    "HighLevelQuery::SetUpQuery(Similarity*, Progress*)",
    "InVecAccessor::RankedSearch(OpaqueIATextStreamRef*, RankedQueryDoc*, unsigned int, RankedHit**, unsigned int, unsigned int, bool (*)(RankedProgress const*, void*), unsigned long, void*)",
    "VectorScorer::TopTerms(TFVector*, unsigned int*, Similarity*)",
    "InvertedTopTerms(FreqPSHead*, unsigned int, unsigned int*, Similarity*)",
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
