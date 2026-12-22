# WARNING: only for temporary HyperExecute VMs. Do not run on your own machine.
#
# Resets the MySQL root@localhost password to empty on the HyperExecute VM.
#
# The cloud image's root password is unknown, so the server is started once
# with an --init-file that runs ALTER USER, then shut down, and the Windows
# service is started again normally.
#
# Run with: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\reset-mysql-root.ps1

$ErrorActionPreference = 'Stop'

$ServiceName = 'MySQL80'
$Port = 3306

function Wait-Port([int]$port, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $client = New-Object System.Net.Sockets.TcpClient
        try {
            $client.Connect('127.0.0.1', $port)
            return $true
        } catch {
            Start-Sleep -Seconds 1
        } finally {
            $client.Close()
        }
    }
    return $false
}

function Wait-PortClosed([int]$port, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        if (-not (Wait-Port $port 1)) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}

# --- Locate mysqld and its config from the service definition -------------

$svc = Get-CimInstance Win32_Service -Filter "Name='$ServiceName'"
if (-not $svc) { throw "[reset-root] MySQL service '$ServiceName' not found." }

Write-Host "[reset-root] Service command line: $($svc.PathName)"

if ($svc.PathName -match '^"([^"]+)"') {
    $mysqld = $Matches[1]
} else {
    $mysqld = ($svc.PathName -split '\s+')[0]
}

$defaultsFile = $null
if ($svc.PathName -match '--defaults-file=(?:"([^"]+)"|(\S+))') {
    $defaultsFile = if ($Matches[1]) { $Matches[1] } else { $Matches[2] }
}

$bin = Split-Path $mysqld
$mysql = Join-Path $bin 'mysql.exe'
$mysqladmin = Join-Path $bin 'mysqladmin.exe'

foreach ($exe in @($mysqld, $mysql, $mysqladmin)) {
    if (-not (Test-Path $exe)) { throw "[reset-root] Not found: $exe" }
}

Write-Host "[reset-root] mysqld:        $mysqld"
Write-Host "[reset-root] defaults file: $defaultsFile"

# --- Stop the service ----------------------------------------------------------

if ((Get-Service $ServiceName).Status -ne 'Stopped') {
    Write-Host "[reset-root] Stopping $ServiceName..."
    Stop-Service $ServiceName -Force
    (Get-Service $ServiceName).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(60))
}

if (-not (Wait-PortClosed $Port 30)) {
    throw "[reset-root] Port $Port is still in use after stopping $ServiceName."
}

# --- Start mysqld once with the init file --------------------------------------

$workDir = Join-Path $env:TEMP 'mysql-reset-root'
New-Item -ItemType Directory -Force -Path $workDir | Out-Null

$initFile = Join-Path $workDir 'init.sql'
$stdoutLog = Join-Path $workDir 'mysqld.out.log'
$stderrLog = Join-Path $workDir 'mysqld.err.log'

# ASCII, no BOM: mysqld reads the init file as plain SQL.
[System.IO.File]::WriteAllText(
    $initFile,
    "ALTER USER 'root'@'localhost' IDENTIFIED BY '';`r`n",
    (New-Object System.Text.ASCIIEncoding)
)

$mysqldArgs = @()
if ($defaultsFile) { $mysqldArgs += "--defaults-file=`"$defaultsFile`"" }
$mysqldArgs += "--init-file=`"$($initFile -replace '\\', '/')`""
$mysqldArgs += '--console'

Write-Host "[reset-root] Starting mysqld with init file..."
$proc = Start-Process -FilePath $mysqld -ArgumentList $mysqldArgs -PassThru -NoNewWindow `
    -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog

try {
    if (-not (Wait-Port $Port 90)) {
        Write-Host "[reset-root] mysqld did not open port $Port. Server log:"
        if (Test-Path $stderrLog) { Get-Content $stderrLog | Select-Object -Last 40 | Write-Host }
        throw "[reset-root] mysqld failed to start with the init file."
    }

    # Confirm root now logs in with no password.
    $env:MYSQL_PWD = $null
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue

    & $mysql --protocol=TCP --host=127.0.0.1 --port=$Port --user=root `
        --batch --execute="SELECT CURRENT_USER();"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[reset-root] Server log:"
        if (Test-Path $stderrLog) { Get-Content $stderrLog | Select-Object -Last 40 | Write-Host }
        throw "[reset-root] root login with empty password failed after reset."
    }
    Write-Host "[reset-root] root@localhost now has an empty password."

    Write-Host "[reset-root] Shutting down temporary mysqld..."
    & $mysqladmin --protocol=TCP --host=127.0.0.1 --port=$Port --user=root shutdown
    if (-not $proc.WaitForExit(60000)) {
        Write-Host "[reset-root] mysqld did not exit; stopping it."
        Stop-Process -Id $proc.Id -Force
    }
} catch {
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    throw
} finally {
    Remove-Item $initFile -Force -ErrorAction SilentlyContinue
}

if (-not (Wait-PortClosed $Port 30)) {
    throw "[reset-root] Port $Port still in use after shutting down temporary mysqld."
}

# --- Start the service normally ------------------------------------------------

Write-Host "[reset-root] Starting $ServiceName..."
Start-Service $ServiceName
(Get-Service $ServiceName).WaitForStatus('Running', [TimeSpan]::FromSeconds(60))

if (-not (Wait-Port $Port 60)) {
    throw "[reset-root] $ServiceName is running but port $Port is not reachable."
}

Write-Host "[reset-root] $ServiceName is running on port $Port with an empty root password."
exit 0
