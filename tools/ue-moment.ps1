# Spawn or LIVE hot-warp Phoenix straight into any exact game moment for instant playtesting!
#
# Examples:
#   .\tools\ue-moment.ps1 sunken_stairs
#   .\tools\ue-moment.ps1 twin_night
#   .\tools\ue-moment.ps1 -Spot "0,-1480,-1140,-90,-20" -Map /Game/Firebird/Maps/L_TownSubwayDay -Hour night -Label "SUNKEN VAULT"
#
# If FIREBIRD is already open, this writes engine\Saved\live-moment.txt and warps the running game
# in-place (~0.3 s, even switching maps inside the same window with zero relaunch!).
# If FIREBIRD is not open, it launches directly into the moment with menus skipped.
param(
    [Parameter(Position = 0)][string]$Moment = "",
    [string]$Map = "",
    [string]$Spot = "",
    [string]$Hour = "",
    [string]$Label = "",
    [int]$Weapon = -1,
    [int]$ResX = 1600,
    [int]$ResY = 900
)
. "$PSScriptRoot\ue-common.ps1"

$MomentMaps = @{
    "market_hound"   = "/Game/Firebird/Maps/L_TownDawn"
    "subway_dawn"    = "/Game/Firebird/Maps/L_TownSubwayDay"
    "subway_day"     = "/Game/Firebird/Maps/L_TownSubwayDay"
    "subway_dusk"    = "/Game/Firebird/Maps/L_TownSubwayDay"
    "subway_night"   = "/Game/Firebird/Maps/L_TownSubwayDay"
    "sunken_stairs"  = "/Game/Firebird/Maps/L_TownSubwayDay"
    "sunken_gallery" = "/Game/Firebird/Maps/L_TownSubwayDay"
    "sunken_vault"   = "/Game/Firebird/Maps/L_TownSubwayDay"
    "twin_dawn"      = "/Game/Firebird/Maps/L_TownTwinDay"
    "twin_day"       = "/Game/Firebird/Maps/L_TownTwinDay"
    "twin_dusk"      = "/Game/Firebird/Maps/L_TownTwinDay"
    "twin_night"     = "/Game/Firebird/Maps/L_TownTwinDay"
    "canton_day"     = "/Game/Firebird/Maps/L_TownCantonDay"
    "canton_night"   = "/Game/Firebird/Maps/L_TownCantonDay"
    "harbor_day"     = "/Game/Firebird/Maps/L_TownHarborDay"
    "harbor_night"   = "/Game/Firebird/Maps/L_TownHarborDay"
    "barcelona_dawn" = "/Game/Firebird/Maps/L_BarcelonaPlaca"
    "barcelona_day"  = "/Game/Firebird/Maps/L_BarcelonaPlaca"
    "barcelona_dusk" = "/Game/Firebird/Maps/L_BarcelonaPlaca"
    "barcelona_night"= "/Game/Firebird/Maps/L_BarcelonaPlaca"
}

# Dynamically load moments from data-driven level manifests (Content/Firebird/Data/Levels/*.json)
$levelsDir = Join-Path $FBRoot "engine\Content\Firebird\Data\Levels"
if (Test-Path -LiteralPath $levelsDir) {
    foreach ($jf in Get-ChildItem -LiteralPath $levelsDir -Filter '*.json' -File -ErrorAction SilentlyContinue) {
        try {
            $lvl = Get-Content -Raw -LiteralPath $jf.FullName | ConvertFrom-Json
            if ($lvl.map_path -and $lvl.moments) {
                foreach ($m in $lvl.moments) {
                    if ($m.name) { $MomentMaps[$m.name.ToLower()] = $lvl.map_path }
                }
            }
        } catch {}
    }
}

if (!$Map -and $Moment -and $MomentMaps.ContainsKey($Moment.ToLower())) {
    $Map = $MomentMaps[$Moment.ToLower()]
}
if (!$Map) { $Map = "/Game/Firebird/Maps/L_TownSubwayDay" }

$parts = @()
if ($Moment) { $parts += "moment=$Moment" }
if ($Map)    { $parts += "map=$Map" }
if ($Spot)   { $parts += "spot=$Spot" }
if ($Hour)   { $parts += "hour=$Hour" }
if ($Weapon -ge 0) { $parts += "weapon=$Weapon" }
if ($Label)  { $parts += "label=`"$Label`"" }
$spec = ($parts -join " ").Trim()
if (!$spec) { throw "Provide a -Moment name (e.g. sunken_stairs, twin_night) or -Spot x,y,z,yaw,pitch" }

# Check if Firebird is already running on this project — if so, hot-warp LIVE without restarting!
$running = Get-FBProcesses
if ($running.Count -gt 0) {
    $savedDir = Join-Path $FBRoot "engine\Saved"
    New-Item -ItemType Directory -Force -Path $savedDir | Out-Null
    $liveFile = Join-Path $savedDir "live-moment.txt"
    Set-Content -Path $liveFile -Value $spec -Encoding UTF8
    Write-Output "FB_MOMENT_HOTWARP $spec"
    return
}

$extra = @()
if ($Moment -eq 'market_hound') { $extra += '-DisablePlugins=NiagaraToolsets' }
if ($Moment) { $extra += "-FBMoment=$Moment" }
if ($Spot)   { $extra += "-FBSpot=$Spot" }
if ($Hour)   { $extra += "-FBHour=$Hour" }
if ($Label)  { $extra += "-FBLabel=$Label" }
& (Join-Path $PSScriptRoot "ue-play.ps1") -Map $Map -ResX $ResX -ResY $ResY -NoRecord -ExtraArgs $extra
Write-Output "FB_MOMENT_LAUNCH $spec"
