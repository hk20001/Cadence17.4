param([switch]$Test)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    $common = '/nologo','/platform:x64','/optimize+','/codepage:65001','/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll'
    & $compiler @common /target:exe /main:IconMaker /out:IconMaker.exe CadenceZH.cs IconMaker.cs
    if ($LASTEXITCODE) { throw 'Icon compilation failed' }
    & .\IconMaker.exe
    if ($LASTEXITCODE) { throw 'Icon generation failed' }
    & $compiler @common /target:winexe /win32icon:CadenceZH.ico /out:CadenceZH.exe CadenceZH.cs
    if ($LASTEXITCODE) { throw 'GUI compilation failed' }
    if ($Test) {
        & $compiler @common /target:exe /define:LOCAL_TEST /win32icon:CadenceZH.ico /out:Smoke.exe CadenceZH.cs Smoke.cs
        if ($LASTEXITCODE) { throw 'Test compilation failed' }
        & .\Smoke.exe
        if ($LASTEXITCODE) { throw 'Test failed' }
    }
    Get-FileHash -LiteralPath '.\CadenceZH.exe' -Algorithm SHA256
} finally {
    Pop-Location
}
