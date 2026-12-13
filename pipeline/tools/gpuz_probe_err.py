import ctypes, ctypes.wintypes as wt
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenFileMappingW.restype = wt.HANDLE
k32.OpenFileMappingW.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
for n in ('GPUZShMem', 'Global\\GPUZShMem', 'Local\\GPUZShMem'):
    h = k32.OpenFileMappingW(4, False, n)
    print(n, bool(h), ctypes.get_last_error())
