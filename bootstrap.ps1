<#
Your AI Business: the installer for native Windows (no WSL): one command, then three sign-ins. It never asks for administrator rights.

It puts Git (MinGit) and GitHub's tool (gh) and Bitwarden's tool (bw) under %LOCALAPPDATA%\Programs\AIOS, from each
vendor's official zip, downloaded over TLS 1.2, checked against a pinned SHA-256 BEFORE anything is unpacked, then added
to your user PATH only. It installs Claude Code with Anthropic's own installer (also no administrator). It walks the
GitHub, Bitwarden and Claude sign-ins, shows you the signed-in GitHub account and waits for you to type its name before
it makes any repo, then makes your private memory repo from the Your AI Business template (or clones it if it already exists on
your GitHub) and opens Claude in that repo.

Git here is MinGit, which has NO bash (no Git Bash). Claude Code on Windows runs its shell commands through Git Bash
when it finds one, and this installer doesn't provide one. On a Windows 11 PC with no bash at all (2026-12-07, Claude Code
2.1.337), `claude --version` and `claude doctor` work and doctor finds no installation issues; whether Claude's shell
commands and the template's bash tools run without it is untested (that needs a signed-in session). The script says so
again before it opens Claude.

Safe to run again: every step checks first and skips what's done. It never asks for, reads or stores a password or a
token. An existing folder that this installer didn't make is never overwritten.

To remove what it added, paste the second command below (the same as the first, ending in -Undo). It takes out of your
user PATH the entries it added (that includes the .local\bin one for Claude Code), and removes each of the three tool
folders (git, gh, bw) it made ONLY if they hold nothing but the files it unpacked: a folder with anything else in it is
left whole and named. It also takes out the git sign-in lines that run its gh, and its download folders in your temp
folder (only those holding nothing but its own download). It does not remove Claude Code, your repo, your sign-ins or your
other git settings. Add -DryRun after -Undo to look first.

The one command, pasted into PowerShell (a normal window, not as administrator). It downloads into a NEW
random folder and runs the script only if that download worked in this run; it never runs a file
that was already on the disk. It is written to work in Windows PowerShell 5.1 as well as 7.
  $d = Join-Path $env:TEMP ("aios-" + [guid]::NewGuid().ToString('N')); try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12; New-Item -ItemType Directory -Path $d -ErrorAction Stop | Out-Null; $f = Join-Path $d 'bootstrap.ps1'; Invoke-RestMethod -Uri 'https://raw.githubusercontent.com/Built-Simple/ai-os/main/bootstrap.ps1' -OutFile $f -ErrorAction Stop; & powershell -NoProfile -ExecutionPolicy Bypass -File $f } catch { Write-Host "Could not download the installer, so nothing was run: $($_.Exception.Message)" }

The same, to take it back out (-Undo):
  $d = Join-Path $env:TEMP ("aios-" + [guid]::NewGuid().ToString('N')); try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12; New-Item -ItemType Directory -Path $d -ErrorAction Stop | Out-Null; $f = Join-Path $d 'bootstrap.ps1'; Invoke-RestMethod -Uri 'https://raw.githubusercontent.com/Built-Simple/ai-os/main/bootstrap.ps1' -OutFile $f -ErrorAction Stop; & powershell -NoProfile -ExecutionPolicy Bypass -File $f -Undo } catch { Write-Host "Could not download the installer, so nothing was run: $($_.Exception.Message)" }

Docs: GETTING-STARTED.md in Built-Simple/ai-os (the Windows box says what is tested and what isn't).
#>
[CmdletBinding()]
param(
  [switch]$DryRun,
  [switch]$NoLaunch,
  [switch]$InstallOnly,
  [switch]$Undo
)

Set-StrictMode -Version 2
# 'Continue', not 'Stop': Windows PowerShell 5.1 turns any line a program prints to stderr into a
# stopping error when 'Stop' is set. Every program's exit code is checked by hand instead, and the
# cmdlets that must stop pass -ErrorAction Stop.
$ErrorActionPreference = 'Continue'

$script:Version     = '0.4.0'
function Get-Setting([string]$Name, [string]$Default) {
  $v = [Environment]::GetEnvironmentVariable($Name)
  if ([string]::IsNullOrEmpty($v)) { return $Default } else { return $v }
}
# Fixed on purpose: no environment variable can change the template or the first prompt.
$script:Template    = 'Built-Simple/ai-os'
$script:TemplateMarkers = @('templates/CLAUDE.md', 'setup/intake.md')   # files the template really has (CLAUDE.md sits in templates/, checked 2026-12-04)
$script:RepoName    = Get-Setting 'AIOS_REPO_NAME' 'my-ai-os'
$script:MinRamMB    = [int](Get-Setting 'AIOS_MIN_RAM_MB' '3500')
$script:MinDiskMB   = [int](Get-Setting 'AIOS_MIN_DISK_MB' '2048')
$script:BwServer    = Get-Setting 'AIOS_BW_SERVER' ''
$script:FirstPrompt = 'If my rules files are already filled in, say hi and show me my to-do list. Otherwise read setup/intake.md, interview me, then fill in my rules files.'
$script:UserHome    = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
$script:LocalBin    = Join-Path (Join-Path $script:UserHome '.local') 'bin'
$script:RepoDir     = Join-Path $script:UserHome $script:RepoName
$script:CurrentStep = 'starting'

$ClaudeInstallerUrl = 'https://claude.ai/install.ps1'

# Where the tools go, and the only things this installer adds to the user PATH. Fixed on purpose.
$script:LocalAppData = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path (Join-Path $script:UserHome 'AppData') 'Local' }
$script:ToolsDir     = Join-Path (Join-Path $script:LocalAppData 'Programs') 'AIOS'
$script:MarkerName   = '.aios-installed'    # first line: aios-bootstrap-tool=<name>; a folder without it is not ours
$script:ManifestName = 'manifest.txt'       # what this installer added, one line each: dir<TAB>name, path<TAB>entry
$script:MaxPathChars = 32767    # Windows' limit for one environment variable
$script:MaxUnpackBytes = 1GB     # a tool zip that would unpack to more than this is refused
$script:MaxUnpackEntries = 20000
$script:ConfirmedGitHub = ''
$script:UnpinnedOk = $false     # the person has typed yes to running the vendors' unpinned installers

# Official zips, pinned on 2026-11-28 from the vendors' own release pages (the SHA-256 is the vendor's published one):
#  Git for Windows 2.56.1 (tag v2.56.1.windows.1): the MinGit zips, hashes from the release page.
#  GitHub CLI 2.106.0: hashes from the release's gh_2.106.0_checksums.txt (they match the release page).
#  Bitwarden CLI 2026.11.1 (tag cli-v2026.11.1): the digest shown on the release page; no separate checksum file was
#  read and no Windows arm64 zip is published (arm64 keeps the Node.js route below).
# A value that is not 64 hex digits (for example UNKNOWN) stops that tool before it is downloaded. Never guess one.
# Folder names are arrays so the layout is the same on any system the tests run on.
$script:Tools = [ordered]@{
  git = @{
    Label = 'Git (MinGit)'; Cmd = 'git'; Version = '2.56.1'; ExeRel = @('cmd', 'git.exe'); PathRel = @('cmd')
    Assets = @{
      AMD64 = @{ Url = 'https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.1/MinGit-2.56.1-64-bit.zip'
                 Sha256 = '4a92850b6e917da4fd010669b614b55dccf5b0ec333a534cc4be4700dfefdafd' }
      ARM64 = @{ Url = 'https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.1/MinGit-2.56.1-arm64.zip'
                 Sha256 = '96571e442e90523a90e5fd8661b4c4e43bc192910f3c6db938816e6955b4cc8c' }
    }
  }
  gh = @{
    Label = "GitHub's tool (gh)"; Cmd = 'gh'; Version = '2.106.0'; ExeRel = @('bin', 'gh.exe'); PathRel = @('bin')
    Assets = @{
      AMD64 = @{ Url = 'https://github.com/cli/cli/releases/download/v2.106.0/gh_2.106.0_windows_amd64.zip'
                 Sha256 = 'd406f442ca0baa3d3e9c695e9cded1aa48e67dad3294b8947e5ab84f980b4844' }
      ARM64 = @{ Url = 'https://github.com/cli/cli/releases/download/v2.106.0/gh_2.106.0_windows_arm64.zip'
                 Sha256 = '6099b15d88eb96b7955050e84bd002432f9572857402d7f342c87cfaeaa83082' }
    }
  }
  bw = @{
    Label = "Bitwarden's tool (bw)"; Cmd = 'bw'; Version = '2026.11.1'; ExeRel = @('bw.exe'); PathRel = @()
    Assets = @{
      AMD64 = @{ Url = 'https://github.com/bitwarden/clients/releases/download/cli-v2026.11.1/bw-bit-windows-2026.11.1.zip'
                 Sha256 = '23a3e34fdd11ec30ad0f5c9f3f89275f26567c64b2cbf7bb9b3d059805afedd4' }
    }
  }
}

# ---------------------------------------------------------------- output

class AiosStop : System.Exception { AiosStop([string]$m) : base($m) {} }

function Write-StepHeader([string]$t) { $script:CurrentStep = $t; Write-Host ''; Write-Host "==> $t" -ForegroundColor Cyan }
function Write-Ok([string]$t)   { Write-Host "  ok  $t" -ForegroundColor Green }
function Write-Skip([string]$t) { Write-Ok "$t (already done)" }
function Write-Note([string]$t) { Write-Host "      $t" }
function Write-Warn([string]$t) { Write-Host "  !   $t" -ForegroundColor Yellow }

# Stop with what went wrong and what to do, in plain words.
# -NoRerun: a stop that pasting the command again cannot change (this computer, or the installer itself, has to change).
function Stop-Aios([string]$What, [string]$ToDo = '', [switch]$NoRerun) {
  Write-Host ''
  Write-Host "Stopped: $What" -ForegroundColor Red
  if ($ToDo) { Write-Host "What to do: $ToDo" }
  Write-Host ''
  if ($NoRerun) { Write-Host 'Pasting the same command again will not change this; what is said above has to change first. What was already installed is kept.' }
  else { Write-Host 'What was already installed is kept. Once the problem above is fixed, paste the same command again and it skips what is done.' }
  throw [AiosStop]::new($What)
}

function Test-Command([string]$Name) { return [bool](Get-Command $Name -ErrorAction SilentlyContinue) }

# Run gh and return its exit code and trimmed text (stderr dropped).
function Invoke-Gh([string[]]$GhArgs) {
  $out = & gh @GhArgs 2>$null
  $code = $LASTEXITCODE
  return [pscustomobject]@{ Code = $code; Text = ((@($out) -join "`n").Trim()) }
}

# A repo name can't start with a dash or hold '..' (it must never be read as a flag or a path). It also can't be
# longer than GitHub's 100, end in a dot or in .git (Windows and GitHub rewrite those), or be a Windows device name
# (CON, PRN, AUX, NUL, COM1-9, LPT1-9, with or without an extension).
function Test-RepoName([string]$Name) {
  if (-not ("$Name" -cmatch '\A[A-Za-z0-9][A-Za-z0-9._-]*\z')) { return $false }
  if ($Name.Contains('..') -or $Name.Length -gt 100 -or $Name.EndsWith('.')) { return $false }
  if ($Name.EndsWith('.git', [StringComparison]::OrdinalIgnoreCase)) { return $false }
  if ($Name -cmatch '(?i)\A(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(\.|\z)') { return $false }
  return $true
}
function Assert-RepoName {
  if (-not (Test-RepoName $script:RepoName)) {
    Stop-Aios "The repo name (AIOS_REPO_NAME) isn't allowed. It must start with a letter or number, use only letters, numbers, dots, dashes and underscores, be 100 characters or fewer, not end in a dot or in .git, have no '..' in it and not be a Windows device name such as CON, NUL, AUX, COM1 or LPT1." 'Leave AIOS_REPO_NAME unset (the name is then my-ai-os) or pick a simple name, then paste the command again.'
  }
}

# Programs like Claude's installer write UTF-8. Windows PowerShell 5.1 reads a piped program's
# output with the console's old code page, which prints garbage. Returns the old setting, to put back at the end.
function Set-Utf8Output {
  try { $old = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false; return $old }
  catch { return $null }   # no console: nothing to set
}

# Run a program that changes something; in -DryRun, only say what it would be.
function Invoke-Change([string]$Exe, [string[]]$ArgList = @()) {
  if ($DryRun) { Write-Note "[dry run] would run: $Exe $($ArgList -join ' ')"; return 0 }
  & $Exe @ArgList | Out-Host
  return $LASTEXITCODE
}

function Save-Download([string]$Url, [string]$OutFile, [string]$What) {
  if ($DryRun) { Write-Note "[dry run] would download $What from $Url"; return }
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    # The progress bar makes Windows PowerShell 5.1 download many times slower (a 140 MB file takes minutes).
    $oldProgress = $ProgressPreference; $ProgressPreference = 'SilentlyContinue'
    try { Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing -ErrorAction Stop }
    finally { $ProgressPreference = $oldProgress }
  } catch {
    Stop-Aios "Couldn't download $What from $Url." 'Check that this computer is online (open any web page), then paste the command again. A work network may block this site.'
  }
}

function New-TempDir {
  $d = Join-Path ([IO.Path]::GetTempPath()) ("aios-bootstrap-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
  if (-not $DryRun) { New-Item -ItemType Directory -Path $d -Force | Out-Null }   # a dry run makes nothing
  return $d
}

# Pick up programs installed a moment ago, without opening a new window.
function Update-SessionPath {
  $m = [Environment]::GetEnvironmentVariable('Path', 'Machine')
  $u = [Environment]::GetEnvironmentVariable('Path', 'User')
  $parts = @($m, $u, $script:LocalBin) + @($script:Tools.Keys | ForEach-Object { Get-ToolPathDir $_ } | Where-Object { Test-Path -LiteralPath $_ -PathType Container })
  # Added to the END of this window's PATH, never replacing it: an entry the person put there in this window stays.
  $have = @("$env:Path" -split ';' | Where-Object { $_ } | ForEach-Object { $_.TrimEnd('\') })
  $add = @()
  foreach ($e in @(($parts | Where-Object { $_ }) -join ';' -split ';' | Where-Object { $_ })) {
    $k = $e.TrimEnd('\')
    if (-not ($have | Where-Object { $_ -ieq $k })) { $add += $e; $have += $k }
  }
  if ($add.Count -gt 0) { $env:Path = ((@("$env:Path".TrimEnd(';')) + $add) | Where-Object { $_ }) -join ';' }
}

function Join-PathParts([string]$Base, [string[]]$Parts) {
  $p = $Base
  foreach ($x in @($Parts)) { $p = Join-Path $p $x }
  return $p
}
function Get-ToolPathDir([string]$Key) { return (Join-PathParts (Join-Path $script:ToolsDir $Key) $script:Tools[$Key]['PathRel']) }
function Get-ToolExe([string]$Key, [string]$Root) { return (Join-PathParts $Root $script:Tools[$Key]['ExeRel']) }

# ---- the user PATH, read and written raw: %VARIABLES% in it are never expanded, and its registry type is kept

# Pure text helpers (they never touch the registry and never expand anything).
function Test-PathHas([string]$Path, [string]$Dir) {
  foreach ($e in @("$Path" -split ';')) { if ($e -and ($e.TrimEnd('\') -ieq $Dir.TrimEnd('\'))) { return $true } }
  return $false
}
function Add-ToPathText([string]$Path, [string]$Dir) {
  if (Test-PathHas $Path $Dir) { return $Path }
  if ([string]::IsNullOrEmpty("$Path")) { return $Dir }
  return ("$Path".TrimEnd(';') + ';' + $Dir)
}
function Remove-FromPathText([string]$Path, [string]$Dir) {
  # Only entries equal to $Dir go; every other entry, empty ones in the middle (';;') included, stays as it was.
  # (Add-ToPathText drops a trailing ';' when it adds, so one the person had there is not given back.)
  $keep = @("$Path" -split ';' | Where-Object { -not ($_ -and ($_.TrimEnd('\') -ieq $Dir.TrimEnd('\'))) })
  return ($keep -join ';')
}

function Test-IsWindows { return ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) }

# The raw user PATH text and its registry type ('ExpandString' = REG_EXPAND_SZ, 'String' = REG_SZ).
function Get-UserPathRaw {
  if (-not (Test-IsWindows)) { Stop-Aios 'This installer is for Windows.' 'Run it in Windows PowerShell, or use bootstrap.sh on Mac and Linux.' -NoRerun }
  $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $false)
  if ($null -eq $k) { return [pscustomobject]@{ Value = ''; Kind = 'ExpandString' } }
  try {
    $v = [string]$k.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    $kind = 'ExpandString'
    try { $kind = [string]$k.GetValueKind('Path') } catch { $kind = 'ExpandString' }
    if ($kind -ne 'String') { $kind = 'ExpandString' }
    return [pscustomobject]@{ Value = $v; Kind = $kind }
  } finally { $k.Close() }
}

function Set-UserPathRaw([string]$Value, [string]$Kind) {
  if (-not (Test-IsWindows)) { Stop-Aios 'This installer is for Windows.' 'Run it in Windows PowerShell, or use bootstrap.sh on Mac and Linux.' -NoRerun }
  $k = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
  try {
    $type = if ($Kind -eq 'String') { [Microsoft.Win32.RegistryValueKind]::String } else { [Microsoft.Win32.RegistryValueKind]::ExpandString }
    $k.SetValue('Path', $Value, $type)
  } finally { $k.Close() }
  Send-EnvironmentChange
}

# Tell Windows the environment changed so new windows see it. Best effort; a new PowerShell window works either way.
function Send-EnvironmentChange {
  try {
    $sig = '[DllImport("user32.dll", SetLastError=true, CharSet=CharSet.Auto)] public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);'
    $t = Add-Type -MemberDefinition $sig -Name 'AiosNative' -Namespace 'Aios' -PassThru -ErrorAction Stop
    $r = [UIntPtr]::Zero
    [void]$t::SendMessageTimeout([IntPtr]0xffff, 0x001A, [UIntPtr]::Zero, 'Environment', 2, 5000, [ref]$r)
  } catch { }
}

# Write down what this installer added, so -Undo removes only that.
function Add-Manifest([string]$Kind, [string]$Value) {
  if ($DryRun) { return }
  New-Item -ItemType Directory -Path $script:ToolsDir -Force | Out-Null
  $mf = Join-Path $script:ToolsDir $script:ManifestName
  $line = "$Kind`t$Value"
  $have = @()
  if (Test-Path -LiteralPath $mf -PathType Leaf) { $have = @(Get-Content -LiteralPath $mf) }
  if ($have -notcontains $line) { Add-Content -LiteralPath $mf -Value $line -Encoding ASCII }
}

function Add-UserPath([string]$Dir) {
  if (-not $DryRun) { New-Item -ItemType Directory -Path $Dir -Force | Out-Null }
  $cur = Get-UserPathRaw
  if (-not (Test-PathHas $cur.Value $Dir)) {
    if ($DryRun) { Write-Note "[dry run] would add $Dir to your PATH" }
    else {
      # Written down BEFORE the change (only because it wasn't there), so -Undo never misses it and never removes one that was already there.
      # Known limit (not tested): if Set-UserPathRaw then fails, the line stays, and a later -Undo would take out an identical entry the person added themselves.
      $newText = Add-ToPathText $cur.Value $Dir
      if ($newText.Length -gt $script:MaxPathChars) {
        Stop-Aios "Your user PATH would be $($newText.Length) characters long with $Dir added, and Windows keeps at most $($script:MaxPathChars). I changed nothing in it." 'Take entries you no longer use out of your PATH (Start menu > "Edit environment variables for your account"), then paste the command again.'
      }
      Add-Manifest 'path' $Dir
      Set-UserPathRaw $newText $cur.Kind
    }
  }
  if (-not (("$env:Path" -split ';') -contains $Dir)) { $env:Path = "$Dir;$env:Path" }
}

# ---------------------------------------------------------------- checks

function Test-Machine {
  Write-StepHeader 'Checking this computer'
  $build = [Environment]::OSVersion.Version.Build
  if ($build -lt 17763) {
    Stop-Aios "This is an older Windows (build $build). Claude Code needs Windows 10 version 1809 or newer." 'Update Windows (Settings > Windows Update), then paste the command again.' -NoRerun
  }
  Write-Ok "Windows build $build ($env:PROCESSOR_ARCHITECTURE)"

  $memMB = [int]((Get-CimInstance Win32_ComputerSystem -ErrorAction Stop).TotalPhysicalMemory / 1MB)
  if ($memMB -lt $script:MinRamMB) {
    Stop-Aios ("This computer has about {0} GB of memory. Claude Code needs about 4 GB to run." -f [math]::Round($memMB / 1024)) 'Use a computer with 4 GB of memory or more.' -NoRerun
  }
  Write-Ok ("memory: about {0} GB" -f [math]::Round($memMB / 1024))

  $drive = (Get-Item $script:UserHome).PSDrive
  $freeMB = [int]($drive.Free / 1MB)
  if ($freeMB -lt $script:MinDiskMB) {
    Stop-Aios "There's only about $freeMB MB of free disk space. The programs need about 2 GB." 'Free up some space (empty the Recycle Bin, delete big downloads), then paste the command again.'
  }
  Write-Ok ("free disk: about {0} GB" -f [math]::Round($freeMB / 1024))

  $online = $false
  try { Invoke-WebRequest -Uri 'https://github.com' -Method Head -UseBasicParsing -TimeoutSec 20 -ErrorAction Stop | Out-Null; $online = $true }
  catch { if ($_.Exception.PSObject.Properties['Response'] -and $_.Exception.Response) { $online = $true } }
  if (-not $online) { Stop-Aios "This computer can't reach github.com." "Check that it's online (open any web page). A work network may block GitHub." }
  Write-Ok 'online'
}

# ---------------------------------------------------------------- installs (no administrator, no installer program)

# 'AMD64' or 'ARM64' (the real machine, even from a 32-bit PowerShell); anything else is not supported.
function Get-Arch {
  $a = $env:PROCESSOR_ARCHITEW6432
  if (-not $a) { $a = $env:PROCESSOR_ARCHITECTURE }
  if (-not $a) {
    try { $a = ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture).ToString() } catch { $a = '' }
  }
  switch -Regex ("$a") { '\A(AMD64|X64)\z' { return 'AMD64' } '\AARM64\z' { return 'ARM64' } }
  Stop-Aios "This computer's processor type ($a) isn't one this installer has downloads for." 'It needs 64-bit Windows on Intel/AMD or ARM.' -NoRerun
}

function Test-Sha256Text([string]$Text) { return ("$Text" -cmatch '\A[0-9a-f]{64}\z') }
function Get-FileSha256([string]$Path) { return ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()) }

# Stops unless the file's SHA-256 is exactly the pinned one. Nothing has been unpacked yet when this runs.
function Assert-FileHash([string]$File, [string]$Expected, [string]$What) {
  if (-not (Test-Sha256Text $Expected)) {
    Stop-Aios "I have no checked fingerprint (SHA-256) for $What, so I won't install it." 'Nothing was installed. This installer needs an update; tell whoever helps you.' -NoRerun
  }
  $got = Get-FileSha256 $File
  if ($got -cne $Expected) {
    Stop-Aios "The download of $What doesn't match the fingerprint the publisher posted, so I did not unpack or install it." 'Nothing was installed. Paste the command again; if it repeats, tell whoever helps you (a network may be changing the file).'
  }
}

# True for a zip entry name that stays inside the folder it's unpacked to and that Windows keeps as written: not empty,
# not absolute, no ':' (drive letters, streams), no '..', no part that ends in a dot or a space (Windows drops those and
# the file lands under another name), no device name (CON, NUL, COM1 ... with or without an extension, and with
# spaces before the dot: 'con .txt').
function Test-ZipEntryName([string]$Name) {
  if ([string]::IsNullOrEmpty($Name)) { return $false }
  if ($Name.Contains([string][char]0)) { return $false }
  if ($Name.StartsWith('/') -or $Name.StartsWith('\')) { return $false }
  if ($Name.Contains(':')) { return $false }
  foreach ($c in $Name.ToCharArray()) { if ([int]$c -lt 32) { return $false } }
  $parts = @($Name -split '[\\/]')
  for ($i = 0; $i -lt $parts.Count; $i++) {
    $p = $parts[$i]
    if ($p -eq '' -and $i -eq $parts.Count - 1) { continue }   # a trailing slash marks a folder entry
    if ($p -eq '' -or $p -eq '.' -or $p -eq '..') { return $false }
    if ($p.EndsWith('.') -or $p.EndsWith(' ')) { return $false }
    if ($p -cmatch '(?i)\A(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9\u00B9\u00B2\u00B3]|LPT[0-9\u00B9\u00B2\u00B3]) *(\.|\z)') { return $false }
  }
  return $true
}

# Opens the zip once and holds it: nobody else can write to it while it is open. Returns the exact bytes that were read.
# The SHA-256 is taken from these bytes and the unpack reads these same bytes, so a file swapped afterwards changes nothing.
function Read-ZipBytes([string]$Zip) {
  $fs = [IO.File]::Open($Zip, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
  try {
    $ms = New-Object IO.MemoryStream
    try { $fs.CopyTo($ms); return , $ms.ToArray() } finally { $ms.Dispose() }
  } finally { $fs.Dispose() }
}
function Get-BytesSha256([byte[]]$Bytes) {
  $h = [Security.Cryptography.SHA256]::Create()
  try { return (([BitConverter]::ToString($h.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()) } finally { $h.Dispose() }
}

# Unpack zip BYTES into an EMPTY NEW folder. Every entry name is checked first (nothing is written if any is bad), and each
# file's final path must lie inside that folder. No file is ever overwritten.
function Expand-ZipBytes([byte[]]$Bytes, [string]$Dest) {
  $z = $null; $src = $null
  try {
    Add-Type -AssemblyName System.IO.Compression -ErrorAction SilentlyContinue
    Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue
    $src = New-Object IO.MemoryStream (, $Bytes)
    $z = New-Object IO.Compression.ZipArchive ($src, [IO.Compression.ZipArchiveMode]::Read)
    foreach ($e in $z.Entries) {
      if (-not (Test-ZipEntryName $e.FullName)) {
        Stop-Aios "The download holds a file name that isn't safe to unpack ('$($e.FullName)'), so I did not unpack it." 'Nothing was installed. Tell whoever helps you.' -NoRerun
      }
    }
    # Size ceiling: the sizes the zip says, added up front, and again by what is really written (a zip can lie about its sizes).
    if ($z.Entries.Count -gt $script:MaxUnpackEntries) {
      Stop-Aios "The download holds $($z.Entries.Count) files, more than the $($script:MaxUnpackEntries) I will unpack, so I did not unpack it." 'Nothing was installed. Tell whoever helps you.' -NoRerun
    }
    $declared = [long]0
    foreach ($e in $z.Entries) { $declared += [long]$e.Length }
    if ($declared -gt $script:MaxUnpackBytes) {
      Stop-Aios "The download would unpack to $([math]::Round($declared / 1MB)) MB, more than the $([math]::Round($script:MaxUnpackBytes / 1MB)) MB I will unpack, so I did not unpack it." 'Nothing was installed. Tell whoever helps you.' -NoRerun
    }
    $written = [long]0
    $buf = New-Object byte[] 81920
    $root = [IO.Path]::GetFullPath($Dest).TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
    $cmp = if (Test-IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
    foreach ($e in $z.Entries) {
      $isDir = ($e.FullName.EndsWith('/') -or $e.FullName.EndsWith('\'))
      $rel = $e.FullName.Replace('\', '/').TrimEnd('/')
      $target = [IO.Path]::GetFullPath((Join-Path $Dest $rel))
      if (-not ($target.StartsWith($root, $cmp))) {
        Stop-Aios "The download holds a file that would land outside its folder ('$($e.FullName)'), so I did not unpack it." 'Nothing was installed. Tell whoever helps you.' -NoRerun
      }
      if ($isDir) { New-Item -ItemType Directory -Path $target -Force | Out-Null; continue }
      New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
      $in = $e.Open()
      try {
        $out = [IO.File]::Open($target, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try {
          while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
            $written += $n
            if ($written -gt $script:MaxUnpackBytes) {
              Stop-Aios "The download unpacked to more than the $([math]::Round($script:MaxUnpackBytes / 1MB)) MB I allow, so I stopped." 'Nothing was installed. Tell whoever helps you.' -NoRerun
            }
            $out.Write($buf, 0, $n)
          }
        } finally { $out.Dispose() }
      } finally { $in.Dispose() }
    }
  } catch [AiosStop] { throw }
  catch { Stop-Aios "The download couldn't be unpacked ($($_.Exception.Message))." 'Nothing was installed. Paste the command again.' }
  finally { if ($z) { $z.Dispose() }; if ($src) { $src.Dispose() } }
}

# Unpack a zip file: reads it once, then unpacks those bytes (see Expand-ZipBytes).
function Expand-ZipSafely([string]$Zip, [string]$Dest) { Expand-ZipBytes (Read-ZipBytes $Zip) $Dest }

# Reads the zip once, stops unless those exact bytes have the pinned SHA-256, and returns them for unpacking.
function Get-VerifiedZipBytes([string]$File, [string]$Expected, [string]$What) {
  if (-not (Test-Sha256Text $Expected)) {
    Stop-Aios "I have no checked fingerprint (SHA-256) for $What, so I won't install it." 'Nothing was installed. This installer needs an update; tell whoever helps you.' -NoRerun
  }
  $bytes = Read-ZipBytes $File
  if ((Get-BytesSha256 $bytes) -cne $Expected) {
    Stop-Aios "The download of $What doesn't match the fingerprint the publisher posted, so I did not unpack or install it." 'Nothing was installed. Paste the command again; if it repeats, tell whoever helps you (a network may be changing the file).'
  }
  return , $bytes
}

# True if anything is at this path, including a link that points nowhere (Test-Path says false for those).
function Test-AnythingAt([string]$Path) {
  if ([IO.Directory]::Exists($Path) -or [IO.File]::Exists($Path)) { return $true }
  try { [void][IO.File]::GetAttributes($Path); return $true } catch { return $false }
}
function Test-IsLink([string]$Path) {
  try { return (([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) } catch { return $false }
}

# A name as it is written in the marker file: plain ASCII only. Anything else (and '%') becomes %XX per UTF-8 byte, so a name
# that is not ASCII survives the ASCII marker and is compared the same way when -Undo looks at the folder.
function ConvertTo-MarkerName([string]$Name) {
  $sb = New-Object Text.StringBuilder
  foreach ($b in [Text.Encoding]::UTF8.GetBytes($Name)) {
    if ($b -ge 33 -and $b -le 126 -and $b -ne 37) { [void]$sb.Append([char]$b) }
    elseif ($b -eq 32) { [void]$sb.Append(' ') }
    else { [void]$sb.Append('%' + $b.ToString('X2')) }
  }
  return $sb.ToString()
}
# Every file and folder under $Dir (links not followed), one marker line each: file=<relative name> or dir=<relative name>.
# $SkipTop names the one top-level file that is left out (the marker itself).
function Get-TreeLines([string]$Dir, [string]$SkipTop = '') {
  $root = [IO.Path]::GetFullPath($Dir).TrimEnd('\', '/')
  $lines = @()
  foreach ($i in @(Get-ChildItem -LiteralPath $Dir -Recurse -Force -ErrorAction Stop)) {
    $rel = $i.FullName.Substring($root.Length).TrimStart('\', '/').Replace('\', '/')
    if ($SkipTop -and $rel -ceq $SkipTop) { continue }
    $kind = if ($i.PSIsContainer) { 'dir' } else { 'file' }
    $lines += ($kind + '=' + (ConvertTo-MarkerName $rel))
  }
  return $lines
}
# The lines of the marker that list what was unpacked (empty for a marker from before the list existed).
function Get-MarkerList([string]$Dir) {
  $m = Join-Path $Dir $script:MarkerName
  return @(Get-Content -LiteralPath $m -ErrorAction Stop | Where-Object { "$_" -cmatch '\A(file|dir)=' })
}

function Test-OursFolder([string]$Dir, [string]$Key) {
  $m = Join-Path $Dir $script:MarkerName
  if (-not (Test-Path -LiteralPath $m -PathType Leaf)) { return $false }
  $first = @(Get-Content -LiteralPath $m -TotalCount 1)
  return ($first.Count -eq 1 -and "$($first[0])" -ceq "aios-bootstrap-tool=$Key")
}

# One tool: skip if it already works; otherwise download, check the SHA-256, unpack to a NEW folder, move it into place,
# add it to the user PATH. A folder at the final place that this installer didn't make is never touched.
function Install-ToolZip([string]$Key) {
  $t = $script:Tools[$Key]
  if (Test-Command $t['Cmd']) { Write-Skip $t['Cmd']; return }
  $arch = Get-Arch
  $a = $t['Assets'][$arch]
  if ($null -eq $a) { Stop-Aios "There's no download of $($t['Label']) for this kind of computer ($arch)." '' -NoRerun }
  $dest = Join-Path $script:ToolsDir $Key
  $pathDir = Get-ToolPathDir $Key
  if (Test-AnythingAt $dest) {
    if (-not (Test-IsLink $dest) -and (Test-OursFolder $dest $Key) -and (Test-Path -LiteralPath (Get-ToolExe $Key $dest) -PathType Leaf)) {
      Add-UserPath $pathDir
      Write-Skip "$($t['Cmd']) (installed earlier by this installer, in $dest)"
      return
    }
    Stop-Aios "There's already a folder at $dest that this installer didn't make, so I won't touch it." "Rename or move that folder (nothing in it is touched), then paste the command again."
  }
  if (-not (Test-Sha256Text $a['Sha256'])) {
    Stop-Aios "I have no checked fingerprint (SHA-256) for $($t['Label']), so I left it out and won't install it." 'Nothing was installed. This installer needs an update; tell whoever helps you.' -NoRerun
  }
  if ($DryRun) {
    Write-Note "[dry run] would download $($t['Label']) $($t['Version']) from $($a['Url'])"
    Write-Note "[dry run] would check its SHA-256 ($($a['Sha256'])), unpack it to a new folder and move it to $dest, then add $pathDir to your PATH"
    return
  }
  $d = New-TempDir
  $stage = Join-Path $script:ToolsDir ('.new-' + [guid]::NewGuid().ToString('N').Substring(0, 12))
  try {
    Save-Download $a['Url'] (Join-Path $d "$Key.zip") $t['Label']
    $bytes = Get-VerifiedZipBytes (Join-Path $d "$Key.zip") $a['Sha256'] $t['Label']   # the unpack uses these same bytes
    New-Item -ItemType Directory -Path $stage -Force -ErrorAction Stop | Out-Null
    Expand-ZipBytes $bytes $stage
    if (-not (Test-Path -LiteralPath (Get-ToolExe $Key $stage) -PathType Leaf)) {
      Stop-Aios "The download of $($t['Label']) didn't contain $($t['ExeRel'][-1]) where expected." 'Nothing was installed. Paste the command again; if it repeats, the publisher changed its download and this installer needs an update.'
    }
    # The marker also lists every file and folder that was unpacked, so -Undo can tell the person's own files from these.
    $listed = @(Get-TreeLines $stage)
    Set-Content -LiteralPath (Join-Path $stage $script:MarkerName) -Value (@("aios-bootstrap-tool=$Key", "version=$($t['Version'])", "sha256=$($a['Sha256'])") + $listed) -Encoding ASCII -ErrorAction Stop
    # Written down BEFORE the move, so a stop in between still leaves -Undo something to check (it only removes a folder with our marker).
    if (Test-AnythingAt $dest) { Stop-Aios "Something appeared at $dest while I was working, so I won't touch it." 'Paste the command again.' }
    Add-Manifest 'dir' $Key
    # Directory.Move fails if the destination exists (Move-Item would put the stage folder INSIDE an existing one).
    try { [IO.Directory]::Move($stage, $dest) }
    catch { Stop-Aios "I couldn't move the new folder into place at $dest ($($_.Exception.Message))." 'Nothing was installed there. Paste the command again.' }
    if ((Test-IsLink $dest) -or -not (Test-OursFolder $dest $Key) -or -not (Test-Path -LiteralPath (Get-ToolExe $Key $dest) -PathType Leaf)) {
      Stop-Aios "The folder at $dest isn't what I just unpacked, so I stopped before adding it to your PATH." 'Nothing was added to your PATH. Tell whoever helps you.'
    }
  } finally {
    Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
  }
  Add-UserPath $pathDir
  Update-SessionPath
  Write-Ok "$($t['Cmd']) $($t['Version']) (in $dest)"
}

# Two things can't be checked against a fingerprint: Anthropic's own Claude Code installer (a script it serves from its
# site) and, on ARM Windows only, Bitwarden's npm package. Nothing of that kind runs until the person types yes.
function Confirm-Unpinned([string]$What) {
  if ($script:UnpinnedOk) { return }
  if ($DryRun) { Write-Note "[dry run] would ask you to type yes before running $What"; return }
  Write-Host ''
  Write-Host "  Next I run $What." -ForegroundColor Cyan
  Write-Host '  The vendor publishes no fingerprint for it, so unlike the Git, GitHub and Bitwarden zips it is NOT checked: you are trusting the vendor and TLS.'
  Write-Host '  Everything runs as you, with no administrator prompt. To go on, type yes. Anything else stops here.'
  $typed = (Read-Typed 'Type yes to continue').Trim()
  if ($typed -ine 'yes') {
    Stop-Aios "You didn't type yes, so I did not run $What." 'Paste the command again when you are ready. The checked tools already installed are kept.'
  }
  $script:UnpinnedOk = $true
}

function Install-GitAndGh {
  Write-StepHeader "Installing Git and GitHub's tool"
  Update-SessionPath
  Write-Note 'From the publishers'' own zip files, checked against their posted fingerprints, into your own folder. No administrator prompt.'
  Write-Note 'This Git is MinGit: it has no bash (no Git Bash). See the note before Claude opens.'
  Install-ToolZip 'git'
  Install-ToolZip 'gh'
  Update-SessionPath
}

function Install-Bitwarden {
  Write-StepHeader "Installing Bitwarden's tool"
  Update-SessionPath
  if (Test-Command 'bw') { Write-Skip 'bw'; return }
  if ((Get-Arch) -eq 'ARM64') {
    $nodeMajor = 0
    if (Test-Command 'node') {
      # No quotes inside the argument: Windows PowerShell 5.1 drops them when it starts a program.
      $nv = "$(& node --version 2>$null)".Trim()
      if ($nv -cmatch '\Av([0-9]+)\.') { $nodeMajor = [int]$Matches[1] }
    }
    if ($nodeMajor -lt 22) {
      Stop-Aios "Bitwarden doesn't make a ready-to-run tool for ARM Windows, and Node.js 22+ isn't installed to get it another way." 'Install Node.js 22 or newer from nodejs.org, then paste the command again.'
    }
    Confirm-Unpinned "npm install -g @bitwarden/cli (Bitwarden's package, which can run its own install scripts; ARM Windows only)"
    if ((Invoke-Change 'npm' @('install', '-g', '@bitwarden/cli')) -ne 0) { Stop-Aios "Installing Bitwarden's tool with npm didn't finish." 'Paste the command again.' }
    if ($DryRun) { return }   # nothing was installed, so no 'ok'
    Write-Ok 'bw'; return
  }
  Install-ToolZip 'bw'
}

function Install-Claude {
  Write-StepHeader 'Installing Claude Code'
  Add-UserPath $script:LocalBin
  if ((Test-Command 'claude') -or (Test-Path (Join-Path $script:LocalBin 'claude.exe'))) { Write-Skip 'Claude Code'; if (-not $DryRun) { Write-NewWindowNote }; return }
  Confirm-Unpinned "Anthropic's Claude Code installer, downloaded from $ClaudeInstallerUrl and run with -ExecutionPolicy Bypass"
  $d = New-TempDir
  try {
    $f = Join-Path $d 'claude-install.ps1'
    Save-Download $ClaudeInstallerUrl $f "Claude Code's installer"
    # Claude's own installer, as Anthropic publishes it, run from the downloaded file (no admin needed).
    $shell = if (Test-Command 'powershell') { 'powershell' } else { 'pwsh' }
    if ((Invoke-Change $shell @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $f)) -ne 0) {
      Stop-Aios "Claude Code's installer didn't finish." "Paste the command again. If it fails twice, run 'claude doctor' and send its lines to whoever helps you."
    }
  } finally { if (-not $DryRun) { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction SilentlyContinue } }
  Update-SessionPath
  if (-not $DryRun -and -not ((Test-Command 'claude') -or (Test-Path (Join-Path $script:LocalBin 'claude.exe')))) {
    Stop-Aios "Claude Code's installer finished, but the claude program isn't there." "Close this window, open a new PowerShell and paste the command again."
  }
  if ($DryRun) { return }   # nothing was installed, so no 'ok'
  Write-Ok 'Claude Code'
  Write-NewWindowNote
}

# A window opened from now on takes its PATH from Windows' saved settings, not from this window (which this script has
# already fixed up). So ask a NEW PowerShell process, given only the saved PATH, whether it finds claude.
function Get-SavedPath([string]$Where) { return [Environment]::GetEnvironmentVariable('Path', $Where) }   # Windows expands the user one
function Get-FreshPath { return ((@((Get-SavedPath 'Machine'), (Get-SavedPath 'User')) | Where-Object { $_ }) -join ';') }
function Test-ClaudeInNewWindow {
  try {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = (Get-Process -Id $PID).Path
    $psi.Arguments = '-NoProfile -NonInteractive -Command "if (Get-Command claude -ErrorAction SilentlyContinue) { exit 0 } else { exit 3 }"'
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.EnvironmentVariables[$(if (Test-IsWindows) { 'Path' } else { 'PATH' })] = Get-FreshPath
    $p = [System.Diagnostics.Process]::Start($psi)
    if (-not $p.WaitForExit(30000)) { try { $p.Kill() } catch { }; return $false }
    return ($p.ExitCode -eq 0)
  } catch { return $false }
}
function Write-NewWindowNote {
  if (Test-ClaudeInNewWindow) {
    Write-Ok 'a new PowerShell window finds claude too'
    Write-Note 'Windows that were already open keep their old PATH: for anything after this, open a new PowerShell window.'
    Write-Note 'If a window opened from the Start menu still says claude is not found, sign out of Windows and back in.'
  } else {
    Write-Warn "claude works in this window, but a new PowerShell window doesn't find it yet."
    Write-Note "Its folder is `"$($script:LocalBin)`". Close every PowerShell window and open a new one. If claude still isn't found there,"
    Write-Note 'sign out of Windows and back in, then try again. This window carries on as it is.'
  }
}

# ---------------------------------------------------------------- "is this your account?" checks

function Read-Typed([string]$Prompt) {
  try { return [string](Read-Host $Prompt) } catch { return '' }
}

# Show the account that is signed in and let the person go on only by typing its name. Anything else stops.
function Confirm-TypedName([string]$Kind, [string]$Name, [string]$ToDo) {
  Write-Host ''
  Write-Host "  This computer is signed in to $Kind as:  $Name" -ForegroundColor Cyan
  Write-Host '  Is that YOUR account? To go on, type that name (capital letters don''t matter). Anything else stops here, and nothing is created.'
  $typed = (Read-Typed "Type $Name to continue").Trim()
  if ($typed -ine $Name) {
    Stop-Aios "What you typed isn't the $Kind account that is signed in ($Name), so I stopped before creating anything." $ToDo
  }
}

# Once per run per account: shown before the git name is set and before any repo is made, cloned or looked up.
function Confirm-GitHubAccount($Who) {
  if ($script:ConfirmedGitHub -ieq $Who.Login) { return }
  if ($DryRun) { Write-Note "[dry run] would show you the GitHub account $($Who.Login) and wait for you to type it"; return }
  Confirm-TypedName 'GitHub' $Who.Login "To switch accounts: run  gh auth logout --hostname github.com  then paste the command again and sign in as the right person (log in to the right account on github.com in your browser first). If this was the right account, paste the command again and type its name (capital letters do not matter)."
  $script:ConfirmedGitHub = $Who.Login
}

function Get-BitwardenEmail {
  $out = & bw status 2>$null
  # Plain ASCII only (same shape as bootstrap.sh): control characters, escape codes and look-alike letters are never shown.
  if ("$out" -cmatch '"userEmail":"([A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+)"' -and $Matches[1].Length -le 254) { return $Matches[1] }
  return ''
}

# ---------------------------------------------------------------- sign-ins and the repo

function Test-GitHubSignedIn { & gh auth status --hostname github.com *> $null; return ($LASTEXITCODE -eq 0) }

function Connect-GitHub {
  Write-StepHeader 'Sign-in 1 of 3: GitHub'
  if (Test-GitHubSignedIn) { Write-Skip 'signed in to GitHub' }
  else {
    Write-Note "GitHub's tool will show a one-time code. Press Enter, then type that code on GitHub's page."
    if ($DryRun) { Write-Note '[dry run] would ask you to sign in to GitHub' }
    else {
      # Point git at gh first, or gh stops to ask "Authenticate Git with your GitHub credentials? (Y/n)".
      # This sets a credential helper for github.com only and names no account. It runs only for a NEW sign-in:
      # when already signed in, nothing is set until the account name has been typed below.
      & gh auth setup-git --force --hostname github.com *> $null
      if ($LASTEXITCODE -ne 0) { Stop-GitSetting 'the sign-in helper for git (gh auth setup-git)' }
      & gh auth login --web --git-protocol https --hostname github.com
      if ($LASTEXITCODE -ne 0) { Stop-Aios "The GitHub sign-in didn't finish." "Paste the command again and type the code on GitHub's page before it expires (about 15 minutes)." }
    }
    Write-Ok 'signed in to GitHub'
  }
  if ($DryRun) { return }
  # Commits need a name and email: their GitHub name and GitHub's private no-reply address.
  # Everything is read and checked first, and nothing more (git or gh settings included) is set until you've typed the account name.
  $who = Get-GitHubIdentity
  Confirm-GitHubAccount $who
  & gh auth setup-git --hostname github.com | Out-Null
  if ($LASTEXITCODE -ne 0) { Stop-GitSetting 'the sign-in helper for git (gh auth setup-git)' }
  $name = & git config --global user.name 2>$null
  if (-not $name) {
    $full = $who.Name
    if (-not $full -or $full.StartsWith('-')) { $full = $who.Login }
    & git config --global user.name $full
    if ($LASTEXITCODE -ne 0) { Stop-GitSetting 'your commit name (git config --global user.name)' }
  }
  $email = & git config --global user.email 2>$null
  # An address saved by an older run with an empty id or login ("+@users.noreply.github.com") is replaced.
  if ((-not $email) -or ("$email" -cmatch '\A[0-9]*\+@users\.noreply\.github\.com\z')) {
    # Built here, not in a --jq string: Windows PowerShell 5.1 drops the inner quotes of an
    # argument it passes to a program, which would break that string.
    & git config --global user.email "$($who.Id)+$($who.Login)@users.noreply.github.com"
    if ($LASTEXITCODE -ne 0) { Stop-GitSetting 'your commit email (git config --global user.email)' }
  }
}

# A git or gh setting that didn't save is a stop, never an 'ok': without it the first commit or push fails later, far from the cause.
function Stop-GitSetting([string]$What) {
  Stop-Aios "I couldn't save $What, so git on this computer is not set up yet." "Check that your .gitconfig file in $($script:UserHome) can be written (not read-only, not open in another program) and that there is room on the disk, then paste the command again."
}

# Ask GitHub who is signed in. Every call's exit code is checked, the login must be a plain GitHub
# name and the id digits; otherwise stop before anything is set or any repo name is built.
function Get-GitHubIdentity {
  $l = Invoke-Gh @('api', 'user', '--jq', '.login')
  $i = Invoke-Gh @('api', 'user', '--jq', '.id')
  $n = Invoke-Gh @('api', 'user', '--jq', '.name // empty')
  if ($l.Code -ne 0 -or $i.Code -ne 0 -or $n.Code -ne 0) {
    Stop-Aios "GitHub didn't tell me who is signed in." 'Check that this computer is online, then paste the command again. Nothing was changed on your git settings.'
  }
  if ($l.Text -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9_-]{0,38}\z' -or $i.Text -cnotmatch '\A[0-9]+\z') {
    Stop-Aios "GitHub's answer about who is signed in didn't look right (an empty or odd name or id)." 'Paste the command again. If it repeats, send this message to whoever helps you. Nothing was changed on your git settings.'
  }
  # One line, no control or invisible formatting characters (escape codes, right-to-left marks), cut at 100 characters as the
  # person sees them (never in the middle of an emoji).
  $full = (($n.Text -replace '\s+', ' ') -replace '[\p{Cc}\p{Cf}\p{Co}]', '').Trim()
  $si = New-Object Globalization.StringInfo ($full)
  if ($si.LengthInTextElements -gt 100) { $full = $si.SubstringByTextElements(0, 100) }
  return [pscustomobject]@{ Login = $l.Text; Id = $i.Text; Name = $full }
}

function Wait-RepoContent([string]$Slug) {
  for ($i = 0; $i -lt 30; $i++) {
    & gh api "repos/$Slug/commits?per_page=1" --silent *> $null
    if ($LASTEXITCODE -eq 0) { return }
    Start-Sleep -Seconds 2
  }
  Stop-Aios "GitHub made your repo $Slug but it is still empty after a minute." 'Wait a minute and paste the command again; it will clone it then.'
}

# GitHub's own word for the repo's visibility: PRIVATE, PUBLIC, INTERNAL, or 'unknown' if GitHub didn't answer.
function Get-RepoVisibility([string]$Slug) {
  $r = Invoke-Gh @('repo', 'view', $Slug, '--json', 'visibility', '--jq', '.visibility')
  if ($r.Code -ne 0 -or $r.Text -cnotmatch '\A[A-Z]+\z') { return 'unknown' }
  return $r.Text
}

# Claude is never opened in a repo until GitHub says it is private. Unknown stops too.
function Assert-RepoPrivate([string]$Slug) {
  $vis = Get-RepoVisibility $Slug
  if ($vis -ceq 'PRIVATE') { Write-Ok "GitHub says $Slug is private"; return }
  if ($vis -ceq 'unknown') {
    Stop-Aios "I couldn't confirm that $Slug is private (GitHub didn't answer), and your memory lives there. I did not open Claude." 'Check that this computer is online, then paste the command again.'
  }
  Stop-Aios "GitHub says $Slug is $vis, not private. Your memory lives there, so I did not open Claude." 'Make it private on GitHub (the repo > Settings > General > Danger Zone > Change visibility), then paste the command again.'
}

# Did this repo come from our template? Yes if GitHub says its template is ours, or it has our marker
# files. A local folder is checked by its files; a repo not copied down yet by GitHub's file list.
function Test-FromTemplate([string]$Slug, [string]$LocalDir = '') {
  $r = Invoke-Gh @('repo', 'view', $Slug, '--json', 'templateRepository')
  if ($r.Code -eq 0 -and $r.Text) {
    $t = $null
    try { $t = $r.Text | ConvertFrom-Json -ErrorAction Stop } catch { $t = $null }
    if ($t -and $t.PSObject.Properties['templateRepository'] -and $t.templateRepository) {
      $tr = $t.templateRepository
      $full = ''
      if ($tr.PSObject.Properties['nameWithOwner'] -and $tr.nameWithOwner) { $full = [string]$tr.nameWithOwner }
      elseif ($tr.PSObject.Properties['owner'] -and $tr.owner -and $tr.PSObject.Properties['name']) { $full = "$($tr.owner.login)/$($tr.name)" }
      if ($full -ieq $script:Template) { return $true }
    }
  }
  foreach ($m in $script:TemplateMarkers) {
    if ($LocalDir) {
      if (-not (Test-Path -LiteralPath (Join-Path $LocalDir $m) -PathType Leaf)) { return $false }
    } else {
      $c = Invoke-Gh @('api', "repos/$Slug/contents/$m", '--silent')
      if ($c.Code -ne 0) { return $false }
    }
  }
  return $true
}

function Assert-FromTemplate([string]$Slug, [string]$LocalDir = '') {
  if (Test-FromTemplate $Slug $LocalDir) { Write-Ok "$Slug comes from the Your AI Business template"; return }
  Stop-Aios "$Slug already exists but doesn't look like it came from the Your AI Business template ($($script:Template)), so I won't put your memory in it or open Claude there." "Pick another name (set AIOS_REPO_NAME to something else), or rename that repo and folder yourself (nothing in them is touched), then paste the command again."
}

function Initialize-Repo {
  Write-StepHeader "Your AI Business repo (Claude's memory)"
  Assert-RepoName
  $dir = $script:RepoDir
  if ($DryRun -and -not (Test-GitHubSignedIn)) { Write-Note "[dry run] would make (or clone) your private repo $($script:RepoName) from $($script:Template) into $dir"; return }
  $who = Get-GitHubIdentity
  Confirm-GitHubAccount $who   # before any repo is looked up, made or copied
  $owner = $who.Login
  $slug = "$owner/$($script:RepoName)"

  if (Test-Path $dir) {
    $url = & git -C $dir remote get-url origin 2>$null
    $pattern = 'github\.com[:/]+' + [regex]::Escape($owner) + '/' + [regex]::Escape($script:RepoName) + '(\.git)?/?$'
    if (-not ($url -and ($url -match $pattern))) {
      Stop-Aios "There's already a folder at $dir that isn't your AI Business repo." 'Rename or move that folder (nothing in it is touched), or set AIOS_REPO_NAME to another name, then paste the command again.'
    }
    Assert-RepoPrivate $slug
    Assert-FromTemplate $slug $dir
    Write-Skip "your repo is at $dir"
    return
  }

  $exists = Invoke-Gh @('repo', 'view', $slug, '--json', 'name')
  if ($exists.Code -eq 0) {
    Write-Note "you already have $slug on GitHub (a new computer?), so I'm checking it before copying it down"
    Assert-RepoPrivate $slug
    Assert-FromTemplate $slug
    if ((Invoke-Change 'gh' @('repo', 'clone', $slug, $dir)) -ne 0) { Stop-Aios "Copying $slug down didn't finish." 'Paste the command again.' }
    if (-not $DryRun) { Write-Ok "cloned $slug to $dir" }
  } else {
    $t = Invoke-Gh @('repo', 'view', $script:Template, '--json', 'name')
    if ($t.Code -ne 0) {
      Stop-Aios "Your GitHub account can't see the Your AI Business template ($($script:Template)). It isn't public yet, or your account wasn't given access." "Everything else is installed and you're signed in to GitHub. Once the template is open to you, paste the command again."
    }
    if ((Invoke-Change 'gh' @('repo', 'create', $slug, '--private', '--template', $script:Template)) -ne 0) { Stop-Aios "GitHub didn't make the repo $slug." 'Paste the command again.' }
    if ($DryRun) { Write-Note "[dry run] would check GitHub says $slug is private, then copy it to $dir" }
    else {
      Wait-RepoContent $slug
      Assert-RepoPrivate $slug
      if ((Invoke-Change 'gh' @('repo', 'clone', $slug, $dir)) -ne 0) { Stop-Aios "Copying $slug down didn't finish." 'Paste the command again.' }
      Write-Ok "made your private repo $slug from the template and copied it to $dir"
    }
  }
}

function Get-BitwardenStatus {
  $out = & bw status 2>$null
  if ("$out" -match '"status":"([a-z]+)"') { return $Matches[1] } else { return '' }
}

function Connect-Bitwarden {
  Write-StepHeader 'Sign-in 2 of 3: Bitwarden (your passwords)'
  $st = Get-BitwardenStatus
  if ($st -eq 'locked' -or $st -eq 'unlocked') {
    if ($DryRun) { Write-Note '[dry run] would show you the Bitwarden account email and wait for you to type it'; Write-Skip 'signed in to Bitwarden'; return }
    $em = Get-BitwardenEmail
    if (-not $em) {
      Stop-Aios "Bitwarden is signed in on this computer, but I can't read which account it is (or its email has odd characters), so I stopped." "Run: bw logout   then paste the command again and sign in as the right person."
    }
    Confirm-TypedName 'Bitwarden' $em "To switch accounts: run  bw logout  then paste the command again and sign in as the right person. If this was the right account, paste the command again and type the email (capital letters do not matter)."
    Write-Skip 'signed in to Bitwarden'; return
  }
  if ($script:BwServer) {
    if ($script:BwServer -cnotmatch '\Ahttps://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9._~/-]*)?\z') {
      Stop-Aios "The Bitwarden server address (AIOS_BW_SERVER) isn't a plain https address." 'Leave it unset, or use a plain address like https://vault.bitwarden.eu, then paste the command again.'
    }
    # Before the sign-in: if Bitwarden can't be pointed at the right server, the password must not go anywhere.
    if ((Invoke-Change 'bw' @('config', 'server', $script:BwServer)) -ne 0) {
      Stop-Aios "Bitwarden's tool couldn't be pointed at your server, so I did not start the sign-in." 'Paste the command again. If it repeats, send this message to whoever helps you.'
    }
  }
  Write-Note 'Bitwarden will ask for your email, your master password, and a two-step code if you use one.'
  Write-Note "You type them into Bitwarden's own prompt; this script never sees them."
  if ($DryRun) { Write-Note '[dry run] would ask you to sign in to Bitwarden'; return }
  & bw login
  if ($LASTEXITCODE -ne 0) {
    Stop-Aios "The Bitwarden sign-in didn't finish." "Paste the command again. If your account is on Bitwarden's EU server, first run: `$env:AIOS_BW_SERVER='https://vault.bitwarden.eu'. If you use a passkey or Duo for two-step login, sign in once with 'bw login --apikey' (your personal API key, from Bitwarden's web vault), then paste the command again."
  }
  # bw login prints a session key on screen: it can't be captured or hidden without breaking its own
  # prompts, so it is left. Lock straight away so that key stops working, and check that it did.
  & bw lock *> $null
  $lockRc = $LASTEXITCODE
  $after = Get-BitwardenStatus
  if ($lockRc -ne 0 -or $after -ne 'locked') {
    Stop-Aios "I couldn't confirm that Bitwarden is locked, and the sign-in printed a session key on this screen that still works." "Close this PowerShell window now, open a new one and run: bw lock   Then run 'bw status' and check it says locked, and paste the command again."
  }
  Write-Ok 'signed in to Bitwarden (locked until you unlock it)'
}

function Write-BashNote {
  Write-Host ''
  Write-Warn 'No bash on this computer from this installer. The Git it installed (MinGit) has no bash, so there is no Git Bash.'
  Write-Note 'Claude Code on Windows runs its shell commands through Git Bash when it finds one. Tested on a Windows 11 PC with no bash at all'
  Write-Note '(2026-12-07): claude --version and claude doctor work, and doctor finds no installation issues. Not tested yet: Claude''s shell'
  Write-Note 'commands once you are signed in. Without Git Bash it may use PowerShell or may not run them, and the template''s bash tools'
  Write-Note '(scripts ending in .sh) may not run.'
  Write-Note 'If Claude says it needs Git Bash, install full Git for Windows or Portable Git from git-scm.com yourself, then open a new PowerShell.'
}

# The next step after this script, printed before Claude opens (it holds this window until you leave it).
function Write-RemoteControlNext {
  Write-Host ''
  Write-Note 'Next, to reach Claude from your phone (lesson 4.1): open a NEW PowerShell window and run'
  Write-Note "    cd `"$($script:RepoDir)`"; claude remote-control"
  Write-Note 'Answer its two questions yourself. Then the window goes quiet: that is it working. Enter or Ctrl-C stops it.'
  Write-Note 'It does not start again by itself after a restart on Windows yet: open a new window and run that command again.'
}

function Start-Claude {
  Write-StepHeader 'Sign-in 3 of 3: Claude'
  Write-BashNote
  if ($NoLaunch) {
    if ($DryRun) { Write-Note '[dry run] nothing was set up in this run' } else { Write-Ok "all set. To start: cd `"$($script:RepoDir)`"; claude"; Write-RemoteControlNext }
    return
  }
  Write-RemoteControlNext
  Write-Note 'Claude opens in your repo now. The first time, it asks you to sign in to your Claude account in the browser.'
  Write-Note "Then it interviews you and writes your rules. That's the last thing you do by hand."
  if ($DryRun) { Write-Note "[dry run] would open Claude in $($script:RepoDir)"; return }
  Set-Location $script:RepoDir
  & claude $script:FirstPrompt
}

# ---------------------------------------------------------------- undo

# Removes only what this installer wrote down in its manifest: the tool folders it made (and only if the folder still
# carries its marker, holds no link anywhere and holds nothing but the files its marker lists) and the user PATH entries it
# added (a PATH entry that was already there is never written down, so it stays; the .local\bin folder itself is never
# removed). Names come from the fixed table, never from the manifest text. The manifest is deleted only when every line of it
# was understood and every folder in it was dealt with; otherwise it stays, so a second -Undo can finish the job.
# A git sign-in helper line is ours only if the program it runs is exactly this installer's gh, with 'auth git-credential'
# ('gh auth setup-git' writes it, with an empty line before it that clears older helpers for that address).
function Test-OurGitHelper([string]$Value, [string]$OurGh) {
  $v = "$Value".Trim()
  if (-not $v.StartsWith('!')) { return $false }
  $v = $v.Substring(1).TrimStart()
  if ($v.Length -gt 0 -and ($v[0] -eq [char]39 -or $v[0] -eq [char]34)) {
    $end = $v.IndexOf($v[0], 1); if ($end -lt 1) { return $false }
    $exe = $v.Substring(1, $end - 1); $rest = $v.Substring($end + 1)
  } else {
    $sp = $v.IndexOf(' '); if ($sp -lt 1) { return $false }
    $exe = $v.Substring(0, $sp); $rest = $v.Substring($sp)
  }
  if ($rest.Trim() -cne 'auth git-credential') { return $false }
  $a = $exe.Replace('\\', '\').Replace('/', '\').TrimEnd('\'); $b = "$OurGh".Replace('/', '\').TrimEnd('\')
  return [string]::Equals($a, $b, [StringComparison]::OrdinalIgnoreCase)
}

# Takes out of your git settings only the sign-in helper lines that run this installer's gh (and gh's empty line before
# them, when nothing else is left for that address). Every other git setting stays.
function Remove-OurGitHelpers {
  $ourGh = Get-ToolExe 'gh' (Join-Path $script:ToolsDir 'gh')
  $git = if (Test-Command 'git') { 'git' } else { Get-ToolExe 'git' (Join-Path $script:ToolsDir 'git') }
  if (($git -ne 'git') -and -not (Test-Path -LiteralPath $git -PathType Leaf)) { Write-Note "There is no git here to read your git settings with, so I couldn't look for sign-in lines that run this installer's gh."; return }
  try { Remove-OurGitHelpersWith $git $ourGh }
  catch { Write-Warn "I couldn't read your git settings ($($_.Exception.Message)), so the sign-in lines that run this installer's gh may still be there." }
}

function Remove-OurGitHelpersWith([string]$git, [string]$ourGh) {
  foreach ($h in 'https://github.com', 'https://gist.github.com') {
    $key = "credential.$h.helper"
    $vals = @(& $git config --global --get-all $key 2>$null)
    $ours = @($vals | Where-Object { Test-OurGitHelper $_ $ourGh } | Select-Object -Unique)
    if ($ours.Count -eq 0) { continue }
    if ($DryRun) { Write-Note "[dry run] would take the git sign-in line for $h that runs $ourGh out of your git settings"; continue }
    $bad = $false
    # Only lines whose value is exactly ours go (no empty value is ever passed: Windows PowerShell 5.1 drops it).
    foreach ($v in $ours) { & $git config --global --fixed-value --unset-all $key "$v" 2>$null; if ($LASTEXITCODE -ne 0) { $bad = $true } }
    $left = @(& $git config --global --get-all $key 2>$null)
    if ((-not $bad) -and $left.Count -gt 0 -and -not ($left | Where-Object { "$_".Trim() -ne '' })) {
      & $git config --global --unset-all $key 2>$null                     # only gh's empty line was left: it goes too
      if ($LASTEXITCODE -ne 0) { $bad = $true }
    }
    if ($bad) { Write-Warn "I couldn't change the git sign-in line for $h. Look at it with: git config --global --get-all $key" }
    else { Write-Ok "took the git sign-in line for $h that ran this installer's gh out of your git settings" }
  }
}

# The folders this installer and its one-line command download into: aios-bootstrap-<8 hex> and aios-<32 hex> in your
# temp folder. One goes only if it holds nothing but that one downloaded file; anything else is left and named.
function Remove-OurTempFolders {
  $t = [IO.Path]::GetTempPath()
  $dirs = @(Get-ChildItem -LiteralPath $t -Directory -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -cmatch '\Aaios-(bootstrap-[0-9a-f]{8}|[0-9a-f]{32})\z' })
  foreach ($d in $dirs) {
    if (($d.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { Write-Warn "$($d.FullName) is a link, so I left it alone"; continue }
    $items = @(Get-ChildItem -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue)
    $want = if ($d.Name.StartsWith('aios-bootstrap-')) { 'claude-install.ps1' } else { 'bootstrap.ps1' }
    $ok = -not ($items | Where-Object { $_.PSIsContainer -or (($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) -or ($_.Name -cne $want) })
    if (-not $ok) { Write-Warn "$($d.FullName) holds something else than this installer's download, so I left it alone"; continue }
    if ($DryRun) { Write-Note "[dry run] would remove the download folder $($d.FullName)"; continue }
    try { [IO.Directory]::Delete($d.FullName, $true); Write-Ok "removed the download folder $($d.FullName)" }
    catch { Write-Warn "I couldn't remove $($d.FullName) ($($_.Exception.Message))" }
  }
}

function Invoke-Undo {
  Write-StepHeader 'Undoing what this installer added'
  Remove-OurGitHelpers
  Remove-OurTempFolders
  $mf = Join-Path $script:ToolsDir $script:ManifestName
  if (-not (Test-Path -LiteralPath $mf -PathType Leaf)) { Write-Ok 'nothing to undo (this installer has no record of adding anything)'; Write-UndoLeft; return }
  $allowed = @($script:Tools.Keys | ForEach-Object { Get-ToolPathDir $_ }) + @($script:LocalBin)
  $paths = @(); $keys = @()
  $keepManifest = $false      # set when the manifest must stay, with the reason in $why
  $why = ''
  foreach ($l in @(Get-Content -LiteralPath $mf)) {
    $parts = "$l" -split "`t", 2
    if ($parts.Count -ne 2) { continue }
    if ($parts[0] -ceq 'path' -and ($allowed -contains $parts[1])) { $paths += $parts[1] }
    elseif ($parts[0] -ceq 'dir' -and $script:Tools.Contains($parts[1])) { $keys += $parts[1] }
    else { Write-Warn "ignoring a line I don't recognise in $mf"; $keepManifest = $true; $why = 'it holds a line that is not from this installer' }
  }
  if ($paths.Count -eq 0 -and $keys.Count -eq 0) { $keepManifest = $true; if (-not $why) { $why = 'none of its lines are from this installer' } }
  if (Test-IsLink $script:ToolsDir) { $keepManifest = $true; $why = "$($script:ToolsDir) is a link" }
  if ($paths.Count -gt 0) {
    $cur = Get-UserPathRaw
    $new = $cur.Value
    foreach ($p in $paths) { $new = Remove-FromPathText $new $p }
    if ($new -cne $cur.Value) {
      if ($DryRun) { Write-Note "[dry run] would take $($paths -join ', ') out of your PATH" }
      else { Set-UserPathRaw $new $cur.Kind; Write-Ok "took $($paths.Count) entr$(if ($paths.Count -eq 1) { 'y' } else { 'ies' }) out of your PATH" }
    }
  }
  foreach ($k in $keys) {
    $dir = Join-Path $script:ToolsDir $k
    if (-not (Test-AnythingAt $dir)) { continue }
    # Links are checked at every level: the AIOS folder, the tool folder, and everything inside it.
    if ((Test-IsLink $script:ToolsDir) -or (Test-IsLink $dir)) { Write-Warn "$dir is (or sits inside) a link, so I left it alone"; $keepManifest = $true; $why = "$dir was left"; continue }
    if (-not (Test-OursFolder $dir $k)) { Write-Warn "$dir no longer carries this installer's marker, so I left it alone"; $keepManifest = $true; $why = "$dir was left"; continue }
    $items = $null
    try { $items = @(Get-ChildItem -LiteralPath $dir -Recurse -Force -ErrorAction Stop) }
    catch { Write-Warn "I couldn't look through $dir, so I left it alone ($($_.Exception.Message))"; $keepManifest = $true; $why = "$dir was left"; continue }
    $link = @($items | Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 } | Select-Object -First 1)
    if ($link.Count -gt 0) { Write-Warn "$($link[0].FullName) is a link inside $dir, so I left the whole folder alone"; $keepManifest = $true; $why = "$dir was left"; continue }
    # Anything in the folder that the marker's list doesn't name is the person's own (or something a program wrote later): the whole folder stays.
    $listed = $null
    try { $listed = @(Get-MarkerList $dir) } catch { $listed = @() }
    if ($listed.Count -eq 0) {
      Write-Warn "$dir has no list of the files this installer put there (it was made by an older version), so I left it alone: look through it and remove it yourself if it holds nothing of yours"
      $keepManifest = $true; $why = "$dir was left"; continue
    }
    $set = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::Ordinal)
    foreach ($x in $listed) { [void]$set.Add("$x") }
    $extra = @(Get-TreeLines $dir $script:MarkerName | Where-Object { -not $set.Contains($_) })
    if ($extra.Count -gt 0) {
      Write-Warn "$dir holds something this installer did not put there ($($extra[0] -replace '\A(file|dir)=', '') and $($extra.Count - 1) more), so I left the whole folder alone. Move your own files out, then run -Undo again."
      $keepManifest = $true; $why = "$dir was left"; continue
    }
    if ($DryRun) { Write-Note "[dry run] would remove $dir" }
    else {
      try { [IO.Directory]::Delete($dir, $true); Write-Ok "removed $dir" }
      catch { Write-Warn "I couldn't remove $dir ($($_.Exception.Message))"; $keepManifest = $true; $why = "$dir was not removed" }
    }
  }
  if (-not $DryRun) {
    if ($keepManifest) { Write-Warn "I kept $mf because $why. Run -Undo again once that is sorted out." }
    else {
      Remove-Item -LiteralPath $mf -Force -ErrorAction SilentlyContinue
      if ((Test-Path -LiteralPath $script:ToolsDir) -and (@(Get-ChildItem -LiteralPath $script:ToolsDir -Force).Count -eq 0)) { Remove-Item -LiteralPath $script:ToolsDir -Force -ErrorAction SilentlyContinue }
    }
  }
  Write-UndoLeft
}

function Write-UndoLeft {
  Write-Note "Left alone on purpose: your repo folder, Claude Code (remove it the way Anthropic's page says), your GitHub and Bitwarden sign-ins, and your git settings (but for the sign-in lines that ran this installer's gh)."
  Write-Note 'A PowerShell window that is already open keeps its old PATH until you close it.'
}

# ---------------------------------------------------------------- main

function Invoke-Main {
  $suffix = if ($DryRun) { ' (dry run: nothing on this computer will change; it still looks at github.com)' } else { '' }
  Write-Host "Your AI Business installer $($script:Version)$suffix"
  $oldEncoding = Set-Utf8Output
  try {
    if ($Undo) { Invoke-Undo; return }
    Assert-RepoName
    Test-Machine
    Install-GitAndGh
    Install-Bitwarden
    Install-Claude
    if ($InstallOnly) { Write-StepHeader 'Done installing'; Write-BashNote; Write-Ok 'the programs are installed. Paste the normal command to do the three sign-ins.'; return }
    Connect-GitHub
    Initialize-Repo
    Connect-Bitwarden
    Start-Claude
  } catch [AiosStop] {
    exit 1
  } catch {
    Write-Host ''
    Write-Host "Stopped: the step `"$($script:CurrentStep)`" did not finish: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'What was already installed is kept. After the cause is fixed, paste the same command again; it skips what is done.'
    Write-Host 'If it stops at the same step twice, copy everything above this line and send it to whoever helps you with Your AI Business.'
    exit 1
  } finally {
    if ($oldEncoding) { try { [Console]::OutputEncoding = $oldEncoding } catch { } }
  }
}

# Dot-sourcing (". .\bootstrap.ps1") loads the functions without running anything; the tests use that.
if ($MyInvocation.InvocationName -ne '.') { Invoke-Main }

