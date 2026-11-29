param(
    [ValidateSet("start", "update", "stop")]
    [string]$Action = "start"
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir = (Resolve-Path (Join-Path $ScriptDir "..\..")).Path
Set-Location $RootDir

$RepoZipUrl = "https://github.com/MrRakun35/NovaTrade/archive/refs/heads/main.zip"
$AppUrl = "http://127.0.0.1:8888/"

function Write-Info($msg)  { Write-Host "[NovaTrade] $msg" -ForegroundColor Green }
function Write-Warn($msg)  { Write-Host "[NovaTrade] $msg" -ForegroundColor Yellow }
function Write-Err($msg)   { Write-Host "[NovaTrade HATA] $msg" -ForegroundColor Red }

function New-RandHex([int]$Bytes = 24) {
    $buf = New-Object byte[] $Bytes
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($buf)
    $rng.Dispose()
    return ($buf | ForEach-Object { $_.ToString("x2") }) -join ""
}

function Get-EnvKey([string]$FilePath, [string]$Key) {
    if (-not (Test-Path $FilePath)) { return "" }
    $pattern = "^\s*$([regex]::Escape($Key))=(.*)$"
    $lines = Get-Content -Path $FilePath -Encoding UTF8
    $val = ""
    foreach ($line in $lines) {
        if ($line -match $pattern) {
            $val = $Matches[1].Trim().Trim('"').Trim("'")
        }
    }
    return $val
}

function Set-EnvKey([string]$FilePath, [string]$Key, [string]$Value) {
    $lines = if (Test-Path $FilePath) { Get-Content -Path $FilePath -Encoding UTF8 } else { @() }
    $pattern = "^\s*$([regex]::Escape($Key))="
    $out = New-Object System.Collections.Generic.List[string]
    $done = $false
    foreach ($line in $lines) {
        if ($line -match $pattern) {
            if (-not $done) {
                $out.Add("$Key=$Value")
                $done = $true
            }
            continue
        }
        $out.Add($line)
    }
    if (-not $done) {
        $out.Add("$Key=$Value")
    }
    [System.IO.File]::WriteAllLines($FilePath, $out, (New-Object System.Text.UTF8Encoding($false)))
}

function Ensure-Docker {
    $dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
    if (-not $dockerCmd) {
        Write-Err "Docker Desktop kurulu degil."
        Write-Warn "Docker Desktop indirme sayfasi aciliyor..."
        Start-Process "https://www.docker.com/products/docker-desktop/"
        Write-Warn "Docker Desktop kurduktan sonra NovaTrade-Baslat.bat dosyasini tekrar acin."
        exit 1
    }

    & docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Info "Docker Desktop baslatiliyor, lutfen bekleyin..."
        $candidates = @(
            "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe",
            "$env:LocalAppData\Docker\Docker Desktop.exe"
        )
        foreach ($exe in $candidates) {
            if (Test-Path $exe) {
                Start-Process $exe
                break
            }
        }
        $ready = $false
        for ($i = 0; $i -lt 45; $i++) {
            & docker info *> $null
            if ($LASTEXITCODE -eq 0) { $ready = $true; break }
            Write-Host -NoNewline "."
            Start-Sleep -Seconds 2
        }
        Write-Host ""
        if (-not $ready) {
            Write-Err "Docker Desktop 90 saniye icinde hazir olmadi. Lutfen Docker Desktop'i acip tekrar deneyin."
            exit 1
        }
    }
    Write-Info "Docker hazir."
}

function Ensure-Env {
    $envPath = Join-Path $RootDir ".env"
    $examplePath = Join-Path $RootDir ".env.example"
    $created = $false

    if (-not (Test-Path $envPath)) {
        Write-Info "Ilk kurulum: .env dosyasi olusturuluyor..."
        Copy-Item -Path $examplePath -Destination $envPath
        $created = $true
    }

    $secret = Get-EnvKey $envPath "SECRET_KEY"
    if ([string]::IsNullOrWhiteSpace($secret) -or $secret -eq "quantdinger-secret-key-change-me") {
        Set-EnvKey $envPath "SECRET_KEY" (New-RandHex 32)
    }
    if ([string]::IsNullOrWhiteSpace((Get-EnvKey $envPath "CREDENTIAL_ENCRYPTION_KEY"))) {
        Set-EnvKey $envPath "CREDENTIAL_ENCRYPTION_KEY" (New-RandHex 32)
    }
    if ([string]::IsNullOrWhiteSpace((Get-EnvKey $envPath "POSTGRES_PASSWORD"))) {
        Set-EnvKey $envPath "POSTGRES_PASSWORD" (New-RandHex 20)
    }
    if ([string]::IsNullOrWhiteSpace((Get-EnvKey $envPath "REDIS_PASSWORD"))) {
        Set-EnvKey $envPath "REDIS_PASSWORD" (New-RandHex 20)
    }
    if ([string]::IsNullOrWhiteSpace((Get-EnvKey $envPath "CELERY_REDIS_PASSWORD"))) {
        Set-EnvKey $envPath "CELERY_REDIS_PASSWORD" (New-RandHex 20)
    }

    if ($created) {
        Set-EnvKey $envPath "ADMIN_USER" "NovaTrade"
        Set-EnvKey $envPath "QD_SANDBOX_ALLOW_NO_LANDLOCK" "true"
        Set-EnvKey $envPath "ENABLED_TRADING_VENUES" "alpaca,ibkr,tiger,webull,forthright,binance,okx,bybit,bitget,gate,htx,hyperliquid,aster,rota"
        Write-Info "Ilk kurulum ayarlari tamamlandi (Varsayilan kullanici: NovaTrade)."
    }
}

function Wait-ForApp {
    Write-Info "NovaTrade servislerinin hazir olmasi bekleniyor..."
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $r1 = Invoke-WebRequest -Uri "http://127.0.0.1:8888/health" -UseBasicParsing -TimeoutSec 2
            $r2 = Invoke-WebRequest -Uri "http://127.0.0.1:8888/api/health" -UseBasicParsing -TimeoutSec 2
            if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) {
                Write-Host ""
                return $true
            }
        } catch {}
        Write-Host -NoNewline "."
        Start-Sleep -Seconds 2
    }
    Write-Host ""
    return $false
}

function Invoke-Start {
    Write-Host "============================================"
    Write-Host "         NovaTrade Baslatiliyor..."
    Write-Host "============================================"
    Ensure-Docker
    Ensure-Env

    & docker image inspect quantdinger-backend:local *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Servisler baslatiliyor..."
        & docker compose up -d
    } else {
        Write-Info "Ilk acilis: Backend imaji hazirlaniyor (1-3 dakika surebilir)..."
        & docker compose up -d --build
    }

    if (Wait-ForApp) {
        Write-Info "NovaTrade hazir! Tarayici aciliyor: $AppUrl"
    } else {
        Write-Warn "Servisler hala aciliyor olabilir. Tarayicida su adresi kontrol edin: $AppUrl"
    }
    Start-Process $AppUrl
}

function Invoke-Update {
    Write-Host "============================================"
    Write-Host "         NovaTrade Guncelleniyor..."
    Write-Host "============================================"
    Ensure-Docker

    $gitCmd = Get-Command git -ErrorAction SilentlyContinue
    if ((Test-Path (Join-Path $RootDir ".git")) -and $gitCmd) {
        Write-Info "GitHub'dan son guncellemeler cekiliyor..."
        & git pull --ff-only origin main
        if ($LASTEXITCODE -ne 0) {
            Write-Err "Git guncellemesi yerel degisiklikler nedeniyle durdu."
            exit 1
        }
    } else {
        Write-Info "GitHub'dan en guncel surum indiriliyor (.env ayarlariniz korunur)..."
        $tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("novatrade-update-" + [guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $tmpDir | Out-Null
        try {
            $zipFile = Join-Path $tmpDir "novatrade.zip"
            Invoke-WebRequest -Uri $RepoZipUrl -OutFile $zipFile -UseBasicParsing
            Expand-Archive -Path $zipFile -DestinationPath $tmpDir -Force
            $extracted = Get-ChildItem -Path $tmpDir -Directory | Select-Object -First 1
            if ($extracted) {
                & robocopy $extracted.FullName $RootDir /E /XF ".env" /XD ".git" /NFL /NDL /NJH /NJS /NC /NS | Out-Null
            }
        } finally {
            Remove-Item -Path $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    Ensure-Env
    Write-Info "Guncel servisler derlenip yeniden baslatiliyor (verileriniz korunur)..."
    & docker compose up -d --build

    if (Wait-ForApp) {
        Write-Info "Guncelleme tamamlandi! Tarayici aciliyor: $AppUrl"
    } else {
        Write-Warn "Guncelleme tamamlandi, servisler aciliyor: $AppUrl"
    }
    Start-Process $AppUrl
}

function Invoke-Stop {
    Write-Host "============================================"
    Write-Host "         NovaTrade Durduruluyor..."
    Write-Host "============================================"
    Ensure-Docker
    & docker compose down
    Write-Info "NovaTrade guvenle durduruldu (veritabaniniz ve ayarlariniz korundu)."
}

switch ($Action) {
    "start"  { Invoke-Start }
    "update" { Invoke-Update }
    "stop"   { Invoke-Stop }
}
