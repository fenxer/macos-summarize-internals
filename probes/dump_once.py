import lldb, struct

dbg = lldb.debugger
target = dbg.GetSelectedTarget()
process = target.GetProcess()
frame = process.GetSelectedThread().GetSelectedFrame()

def rd(addr, size):
    err = lldb.SBError()
    data = process.ReadMemory(addr, size, err)
    return data if err.Success() else None

def f32(addr):
    d = rd(addr, 4)
    return struct.unpack("<f", d)[0] if d else None

def u64(addr):
    d = rd(addr, 8)
    return struct.unpack("<Q", d)[0] if d else None

def u32(addr):
    d = rd(addr, 4)
    return struct.unpack("<I", d)[0] if d else None

x0 = frame.FindRegister("x0").GetValueAsUnsigned()
x1 = frame.FindRegister("x1").GetValueAsUnsigned()
x2 = frame.FindRegister("x2").GetValueAsUnsigned()
n = u32(x1 + 8)
terms = u64(x1 + 0x10)
N = f32(x2 + 0x14)
lut_idf = [round(f32(u64(x2 + 0x18) + 4 * i), 4) for i in range(10)]
lut_tf = [round(f32(u64(x2 + 0x20) + 4 * i), 4) for i in range(10)]
print("=== Score HIT: TFVector n=%s  Similarity N=%s ===" % (n, N))
print("LUT_idf:", lut_idf)
print("LUT_tf :", lut_tf)
p18 = u64(x0 + 0x18)
idx20 = u32(x0 + 0x20)
x10 = u64(p18 + 8)
x8 = u64(p18 + 0x10)
bytearr = u64(x10 + idx20 * 8) if x10 else 0
ft = [round(f32(x8 + 4 * i), 4) for i in range(4)] if x8 else None
print("floatTable(s10):", ft)
arr = u64(x0 + 8)
for i in range(n):
    termID = u32(terms + i * 8)
    cnt = u32(terms + i * 8 + 4)
    tobj = u64(arr + termID * 8) if arr else 0
    qw = f32(tobj + 0x1c) if tobj else None
    idf = f32(tobj + 0x18) if tobj else None
    b = rd(bytearr + termID, 1)[0] if bytearr else 0
    s10 = f32(x8 + b * 4) if x8 else None
    print("  termID=%-4d count=%-3d byte=%d s10=%s idf(+18)=%s qweight(+1c)=%s" % (termID, cnt, b, s10, idf, qw))
