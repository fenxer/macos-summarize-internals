import lldb, struct

dbg = lldb.debugger
target = dbg.GetSelectedTarget()
process = target.GetProcess()

# 找 VectorScorer::Score 符号并下断点
mod = None
for m in target.module_iter():
    if m.GetFileSpec().GetFilename() == "SearchKit":
        mod = m
        break
entry = None
for s in mod:
    if s.GetName() == "VectorScorer::Score(TFVector*, Similarity*)":
        entry = s.GetStartAddress().GetLoadAddress(target)
        break
print("Score entry: 0x%x" % entry)
bp = target.BreakpointCreateByAddress(entry)

def rd(addr, size):
    err = lldb.SBError()
    data = process.ReadMemory(addr, size, err)
    if not err.Success():
        return None
    return data

def f32(addr):
    d = rd(addr, 4)
    return struct.unpack("<f", d)[0] if d else None

def u64(addr):
    d = rd(addr, 8)
    return struct.unpack("<Q", d)[0] if d else None

def u32(addr):
    d = rd(addr, 4)
    return struct.unpack("<I", d)[0] if d else None

hits = [0]
def on_hit(frame, bp_loc, dict):
    hits[0] += 1
    x0 = frame.FindRegister("x0").GetValueAsUnsigned()
    x1 = frame.FindRegister("x1").GetValueAsUnsigned()
    x2 = frame.FindRegister("x2").GetValueAsUnsigned()
    n = u32(x1 + 8)
    terms = u64(x1 + 0x10)
    N = f32(x2 + 0x14)
    lut_idf = [f32(u64(x2 + 0x18) + 4 * i) for i in range(10)]
    lut_tf = [f32(u64(x2 + 0x20) + 4 * i) for i in range(10)]
    print("=== HIT %d ===" % hits[0])
    print("TFVector n=%s  Similarity N=%s" % (n, N))
    print("LUT_idf:", ["%.4f" % v for v in lut_idf])
    print("LUT_tf :", ["%.4f" % v for v in lut_tf])
    # 反推字段权重表 s10
    p18 = u64(x0 + 0x18)
    idx20 = u32(x0 + 0x20)
    x10 = u64(p18 + 8)
    x8 = u64(p18 + 0x10)
    bytearr = u64(x10 + idx20 * 8)
    # 打印 bytearr 前若干字节与 float 表前 8 项
    ba = rd(bytearr, 32)
    ft = [f32(x8 + 4 * i) for i in range(8)]
    print("byteArr[0:32]:", ba.hex() if ba else None)
    print("floatTable:", ft)
    # 每个 term: {termID(4), count(4)}; qweight 对象 this+8 数组按 termID 索引, +0x1c 为 float
    arr = u64(x0 + 8)
    s8 = 0.0
    s9 = 0.0
    for i in range(n):
        termID = u32(terms + i * 8)
        cnt = u32(terms + i * 8 + 4)
        tobj = u64(arr + termID * 8) if arr else 0
        qw = f32(tobj + 0x1c) if tobj else None
        b = rd(bytearr + termID, 1)[0] if bytearr else 0
        s10 = f32(x8 + b * 4) if x8 else None
        tfw = lut_tf[cnt] if cnt <= 9 else None
        print("  termID=%-4d count=%-3d byte=%d s10=%s tfw=%s qweight=%s" % (
            termID, cnt, b, s10, tfw, qw))
    return False

# 用 Python 回调
bp.SetScriptCallbackFunction("sk_spy.on_hit")
import __main__
__main__.on_hit = on_hit
print("breakpoint set, hits so far:", hits[0])
