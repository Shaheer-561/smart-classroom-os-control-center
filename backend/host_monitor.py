"""Read-only Windows host CPU and memory telemetry using built-in APIs."""
import ctypes
import os
import time
from ctypes import wintypes


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class HostMonitor:
    """Sample host activity; does not change OS settings or process priorities."""
    def __init__(self):
        self._previous_cpu = None
        self._previous_at = None

    @staticmethod
    def _filetime_value(ft):
        return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

    def sample(self):
        if os.name != "nt":
            return {"available": False, "reason": "Windows host counters are unavailable."}
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel),
                                       ctypes.byref(user)):
            return {"available": False, "reason": "Windows CPU counters could not be read."}
        totals = (self._filetime_value(idle), self._filetime_value(kernel),
                  self._filetime_value(user))
        cpu = None
        if self._previous_cpu is not None:
            delta_idle = totals[0] - self._previous_cpu[0]
            delta_total = ((totals[1] - self._previous_cpu[1]) +
                           (totals[2] - self._previous_cpu[2]))
            if delta_total > 0:
                cpu = max(0.0, min(100.0, 100.0 * (1 - delta_idle / delta_total)))
        self._previous_cpu = totals

        memory = MEMORYSTATUSEX()
        memory.dwLength = ctypes.sizeof(memory)
        if not kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            return {"available": False, "reason": "Windows memory counters could not be read."}
        used_gb = (memory.ullTotalPhys - memory.ullAvailPhys) / (1024 ** 3)
        total_gb = memory.ullTotalPhys / (1024 ** 3)
        return {"available": True, "cpu_percent": cpu,
                "memory_percent": float(memory.dwMemoryLoad),
                "memory_used_gb": used_gb, "memory_total_gb": total_gb,
                "logical_processors": os.cpu_count() or 1,
                "sampled_at": time.time()}


def admission_advice(cpu_percent, memory_percent):
    """Explain a conservative next-class recommendation from observed pressure."""
    if cpu_percent is None:
        return ("Collecting CPU samples", "Wait for a second host sample before advising.")
    if cpu_percent >= 85 or memory_percent >= 90:
        return ("Defer new workload", "Host pressure is high; avoid starting additional work yet.")
    if cpu_percent >= 70 or memory_percent >= 80:
        return ("Admit cautiously", "Host pressure is elevated; start work gradually and monitor.")
    return ("Host capacity available", "Current CPU and memory pressure allow another workload.")
