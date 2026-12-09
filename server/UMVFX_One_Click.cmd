@echo off
setlocal
set "UMVFX_LAUNCHER=%~f0"
powershell.exe -NoLogo -NoProfile -Command "$raw=[IO.File]::ReadAllText($env:UMVFX_LAUNCHER); $code=[regex]::Split($raw,'(?m)^# UMVFX POWERSHELL START\r?\n',2)[1]; & ([scriptblock]::Create($code))"
set "result=%ERRORLEVEL%"
echo.
pause
exit /b %result%
# UMVFX POWERSHELL START

$ErrorActionPreference = 'Stop'
$mc = Join-Path $env:APPDATA '.minecraft'
$repo = Join-Path $mc 'umvfx'
$server = Join-Path $mc 'vfx-server'
$log = Join-Path $server 'logs\latest.log'
$pack = Join-Path $server 'plugins\BetterModel\build.zip'

function Run-Batch($path) {
    $start = New-Object Diagnostics.ProcessStartInfo
    $start.FileName = $env:ComSpec
    $start.Arguments = '/d /c call "' + $path + '" < NUL'
    $start.UseShellExecute = $false
    $proc = [Diagnostics.Process]::Start($start)
    $proc.WaitForExit()
    if ($proc.ExitCode -ne 0) { throw "Batch failed: $path ($($proc.ExitCode))" }
}

function Verify-Copy($from, $to) {
    if (-not (Test-Path -LiteralPath $from -PathType Leaf) -or
        -not (Test-Path -LiteralPath $to -PathType Leaf) -or
        (Get-FileHash -LiteralPath $from).Hash -ne (Get-FileHash -LiteralPath $to).Hash) {
        throw "File was not copied correctly: $to"
    }
}

function Read-LogCursor {
    (Get-Item -LiteralPath $log).Length
}

function Read-NewLog([long]$offset) {
    $share = [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
    $file = [IO.File]::Open($log, 'Open', 'Read', $share)
    try {
        if ($file.Length -lt $offset) { throw 'The Paper log was replaced during reload.' }
        $file.Position = $offset
        $reader = New-Object IO.StreamReader($file)
        try { $reader.ReadToEnd() } finally { $reader.Dispose() }
    } finally { $file.Dispose() }
}

function Wait-Reload([long]$offset, [string]$pattern, [string]$stage) {
    $deadline = [DateTime]::UtcNow.AddSeconds(45)
    do {
        $update = Read-NewLog $offset
        if ($update -match '(?im)^.*(?:Could not load.*annihilation|Exception.*annihilation|annihilation.*(?:failed|invalid)|FAILED TO LOAD.*annihilation).*$') {
            throw "${stage}: $($Matches[0])"
        }
        if ($update -match $pattern) {
            Write-Host $Matches[0].Trim()
            return
        }
        Start-Sleep -Milliseconds 450
    } while ([DateTime]::UtcNow -lt $deadline)
    throw "$stage was not confirmed in $log"
}

function Find-Paper {
    $line = Select-String -LiteralPath (Join-Path $server 'server.properties') -Pattern '^\s*server-port\s*=\s*(\d+)\s*$' | Select-Object -First 1
    $port = if ($line) { [int]$line.Matches[0].Groups[1].Value } else { 25565 }
    $netLines = & "$env:SystemRoot\System32\netstat.exe" -ano -p TCP
    $listener = $netLines | Select-String -Pattern ("^\s*TCP\s+\S+:" + $port + "\s+\S+\s+LISTENING\s+(\d+)\s*$")
    $owners = @($listener | ForEach-Object { [int]$_.Matches[0].Groups[1].Value } | Sort-Object -Unique)
    if ($owners.Count -ne 1) { throw "No single Paper listener on port $port. Start the server and keep its console open." }
    $paper = Get-CimInstance Win32_Process -Filter "ProcessId = $($owners[0])"
    if ($paper.Name -ne 'java.exe' -or $paper.CommandLine -notmatch '(?i)-jar\s+"?[^"]*paper-1\.21\.4-232\.jar(?:"|\s|$)') {
        throw "The process on port $port is not the expected Paper server."
    }
    [int]$paper.ProcessId
}

$bridge = @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class UmvfxPaperConsole {
    [DllImport("kernel32", SetLastError=true)] static extern bool FreeConsole();
    [DllImport("kernel32", SetLastError=true)] static extern bool AttachConsole(uint pid);
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern IntPtr CreateFile(
        string name,uint access,uint share,IntPtr security,uint mode,uint flags,IntPtr template);
    [DllImport("kernel32", SetLastError=true)] static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool WriteConsoleInputW(
        IntPtr input, Record[] records, uint length, out uint written);
    [StructLayout(LayoutKind.Explicit, Size=20)]
    struct Record {
        [FieldOffset(0)] public ushort Type;
        [FieldOffset(4)] public int Down;
        [FieldOffset(8)] public ushort Repeat;
        [FieldOffset(10)] public ushort Key;
        [FieldOffset(14)] public ushort Char;
    }
    public static void Send(uint pid, string command) {
        FreeConsole();
        if (!AttachConsole(pid)) {
            int error=Marshal.GetLastWin32Error();
            AttachConsole(uint.MaxValue);
            throw new Win32Exception(error);
        }
        try {
            IntPtr input=CreateFile("CONIN$",0xC0000000,3,IntPtr.Zero,3,0,IntPtr.Zero);
            if (input == new IntPtr(-1)) throw new Win32Exception();
            try {
                string text=command+"\r";
                Record[] records=new Record[text.Length*2];
                for(int i=0; i<text.Length; i++) {
                    Record key=new Record {Type=1, Down=1, Repeat=1, Char=text[i],
                        Key=(ushort)(text[i]=='\r' ? 13 : Char.ToUpperInvariant(text[i])) };
                    records[i*2]=key;
                    key.Down=0;
                    records[i*2+1]=key;
                }
                uint written;
                if (!WriteConsoleInputW(input,records,(uint)records.Length,out written) || written!=records.Length)
                    throw new Win32Exception();
            } finally { CloseHandle(input); }
        } finally { FreeConsole(); AttachConsole(uint.MaxValue); }
    }
}
'@

try {
    if (-not (Test-Path -LiteralPath (Join-Path $repo '.git'))) { throw "Repository not found: $repo" }
    $branch = (& git -C $repo branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'add-carrier-boss') { throw 'Select add-carrier-boss in the umvfx repository.' }
    & git -C $repo pull --ff-only origin add-carrier-boss
    if ($LASTEXITCODE -ne 0) { throw 'Git pull failed. Check the git message above.' }
    $paths = @('plugins\BetterModel\models\vfx_annihilation.bbmodel',
        'plugins\MythicMobs\Mobs\vfx_annihilation.yml',
        'plugins\MythicMobs\Skills\vfx_annihilation.yml')
    foreach ($path in $paths) {
        if (-not (Test-Path -LiteralPath (Join-Path "$repo\server" $path))) { throw "Source is still missing: $path" }
    }
    Run-Batch (Join-Path $repo 'server\sync_to_server.bat')
    foreach ($path in $paths) { Verify-Copy (Join-Path "$repo\server" $path) (Join-Path $server $path) }

    try {
        $paperId = Find-Paper
        Add-Type -TypeDefinition $bridge
        $offset = Read-LogCursor
        [UmvfxPaperConsole]::Send([uint32]$paperId,'bettermodel reload')
        Wait-Reload $offset '(?im)^.*\d+ of models are loaded successfully.*$' 'BetterModel reload'
        $offset = Read-LogCursor
        [UmvfxPaperConsole]::Send([uint32]$paperId,'mm reload')
        Wait-Reload $offset '(?im)^.*\[MythicMobs\].*Loaded \d+ skills\..*$' 'MythicMobs reload'
    } catch {
        Write-Warning $_.Exception.Message
        Write-Host 'Files are installed. In the Paper console run bettermodel reload, then mm reload.'
        Write-Host 'Next run server\copy_resourcepack.bat and press F3+T in Minecraft.'
        exit 2
    }

    Run-Batch (Join-Path $repo 'server\copy_resourcepack.bat')
    if (-not (Test-Path -LiteralPath (Join-Path $mc 'resourcepacks\UMVFX\pack.mcmeta'))) { throw 'Unified resource pack UMVFX was not built' }
    Write-Host 'Ready. In Minecraft press F3+T and use /mm test cast VFX_annihilation'
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
