from ctypes import WinDLL,byref,get_last_error,WinError
from ctypes import wintypes as w
import sys

win = WinDLL('kernel32',use_last_error=True)
win.GetNamedPipeServerProcessId.argtypes = (w.HANDLE, w.LPDWORD)
win.GetNamedPipeServerProcessId.restype = w.BOOL
known = {int(sys.argv[3])} if len(sys.argv) > 3 else {23824,28784}
endpoint = sys.argv[2] if len(sys.argv) > 2 else 'WinUAE_1'
with open('\\\\.\\pipe\\' + endpoint,'r+b',buffering=0) as pipe:
    import msvcrt
    pid=w.DWORD()
    if not win.GetNamedPipeServerProcessId(msvcrt.get_osfhandle(pipe.fileno()),byref(pid)):
        raise WinError(get_last_error())
    if pid.value not in known:
        raise RuntimeError(f'Other WinUAE instance owns the named pipe: {pid.value}')
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'DBG r'
    pipe.write(cmd.encode('ascii')+b'\0')
    print(f'PID {pid.value}: {pipe.read(12000).rstrip(bytes(1)).decode("ascii",errors="replace")}')



