$ErrorActionPreference = 'Stop'
try {
    Write-Host 'ALFA OCR: yerel Tesseract ve Turkce/Ing/Harf yonu dil verileri.'
    Write-Host 'Yalnizca OCR kurulumu icin internet kullanilir. PDF dosyalari gonderilmez.'
    function Find-Tess {
        $found = Get-Command tesseract.exe -ErrorAction SilentlyContinue
        if ($found) { return $found.Source }
        $paths = @(
            "$env:ProgramFiles\Tesseract-OCR\tesseract.exe",
            "$env:LOCALAPPDATA\Programs\Tesseract-OCR\tesseract.exe"
        )
        foreach ($p in $paths) { if (Test-Path -LiteralPath $p) { return $p } }
    }
    $exe = Find-Tess
    if (-not $exe) {
        if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
            Start-Process 'https://github.com/UB-Mannheim/tesseract/wiki'
            throw 'WinGet yok. Acilan resmi dokumandan Windows Tesseract 5 kurup tekrar deneyin.'
        }
        $answer = Read-Host 'Tesseract 5 WinGet ile kurulsun mu? (E/H)'
        if ($answer -notmatch '^[eEyY]$') { throw 'Kurulum iptal edildi.' }
        & winget.exe install --id UB-Mannheim.TesseractOCR --exact --source winget
        if ($LASTEXITCODE -ne 0) { throw 'WinGet kurulum basarisiz. Tesseract 5 kurulumunu kontrol edin.' }
        $exe = Find-Tess
        if (-not $exe) { throw 'Tesseract kuruldu ancak exe bulunamadi. Uygulamayi yeniden acin.' }
    }
    $dir = Join-Path $env:LOCALAPPDATA 'ALFA_PDF_MultiTool\ocr\tessdata'
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    foreach ($lang in @('tur','eng','osd')) {
        $file = Join-Path $dir "$lang.traineddata"
        if (Test-Path -LiteralPath $file) { continue }
        $part = "$file.download"
        try {
            Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/$lang.traineddata" -OutFile $part
            if ((Get-Item -LiteralPath $part).Length -lt 100000) { throw "Dil paketi eksik: $lang" }
            Move-Item -LiteralPath $part -Destination $file
        } finally { if (Test-Path -LiteralPath $part) { Remove-Item -LiteralPath $part -Force } }
    }
    $langs = & $exe --tessdata-dir "$dir" --list-langs
    if ($LASTEXITCODE -ne 0 -or @('tur','eng','osd' | Where-Object {$_ -notin $langs}).Count -gt 0) { throw 'OCR dil paketi kontrolu basarisiz.' }
    Write-Host 'OCR hazir. ALFA uygulamasina donun.'
    exit 0
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Yellow
    exit 1
}
