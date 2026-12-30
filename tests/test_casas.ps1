# PowerShell 7. Start only the local capture instance and leave other sessions alone.
param(
    [Parameter(Mandatory)][string]$Gmod,
    [switch]$BaseR7,
    [switch]$BaseR8,
    [switch]$BaseR9,
    [switch]$BaseR10,
    [string]$Bsp = (Join-Path $PSScriptRoot '../ttt_santa_oliva.bsp'),
    [string]$OutputDir = (Join-Path $PSScriptRoot '../capturas/revision-cami')
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Gmod).Path
$game = Join-Path $root 'garrysmod'
$testName = 'ttt_santa_oliva_casas'
$target = Join-Path $game "maps/$testName.bsp"
$lua = Join-Path $game 'lua/autorun/santa_oliva_casas_capture.lua'
$results = Join-Path $game 'data/santa_oliva_casas'
$capture = Join-Path $PSScriptRoot 'capture_casas.lua'
if (($BaseR8 -and $BaseR7) -or ($BaseR9 -and ($BaseR8 -or $BaseR7))) { throw 'Elige una sola referencia.' }
if ($BaseR10) {
    if ($BaseR7 -or $BaseR8 -or $BaseR9 -or !$PSBoundParameters.ContainsKey('Bsp')) { throw 'Usa solo -BaseR10 y -Bsp con la R10.' }
    $capture = Join-Path $PSScriptRoot 'capture_base_r10.lua'
    if (!$PSBoundParameters.ContainsKey('OutputDir')) {
        $OutputDir = Join-Path $PSScriptRoot '../capturas/base-r10'
    }
}
if ($BaseR9) {
    if (!$PSBoundParameters.ContainsKey('Bsp')) { throw 'Indica la ruta de la R9 con -Bsp.' }
    $capture = Join-Path $PSScriptRoot 'capture_base_r9.lua'
    if (!$PSBoundParameters.ContainsKey('OutputDir')) {
        $OutputDir = Join-Path $PSScriptRoot '../capturas/base-r9'
    }
}
if ($BaseR8) {
    if (!$PSBoundParameters.ContainsKey('Bsp')) { throw 'Indica la ruta de la R8 con -Bsp.' }
    $capture = Join-Path $PSScriptRoot 'capture_base_r8.lua'
    if (!$PSBoundParameters.ContainsKey('OutputDir')) {
        $OutputDir = Join-Path $PSScriptRoot '../capturas/base-r8'
    }
}
if ($BaseR7) {
    if (!$PSBoundParameters.ContainsKey('Bsp')) { throw 'Indica la ruta de la R7 con -Bsp.' }
    $capture = Join-Path $PSScriptRoot 'capture_base_r7.lua'
    if (!$PSBoundParameters.ContainsKey('OutputDir')) {
        $OutputDir = Join-Path $PSScriptRoot '../capturas/base-r7'
    }
}
$map = (Resolve-Path -LiteralPath $Bsp).Path
$log = Join-Path $game 'console.log'
$before = if (Test-Path -LiteralPath $log) { (Get-Item -LiteralPath $log).Length } else { 0 }
$stamp = [DateTime]::UtcNow
if ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $lua)) {
    throw 'La copia de prueba ya existe.'
}
$probe = $null
$created = @{}
try {
    [IO.File]::Copy($map, $target, $false)
    $created[$target] = (Get-FileHash -LiteralPath $target).Hash
    [IO.File]::Copy($capture, $lua, $false)
    $created[$lua] = (Get-FileHash -LiteralPath $lua).Hash
    $launchOptions = @('-multirun','-windowed','-w','1280','-h','720','-console','-condebug',
        '-novid','-noaddons','-noworkshop','+sv_lan','1','+gamemode','sandbox','+map',$testName,'+hideconsole')
    $probe = Start-Process -FilePath (Join-Path $root 'gmod_win64.exe') -WorkingDirectory $root -ArgumentList $launchOptions -WindowStyle Hidden -PassThru
    $files = @()
    for ($i=0; $i -lt 170; $i++) {
        if ($probe.HasExited) { Write-Output "Gmod exit $($probe.ExitCode)"; break }
        Start-Sleep -Seconds 1
        if (Test-Path -LiteralPath $results) {
            $files = @(Get-ChildItem -LiteralPath $results -File -Filter '*.jpg' | Where-Object LastWriteTimeUtc -ge $stamp)
            if ($files.Count -ge 15) { break }
        }
    }
    if ($files.Count -ne 15) { throw "Capturas incompletas" }
    $captureDir = (New-Item -ItemType Directory -Force $OutputDir).FullName
    Start-Sleep -Milliseconds 700
    if (Test-Path -LiteralPath $log) {
        $inputLog = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
        try {
            if ($inputLog.Length -ge $before) { $inputLog.Position = $before }
            $reader = [IO.StreamReader]::new($inputLog)
            $data = $reader.ReadToEnd()
            $lines = $data -split '\r?\n' | Where-Object { $_ -match '^Map:|^Gamemode:|^SANTA_|^\[ERROR\]' }
            if ($lines -notcontains "SANTA_CAPTURE_DONE 15") { throw 'Falta el final del registro de GMod.' }
            $files | Copy-Item -Destination $captureDir
            $lines | Set-Content -LiteralPath (Join-Path $captureDir 'prueba-motor.txt') -Encoding utf8
            $lines | Where-Object { $_ -notmatch '^SANTA_MESH' }
            Write-Output "SHA256 $($created[$target])"
        } finally {
            $inputLog.Dispose()
        }
    } else { throw "No se encontró console.log" }
    "Capturas: $($files.Count)"

} finally {
    if ($probe -and !$probe.HasExited) { Stop-Process -Id $probe.Id; $probe.WaitForExit(3000) | Out-Null }
    foreach ($path in $created.Keys) {
        if ((Test-Path -LiteralPath $path) -and (Get-FileHash -LiteralPath $path).Hash -eq $created[$path]) {
            Remove-Item -LiteralPath $path
        }
    }
}
