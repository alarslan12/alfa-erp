$ErrorActionPreference = 'Stop'
try {
    $src = $PSScriptRoot
    $dest = Join-Path $env:LOCALAPPDATA 'ALFA_PDF_MultiTool'
    $targetExe = Join-Path $dest 'ALFA_PDF.exe'
    if (Get-Process ALFA_PDF -ErrorAction SilentlyContinue) {
        throw 'ALFA PDF uygulamasi acik. Kapatip tekrar deneyin.'
    }
    if (-not (Test-Path (Join-Path $src 'runtime\python.exe'))) {
        throw 'ZIP dosyasinin tamamini bir klasore cikarin.'
    }
    $versionMatch = [regex]::Match((Get-Content -LiteralPath (Join-Path $src 'Panel.cs') -Raw -Encoding UTF8), 'AssemblyFileVersion\("([^"]+)"\)')
    if (-not $versionMatch.Success) { throw 'Paket surumu okunamadi.' }
    $expectedVersion = $versionMatch.Groups[1].Value
    Push-Location $src
    try {
        & cmd.exe /d /c build.cmd
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path 'ALFA_PDF.exe')) {
            throw 'Windows uygulamasi derlenemedi.'
        }
    } finally { Pop-Location }
    $compiled = [Diagnostics.FileVersionInfo]::GetVersionInfo((Join-Path $src 'ALFA_PDF.exe')).FileVersion
    if ($compiled -ne $expectedVersion) { throw "Derlenen surum hatali: $compiled / $expectedVersion" }
    New-Item -Path $dest -ItemType Directory -Force | Out-Null
    # Preserve settings and the optional QR-page logo from an existing installation.
    if ($src.TrimEnd('\') -ne $dest.TrimEnd('\')) {
        foreach ($name in @('ALFA_PDF.exe','ALFA_PDF.exe.config','work.py','motor.py','stamp.py','scan.py','design.py','advanced.py','course_tools.py','print_ready.py','scan_enhance.py','ocr_engine.py','OCR_KUR.cmd','ocr_kur.ps1','README.md')) {
            Copy-Item -LiteralPath (Join-Path $src $name) -Destination (Join-Path $dest $name) -Force
        }
        Copy-Item -LiteralPath (Join-Path $src 'runtime') -Destination $dest -Recurse -Force
        foreach ($name in @('ayarlar.json','logo.png')) {
            if ((Test-Path (Join-Path $src $name)) -and -not (Test-Path (Join-Path $dest $name))) {
                Copy-Item -LiteralPath (Join-Path $src $name) -Destination (Join-Path $dest $name)
            }
        }
    }
    $installed = [Diagnostics.FileVersionInfo]::GetVersionInfo($targetExe).FileVersion
    if ($installed -ne $expectedVersion) { throw "Kurulan surum hatali: $installed / $expectedVersion" }
    if (-not (Test-Path (Join-Path $dest 'ayarlar.json'))) { throw 'ayarlar.json bulunamadi.' }
    $shell = New-Object -ComObject WScript.Shell
    foreach ($directory in @([Environment]::GetFolderPath('DesktopDirectory'), [Environment]::GetFolderPath('Programs'))) {
        if (-not $directory) { continue }
        New-Item -ItemType Directory -Path $directory -Force | Out-Null
        $shortcut = $shell.CreateShortcut((Join-Path $directory 'ALFA PDF Multi-Tool.lnk'))
        $shortcut.TargetPath = $targetExe
        $shortcut.WorkingDirectory = $dest
        $shortcut.IconLocation = "$targetExe,0"
        $shortcut.Description = 'ALFA PDF Multi-Tool'
        $shortcut.Save()
    }
    Write-Host "ALFA PDF Multi-Tool $installed kuruldu."
    Start-Process -FilePath $targetExe -WorkingDirectory $dest
    exit 0
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Yellow
    exit 1
}
