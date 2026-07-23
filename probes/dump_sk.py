import lldb, os

dbg = lldb.debugger
target = dbg.GetSelectedTarget()
mod = None
for m in target.module_iter():
    if m.GetFileSpec().GetFilename() == "SearchKit":
        mod = m
        break
out = "/Users/fenx/Desktop/sum-anti/dumps/"
os.makedirs(out, exist_ok=True)

def dump(s):
    name = s.GetName()
    addr = s.GetLoadAddress(target)
    size = s.GetByteSize()
    if addr == 0 or size == 0 or size > 16*1024*1024:
        return
    # 只转储叶子节（无子节）
    if s.GetNumSubSections() > 0:
        return
    err = lldb.SBError()
    try:
        data = target.GetProcess().ReadMemory(addr, size, err)
    except Exception as e:
        print("EXC", name, addr, size, e)
        return
    if err.Success() and data:
        fn = out + "SearchKit." + name + ".bin"
        with open(fn, "wb") as f:
            f.write(data)
        print("dumped %s %d bytes" % (fn, size))
    else:
        print("FAILED", name, err)

def walk(s):
    if s.GetNumSubSections() > 0:
        for sub in s:
            walk(sub)
    else:
        dump(s)

for sec in mod.sections:
    walk(sec)
print("DONE")
