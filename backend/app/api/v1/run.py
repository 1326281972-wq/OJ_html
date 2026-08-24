"""运行样例接口：POST /api/v1/run。

等价替代 OJ_web 的浏览器内 WASM 编译运行（clang22 资源约 90MB 不便随 OJ_html 分发），
改为服务端本地 g++ 编译 + 运行单个输入，返回 stdout/stderr/编译错误/耗时/内存。
登录用户即可调用；评测（提交判题）仍走 judge 评测机，二者互不影响。
"""
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ...core.errors import ApiError
from ...db import get_db
from ...models.models import User
from .deps import get_current_user

router = APIRouter()

COMPILE_TIMEOUT = 20.0
RUN_TIMEOUT = 5.0  # 样例运行上限 5s


class RunIn(BaseModel):
    code: str = Field(min_length=1, max_length=65536)
    input: str = Field(default="", max_length=65536)


def _resolve_cxx() -> str | None:
    """优先 CXX 环境变量，其次 PATH 中的 g++。返回可执行文件路径或 None。"""
    cxx_env = (os.getenv("CXX") or "").strip()
    if cxx_env and Path(cxx_env).is_file():
        return cxx_env
    return shutil.which("g++")


def _peak_ws_kb(pid: int) -> int:
    """Windows 内存峰值采样（PeakWorkingSetSize, KB）。非 Windows 返回 0。"""
    if os.name != "nt":
        return 0
    import ctypes
    from ctypes import wintypes

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    PROCESS_QUERY_INFORMATION = 0x0400
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.GetProcessMemoryInfo.restype = wintypes.BOOL
    k32.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
    if not handle:
        return 0
    try:
        c = PROCESS_MEMORY_COUNTERS()
        c.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        if k32.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
            return int(c.PeakWorkingSetSize) // 1024
        return 0
    finally:
        k32.CloseHandle(handle)


def _compile(cxx: str, workdir: Path, code: str) -> tuple[Path | None, str]:
    src = workdir / "main.cpp"
    exe = workdir / "main.exe"
    src.write_text(code, encoding="utf-8")
    cmd = [cxx, "-O2", "-std=c++17", "-DONLINE_JUDGE", "-o", str(exe), str(src)]
    env = dict(os.environ)
    env["PATH"] = str(Path(cxx).resolve().parent) + os.pathsep + env.get("PATH", "")
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=COMPILE_TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return None, "compile timeout"
    if proc.returncode != 0:
        text = (proc.stderr or proc.stdout or b"").decode("utf-8", "replace").strip()
        return None, text or "(no compiler output)"
    return exe, ""


def _run(exe: Path, stdin_data: bytes) -> dict:
    proc = subprocess.Popen(
        [str(exe)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(exe.parent),
    )
    stop = {"flag": False}
    peak = {"kb": 0}

    def sampler():
        while not stop["flag"]:
            try:
                kb = _peak_ws_kb(proc.pid)
            except Exception:
                kb = 0
            if kb > peak["kb"]:
                peak["kb"] = kb
            time.sleep(0.03)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    t0 = time.perf_counter()
    try:
        out, err = proc.communicate(input=stdin_data, timeout=RUN_TIMEOUT)
        timed_out = False
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        out, err = b"[timed out after %ss]\n" % str(RUN_TIMEOUT).encode(), b""
        timed_out = True
    stop["flag"] = True
    th.join(timeout=1)
    wall = int((time.perf_counter() - t0) * 1000)
    return {
        "stdout": out.decode("utf-8", "replace"),
        "stderr": err.decode("utf-8", "replace"),
        "time_ms": wall,
        "memory_kb": peak["kb"],
        "timed_out": timed_out,
        "exit_code": None if timed_out else proc.returncode,
    }


@router.post("/run")
def run_code(
    body: RunIn,
    user: User = Depends(get_current_user),
    db=Depends(get_db),  # noqa: ARG001 - 保持与鉴权依赖一致
):
    cxx = _resolve_cxx()
    if cxx is None:
        raise ApiError(400, 40001, "服务端未找到 g++ 编译器：请安装 MinGW 或设置 CXX 环境变量")
    workdir = Path(tempfile.mkdtemp(prefix="oj_run_"))
    try:
        exe, compile_err = _compile(cxx, workdir, body.code)
        if exe is None:
            return {"code": 0, "message": "ok", "data": {"ok": False, "compile_error": compile_err}}
        result = _run(exe, body.input.encode("utf-8"))
        return {"code": 0, "message": "ok", "data": {"ok": True, **result}}
    finally:
        import shutil

        shutil.rmtree(workdir, ignore_errors=True)
