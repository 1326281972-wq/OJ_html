# Judge daemon (real g++ judging). Run from repo root.
# Usage: powershell -ExecutionPolicy Bypass -File scripts/start_judge.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$py = "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
# 自动探测编译器：CXX 未设置时，优先项目自带 toolchain，否则 PATH 中的 g++
if (-not $env:CXX) {
    if (Test-Path "judge\toolchain\w64devkit\bin\g++.exe") {
        $env:CXX = (Resolve-Path "judge\toolchain\w64devkit\bin\g++.exe").Path
        Write-Host "[judge] using bundled toolchain: $env:CXX"
    } elseif (Test-Path "..\OJ_web\judge\toolchain\w64devkit\bin\g++.exe") {
        # 兄弟项目 OJ_web 已下载过 w64devkit，直接复用，避免重复下载
        $env:CXX = (Resolve-Path "..\OJ_web\judge\toolchain\w64devkit\bin\g++.exe").Path
        Write-Host "[judge] using sibling project toolchain: $env:CXX"
    } elseif (Get-Command g++ -ErrorAction SilentlyContinue) {
        $env:CXX = (Get-Command g++).Source
        Write-Host "[judge] using system g++: $env:CXX"
    } else {
        Write-Host "[judge] WARNING: no g++ found. Set CXX env var, e.g. CXX=C:\path\to\g++.exe (submissions will return judge_error)"
    }
}
Write-Host "[judge] starting judge_daemon.py ..."
& $py "judge\judge_daemon.py"
