#pragma once
#include "CoreMinimal.h"

// One stage of a Living-Port Contract mission (docs/CAMPAIGN_DESIGN.md).
// Stage 0 can be a calm everyday routine beat (Foes = 0, HoldSec = 0) before trouble breaks out;
// combat stages pair tactical guards with a 3D hold/rescue/valve/vault zone on the district map.
struct FFBContractStage
{
    const TCHAR* Goal;          // Top HUD objective banner
    const TCHAR* Marker;        // Short 3D world marker label
    const TCHAR* ActionVerb;    // Shown while standing inside the objective ring (e.g. "RESCUING")
    FVector At;                 // 3D world position of the objective
    float Radius;               // Trigger / hold radius in cm
    float HoldSec;              // 0 = instant reach trigger; >0 = seconds to hold inside zone
    int32 Foes;                 // Base enemies for 1 player (0 = calm routine beat)
    int32 Level;                // 1..3 enemy skill & roster tier
    const TCHAR* Radio;         // Primary character radio line when the stage begins
    const TCHAR* FollowUpRadio = nullptr; // Optional 2nd-beat character reply or Reckoner hijack
};

// One playable Port Contract (Solo or 1-4 player LAN Co-op) running directly on an Ashgate district map.
struct FFBContractDef
{
    const TCHAR* Id;            // Short action suffix ("canton", "bank", "fire", "harbor")
    const TCHAR* Name;          // Menu title
    const TCHAR* Tag;           // Right-hand badge on the Dispatch Board
    const TCHAR* Summary;       // Dispatch Board briefing line
    const TCHAR* Map;           // Unreal map asset path
    const TCHAR* FireNodeId;    // Optional ashgate-fire-states.json node driven live (intact->burning->charred->restored_guild)
    const TCHAR* VictoryTitle;  // Post-mission victory banner
    const TCHAR* BossRadio;     // Ally radio dispatch when the climax boss arrives
    const TCHAR* ReckonerBossRadio; // Cold Reckoner ledger interruption queued right after BossRadio
    const TCHAR* EpilogueRadio;     // Quiet, warm post-boss cool-down line on victory (Talk Director loud->quiet->warm end)
    const TCHAR* ArtifactName;      // Physical conspiracy object tracked in [U] Custody Timeline (AT LARGE -> TRACED -> RECOVERED)
    const TCHAR* ChronicleHeadline; // Post-mission Ashgate Chronicle front-page aftermath headline
    const TCHAR* LedgerClue;        // Numbered Reckoner conspiracy clue revealed on contract victory
    FVector BossAt;             // Climax boss spawn location
    uint8 BossKind;             // 0 = ForgeTitan, 1 = IronColossus, 2 = BellGiant
    uint8 PrimaryFaction;       // 0 = Rebuilder, 1 = StreetCrew, 2 = Syndicate, 3 = AntKin
    uint8 RivalFaction;         // Rival crew spawning during 3-way Turf Wars / tunnel clashes
    TArray<FFBContractStage> Stages;
};

// One dynamic Neighbor-Memory Callback (One Year on Linden Street pattern -> FBWorldDrama):
// Fired in Act III (greatfire) when the player's real recorded history matches TriggerKey.
struct FFBMemoryCallbackDef
{
    const TCHAR* Id;            // Cue suffix -> radio_mem_<Id>
    int32 StageSlot;            // 0..3 = contract stage; 100 = boss finale
    const TCHAR* TriggerKey;    // "cleared_fire", "cleared_canton", "convoys_2", "cleared_antkin", "deals_cut", "grudge_high"
    const TCHAR* Radio;         // Spoken memory callback grounded in what the player actually did
};

namespace FBContracts
{
    int32 Count();
    int32 ClampIndex(int32 Index);
    const FFBContractDef& Get(int32 Index);
    int32 FindById(const FString& Id);
    const TArray<FFBMemoryCallbackDef>& MemoryCallbacks();
}
