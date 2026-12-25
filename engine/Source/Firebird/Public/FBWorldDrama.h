#pragma once
#include "CoreMinimal.h"

// One live relationship / grudge edge between two Ashgate factions (loaded from ashgate-factions.json).
struct FFBFactionTension
{
    FString A;
    FString B;
    int32 Score = 0;      // -100 (blood feud) .. +100 (deal/alliance)
    FString State;
    FString Hook;
};

// Canonical bridge/lane Smuggler Caravan or Cartel Convoy route loaded from ashgate-factions.json.
struct FFBConvoyRouteDef
{
    FString Id;
    FString Map;
    FString District;
    FString Quarter;
    bool bCartel = true;
    bool bSyndicateTier = true;
    FString FactionName;
    FString RivalGangName;
    FString RouteName;
    FString Cargo;
    float Speed = 225.f;
    FLinearColor BannerColor = FLinearColor(0.84f, 0.30f, 0.24f);
    TArray<FVector> Waypoints;
};

// Canonical timed mid-battle Syndicate Offer loaded from ashgate-factions.json.
struct FFBSyndicateOfferDef
{
    FString Id;
    FString Kind;
    FString BrokerQuarter;
    FString BrokerName;
    FString Title;
    FString Pitch;
    FString AcceptTag;
    FString DeclineTag;
    int32 SparkCost = 0;
    float DurationSec = 16.f;
    int32 GrudgeAccept = 0;
    int32 GrudgeDecline = 0;
    int32 WatchAccept = 0;
    int32 WatchDecline = 0;
    int32 AntKinAccept = 0;
};

// Live persistent world simulation state driving Ashgate's probability-rolled Dispatch Board,
// 3-way rival turf wars, Underground Ant-Kin mood, and ripple consequences between shifts.
struct FFBWorldDramaState
{
    bool bLoaded = false;
    int32 ShiftNumber = 1;
    int32 CantonTrust = 10;
    int32 FireBrigadeTrust = 15;
    int32 WatchTrust = 15;
    int32 AntKinTrust = 0;          // > 0: Ant-Kin open tunnels/help; < 0: hostile in Stratum -1
    int32 SyndicateGrudge = 25;     // 0..100: higher raises chance of turf wars & mob retaliation
    int32 RebuilderReadiness = 35;  // 0..100: pressure toward the Great Fire
    int32 WaterPressure = 65;       // 0..100: canal fire-pumper supply
    int32 GoldFlow = 75;            // 0..100: harbor bullion traffic driving heist probability

    int32 HotContractIndex = 0;     // Probability-rolled breaking hotspot for this shift
    bool bTurfWarActive = true;     // True when rival crews actively fight each other during the contract
    FString Headline;               // Live Ashgate Telegraph banner on the Dispatch Board
    FString LastOutcomeNote;        // Ripple summary from the previous shift
    TArray<FFBFactionTension> Tensions;
    TArray<FFBConvoyRouteDef> ConvoyRoutes;
    TArray<FFBSyndicateOfferDef> SyndicateOffers;
    TArray<FString> RecentEvents;   // Live in-match Underworld Street Wire feed (shown in [U] ledger)
    int32 ConvoysIntercepted = 0;
    int32 ConvoysPassed = 0;
    int32 DealsCut = 0;
    int32 DealsDefied = 0;
    TSet<FString> ClearedContracts; // Persisted solved contracts unlocking Reckoner Conspiracy Clues in [U] Ledger
    TMap<FName, FName> FireStates;  // Persisted FBState:<node_id> phases across shifts & restarts
};

namespace FBWorldDrama
{
    FFBWorldDramaState& State();
    void EnsureLoaded();
    void SaveState();
    void LoadSavedState();
    void ResetState();
    void SetSavedFireState(FName NodeId, FName Phase);
    void ApplySavedFireStatesToWorld(UWorld* World);
    void RollNextShift(int32 SeedOverride = 0);
    void RecordOutcome(const FString& ContractId, bool bWon);
    void PushEvent(const FString& Line);
    void AdjustTension(const FString& FactionA, const FString& FactionB, int32 Delta);
    void RecordConvoyOutcome(const FString& FactionName, const FString& QuarterKey, bool bIntercepted, bool bBetrayed, bool bSafePassage);
    void RecordSyndicateDeal(const FString& BrokerName, const FString& DealTitle, bool bAccepted, int32 GrudgeDelta, int32 WatchDelta, int32 AntKinDelta);
    FString StatusLine();
}
