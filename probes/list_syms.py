import lldb

target = lldb.debugger.GetSelectedTarget()
names = []
for m in target.module_iter():
    if m.GetFileSpec().GetFilename() == "SearchKit":
        for s in m:
            n = s.GetName()
            if n:
                names.append(n)
with open("/tmp/sk_symbols.txt", "w") as f:
    f.write("\n".join(sorted(set(names))))
print("TOTAL", len(set(names)))
