<#
.SYNOPSIS
Set up the Nomos legislation search for Claude Code and OpenCode (Windows).

.DESCRIPTION
Installs uv for your user if it is missing (from astral.sh, the official
installer), copies the server into your user profile, asks once for the connection string
the Nomos team sent you, tests the connection, and registers the server in each
assistant for all your projects. The connection string is kept in one file in
your profile; no assistant's configuration holds it.

Run the script again to change the connection string or to install a newer
version of the server.

.PARAMETER Client
all (default), claude or opencode.

.PARAMETER Uninstall
Remove what this script set up.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1

.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -Client claude

.EXAMPLE
powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall
#>

# This file is plain ASCII on purpose: Windows PowerShell 5.1 reads a script
# without a byte-order mark as ANSI, which would garble accented letters.
[CmdletBinding()]
param(
    [ValidateSet('all', 'claude', 'opencode')]
    [string]$Client = 'all',
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'

$Name = 'nomos-legislation'
$Dir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'nomos-legislation-mcp'
$Server = Join-Path $Dir 'nomos_legislation_mcp.py'
$UrlFile = Join-Path $Dir 'database-url'
$Source = Join-Path $PSScriptRoot 'nomos_legislation_mcp.py'
$UvDocs = 'https://docs.astral.sh/uv/getting-started/installation/'
# Where uv's own installer comes from; NOMOS_UV_INSTALLER can point to a copy IT hosts.
$UvInstaller = if ($env:NOMOS_UV_INSTALLER) { $env:NOMOS_UV_INSTALLER } else { 'https://astral.sh/uv/install.ps1' }
$OnWindows = ($PSVersionTable.PSEdition -ne 'Core') -or $IsWindows

function Stop-WithError([string]$Message) {
    [Console]::Error.WriteLine("Error: $Message")
    exit 1
}

# The full path of a program on PATH, or $null. -CommandType Application skips the
# .ps1 shims npm installs, which the execution policy may refuse to run.
function Find-Program([string]$Program) {
    $found = Get-Command $Program -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { return $found.Path }
    return $null
}

# Runs a program and returns its exit code. With -Quiet its output is kept in
# $script:ProgramOutput instead of shown. Windows PowerShell 5.1 turns what a
# program writes to stderr into a terminating error when the stream is
# redirected, so the preference is relaxed for the call.
function Invoke-Program {
    param([string]$Path, [string[]]$Arguments, [switch]$Quiet)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ($Quiet) {
            $script:ProgramOutput = (& $Path @Arguments 2>&1 | Out-String)
        } else {
            & $Path @Arguments | Out-Host
        }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Test-Wanted([string]$Which) {
    return ($Client -eq 'all') -or ($Client -eq $Which)
}

$claude = Find-Program 'claude'
$opencode = Find-Program 'opencode'

if ($Uninstall) {
    if ($claude -and (Invoke-Program $claude @('mcp', 'remove', $Name, '--scope', 'user') -Quiet) -eq 0) {
        Write-Host 'Claude Code: removed.'
    }
    foreach ($file in @($Server, $UrlFile)) {
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -Force }
    }
    if ((Test-Path -LiteralPath $Dir) -and -not (Get-ChildItem -LiteralPath $Dir -Force)) {
        Remove-Item -LiteralPath $Dir
    }
    Write-Host "Removed the server and the stored connection string from $Dir."
    if ($opencode) {
        Write-Host "OpenCode has no command to remove a server: delete the `"$Name`" entry from its"
        Write-Host "opencode.json by hand ('opencode debug paths' shows the config folder)."
    }
    exit 0
}

# --- uv, by its full path: an assistant started from the desktop may not have your shell's PATH
function Find-Uv {
    $onPath = Find-Program 'uv'
    if ($onPath) { return $onPath }
    $candidates = @(
        $(if ($env:XDG_BIN_HOME) { Join-Path $env:XDG_BIN_HOME 'uv.exe' }),
        (Join-Path $HOME '.local\bin\uv.exe'),
        (Join-Path $HOME '.cargo\bin\uv.exe'),
        (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Microsoft\WinGet\Links\uv.exe')
    )
    return $candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
}

# uv's official installer, for this user only (no admin rights), in a separate
# PowerShell so that its own errors cannot end this script. It goes through the
# Windows proxy with your Windows login, as a browser would.
function Install-Uv {
    Write-Host "uv, the program that runs the search server, is not installed. Installing it from $UvInstaller ..."
    $command = @(
        '[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12'
        'try { [Net.WebRequest]::DefaultWebProxy.Credentials = [Net.CredentialCache]::DefaultNetworkCredentials } catch { }'
        "Invoke-RestMethod '$UvInstaller' | Invoke-Expression"
    ) -join '; '
    $shell = (Get-Process -Id $PID).Path
    $code = Invoke-Program $shell @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $command)
    $installed = Find-Uv
    if ($code -ne 0 -or -not $installed) {
        Stop-WithError "uv could not be installed (see the message above). Install it by hand ($UvDocs), open a new terminal and run this script again."
    }
    Write-Host "uv installed: $installed"
    return $installed
}

$Uv = Find-Uv
if (-not $Uv) { $Uv = Install-Uv }

# --- the server
if (-not (Test-Path -LiteralPath $Source)) {
    Stop-WithError 'nomos_legislation_mcp.py must be in the same folder as this script.'
}
New-Item -ItemType Directory -Path $Dir -Force | Out-Null
if ((Resolve-Path -LiteralPath $Source).Path -ne $Server) {
    Copy-Item -LiteralPath $Source -Destination $Server -Force
}

# --- the connection string: NOMOS_DATABASE_URL if set, else asked for, else the one already stored
$stored = (Test-Path -LiteralPath $UrlFile) -and ((Get-Item -LiteralPath $UrlFile).Length -gt 0)
$url = $env:NOMOS_DATABASE_URL
if (-not $url) {
    if ($stored) {
        $prompt = 'Connection string (press Enter to keep the one already stored)'
    } else {
        $prompt = 'Connection string from the Nomos team (postgresql://...; it is not shown as you paste it)'
    }
    try {
        $secure = Read-Host -Prompt $prompt -AsSecureString
        $url = (New-Object System.Net.NetworkCredential('', $secure)).Password
    } catch {
        $url = ''   # no terminal to ask in
    }
}
$url = "$url" -replace '\s', ''
if ($url) {
    if ($url -notmatch '^postgres(ql)?://') {
        Stop-WithError 'that is not a connection string: it must start with postgresql://'
    }
    # UTF-8 without a byte-order mark. The profile folder is already private to you on Windows.
    [System.IO.File]::WriteAllText($UrlFile, $url + "`n")
    if (-not $OnWindows) {
        & chmod 700 $Dir
        & chmod 600 $UrlFile
    }
} elseif (-not $stored) {
    Stop-WithError 'no connection string given. Run this script in a terminal, or set NOMOS_DATABASE_URL first.'
}
$url = $null

# --- test it the way the assistants will run it
Write-Host 'Testing the connection (the first run downloads a few small Python packages)...'
$savedUrl = $env:NOMOS_DATABASE_URL
$env:NOMOS_DATABASE_URL = $null
try {
    $check = Invoke-Program $Uv @('run', $Server, '--check')
} finally {
    $env:NOMOS_DATABASE_URL = $savedUrl
}

# --- register, for all projects
if (Test-Wanted 'claude') {
    if (-not $claude) {
        Write-Host 'Claude Code: not found on this machine, skipped.'
    } else {
        [void](Invoke-Program $claude @('mcp', 'remove', $Name, '--scope', 'user') -Quiet)
        if ((Invoke-Program $claude @('mcp', 'add', '--scope', 'user', $Name, '--', $Uv, 'run', $Server) -Quiet) -eq 0) {
            Write-Host 'Claude Code: registered. It appears under /mcp in your next session.'
        } else {
            Write-Host "Claude Code: could not register the server:`n$script:ProgramOutput"
        }
    }
}
if (Test-Wanted 'opencode') {
    if (-not $opencode) {
        Write-Host 'OpenCode: not found on this machine, skipped.'
    } else {
        [void](Invoke-Program $opencode @('mcp', 'add', '--help') -Quiet)
        if ($script:ProgramOutput -match '--global') {
            if ((Invoke-Program $opencode @('mcp', 'add', '--global', $Name, '--', $Uv, 'run', $Server) -Quiet) -eq 0) {
                Write-Host 'OpenCode: registered. Restart OpenCode to load it.'
            } else {
                Write-Host "OpenCode: could not register the server:`n$script:ProgramOutput"
            }
        } else {
            $command = ConvertTo-Json @($Uv, 'run', $Server) -Compress
            Write-Host 'OpenCode: this version cannot be set up by a script. Add this to the "mcp" section'
            Write-Host 'of your global opencode.json (usually .config\opencode\opencode.json in your user folder):'
            Write-Host "  `"$Name`": {`"type`": `"local`", `"command`": $command, `"enabled`": true}"
        }
    }
}

if ($check -ne 0) {
    Write-Host ''
    Write-Host 'The connection test failed (see the message above), so the assistants cannot search yet.'
    Write-Host 'Once the cause is fixed, run this script again.'
    exit 2
}
Write-Host ''
Write-Host 'Done. Ask your assistant: "Use the Nomos tools to tell me what the legislation corpus covers."'
