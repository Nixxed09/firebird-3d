# Run a qualifier slate or re-cut the verified results. No network publishing.
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]{1,18}$')][string]$Day,
    [ValidateSet('foundry','atlas','spire','fuse','vector','lantern')][string]$Feature='foundry',
    [ValidateSet('lane','sweep')][string]$Route='lane',
    [string]$Package,
    [switch]$Setup, [switch]$Stills, [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$league = Join-Path $root 'captures/league'
$studio = Join-Path $league 'studio/Scripts/python.exe'
$dest = Join-Path $league $Day
if ($Package) {
    if ($VerifyOnly) { throw 'Pack the challenge before the verification-only step.' }
    $Package = (Resolve-Path -LiteralPath $Package).Path
}
function Invoke-RivetStep {
    param([string]$Program,[string[]]$Parameters)
    & $Program @Parameters
    if ($LASTEXITCODE -ne 0) { throw "Rivet step failed ($LASTEXITCODE) $($Parameters -join ' ')" }
}
$process = [System.Diagnostics.Process]::GetCurrentProcess()
$startPriority = $process.PriorityClass
Push-Location $root
try {
    $process.PriorityClass = 'BelowNormal'
    if ($Setup) {
        if (!(Test-Path -LiteralPath $studio)) {
            Invoke-RivetStep python @('-m','venv',"$league/studio")
        }
        Invoke-RivetStep $studio @('-m','pip','install','kokoro-onnx==0.6.1','av==15.1.0','faster-whisper==1.2.1','soundfile','scipy','Pillow')
        Invoke-RivetStep $studio @('-m','pip','check')
        New-Item -ItemType Directory -Force "$league/models" | Out-Null
        foreach ($file in 'kokoro-v1.0.onnx','voices-v1.0.bin') {
            $target = "$league/models/$file"
            if (!(Test-Path -LiteralPath $target)) {
                Invoke-RivetStep curl.exe @('-fLsS','--retry','2','-o',"$target.part","https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$file")
                Move-Item -LiteralPath "$target.part" -Destination $target
            }
        }
    }
    if (!(Test-Path -LiteralPath $studio)) { throw 'Run with -Setup once for local voices and media checks.' }
    if (!$VerifyOnly) {
        if (!(Test-Path -LiteralPath "$dest/table.json")) {
            Invoke-RivetStep $studio @('-I','tools/rivet.py','season',$Day,'--route',$Route)
        }
        if ($Package) {
            Invoke-RivetStep $studio @('-I','tools/rivet_pack.py',$Package,$Day)
        }
        $shoot = @('-I','tools/rivet_show.py',$Day,'--feature',$Feature)
        Invoke-RivetStep $studio ($shoot + @('--stills'))
        if ($Stills) { Write-Output "$dest/board.jpg"; return }
        Invoke-RivetStep $studio $shoot
    }
    Invoke-RivetStep $studio @('-I','tools/rivet_review.py',$Day)
    Write-Output "$dest/index.html"
} finally {
    Pop-Location
    $process.PriorityClass = $startPriority
}
