$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $pythonExe)) {
    throw "Khong tim thay .venv tai $pythonExe. Hay tao venv va cai requirements.txt truoc."
}

Push-Location $projectRoot
try {
    & $pythonExe manage.py migrate --noinput
    & $pythonExe manage.py ensure_local_admin --if-configured
    & $pythonExe manage.py runserver 127.0.0.1:8000
}
finally {
    Pop-Location
}
