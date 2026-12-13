r"""Read GPU-Z sensors via its shared memory (GPUZShMem) and log samples (JAY-9, 10 Dec 2026, owner card 140ed32e).
    D:\studio_media\envs\comfy\python.exe -I gpuz_read.py <seconds> <out.jsonl>
GPU-Z only exposes the card selected in its window; the ASUS card is chosen by the caller.
Layout (GPU-Z SDK, #pragma pack 1): uint32 version, int32 busy, uint32 lastUpdate,
  128 x {wchar key[256]; wchar value[256]}, 128 x {wchar name[256]; wchar unit[8]; uint32 digits; double value}.
"""
import ctypes, ctypes.wintypes as wt, json, sys, time

class Rec(ctypes.Structure):
    _pack_ = 1
    _fields_ = [('key', ctypes.c_wchar * 256), ('value', ctypes.c_wchar * 256)]
class Sen(ctypes.Structure):
    _pack_ = 1
    _fields_ = [('name', ctypes.c_wchar * 256), ('unit', ctypes.c_wchar * 8), ('digits', ctypes.c_uint32), ('value', ctypes.c_double)]
class ShMem(ctypes.Structure):
    _pack_ = 1
    _fields_ = [('version', ctypes.c_uint32), ('busy', ctypes.c_int32), ('lastUpdate', ctypes.c_uint32),
                ('data', Rec * 128), ('sensors', Sen * 128)]

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenFileMappingW.restype = wt.HANDLE
k32.OpenFileMappingW.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
FILE_MAP_READ = 4

def open_map(wait_s):
    t0 = time.time()
    while time.time() - t0 < wait_s:
        for name in ('GPUZShMem', 'Global\\GPUZShMem'):
            h = k32.OpenFileMappingW(FILE_MAP_READ, False, name)
            if h:
                p = k32.MapViewOfFile(h, FILE_MAP_READ, 0, 0, ctypes.sizeof(ShMem))
                if p:
                    return ShMem.from_address(p)
        time.sleep(2)
    sys.exit(f'no GPUZShMem after {wait_s}s (last error {ctypes.get_last_error()})')

def snap(m):
    for _ in range(50):
        if not m.busy:
            break
        time.sleep(0.01)
    data = {r.key: r.value for r in m.data if r.key}
    sens = {s.name + (f' [{s.unit}]' if s.unit else ''): round(s.value, 2) for s in m.sensors if s.name}
    return data, sens

if __name__ == '__main__':
    secs, out = float(sys.argv[1]), sys.argv[2]
    m = open_map(600)
    with open(out, 'a', encoding='utf-8') as f:
        data, sens = snap(m)
        f.write(json.dumps({'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'kind': 'info', 'data': data}, ensure_ascii=False) + '\n')
        t0 = time.time()
        while time.time() - t0 < secs:
            _, sens = snap(m)
            f.write(json.dumps({'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'kind': 'sensors', 's': sens}, ensure_ascii=False) + '\n')
            f.flush()
            time.sleep(2)
    print('done', out)
