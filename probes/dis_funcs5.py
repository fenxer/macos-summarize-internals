import lldb

target = lldb.debugger.GetSelectedTarget()
funcs = [
    "InVecAccessor::TrimQueryVector(TWVector*, unsigned char*)",
    "IAQuery::ComputeTermScaleFactors()",
    "InvertedAccessor::RankedSearchIndices(IAQuery*, Progress*, RankedHit**, unsigned int, unsigned int)",
    "VectorHitQueue::AddHit(VectorIndex*, IADoc*, TFVector*, float, VectorScorer*, unsigned int)",
    "IAQuery::ComputeDocTFMaps(RankedQueryDoc*, unsigned int, TFMap**)",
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
