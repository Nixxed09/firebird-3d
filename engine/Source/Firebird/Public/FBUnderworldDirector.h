#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBConvoy.h"
#include "FBUnderworldDirector.generated.h"

class AFirebirdCharacter;

UENUM()
enum class EFBSyndicateOfferKind : uint8
{
    SafePassageBribe = 0, // Let the rolling bridge convoy pass for instant Sparks + Contraband
    MercenaryFlank   = 1, // Pay Sparks to deploy rival-faction street flankers mid-fight
    BlackMarketDrop  = 2, // Look the other way on tariffs -> Epic contraband gun drops nearby
    AntKinTruce      = 3, // Honor subterranean seals -> instant Bell Blaster charge + squad heal
    GrudgeUltimatum  = 4  // High Syndicate Grudge: pay tribute or face a mob hit-squad for bounty
};

USTRUCT()
struct FFBSyndicateOffer
{
    GENERATED_BODY()

    UPROPERTY() bool bActive = false;
    UPROPERTY() int32 OfferId = 0;
    UPROPERTY() EFBSyndicateOfferKind Kind = EFBSyndicateOfferKind::SafePassageBribe;
    UPROPERTY() FString BrokerName;
    UPROPERTY() FString Title;
    UPROPERTY() FString Pitch;
    UPROPERTY() FString AcceptTag;
    UPROPERTY() FString DeclineTag;
    UPROPERTY() FLinearColor Accent = FLinearColor(0.93f, 0.75f, 0.32f);
    UPROPERTY() float TimeLeft = 0.f;
    UPROPERTY() float Duration = 16.f;
    UPROPERTY() int32 SparkCost = 0;
    UPROPERTY() TObjectPtr<AFBSmugglerConvoy> TargetConvoy = nullptr;
};

// Replicated runtime Underworld Map Drama Director for Ashgate:
// 1. Dispatches physical Smuggler Caravans & Cartel Convoys rolling across bridges and avenues.
// 2. Pops timed live Syndicate Offers mid-battle (no menu pause needed!) that mutate live
//    faction grudges, spawn contraband drops, unleash rival flankers, or trigger vendettas.
// 3. Feeds live Street Wire events into FBWorldDrama and the [U] Underworld Ledger.
UCLASS()
class FIREBIRD_API AFBUnderworldDirector : public AActor
{
    GENERATED_BODY()
public:
    AFBUnderworldDirector();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static AFBUnderworldDirector* Get(UWorld* World);

    bool IsOfferActive() const { return ActiveOffer.bActive && ActiveOffer.TimeLeft > 0.f; }
    AFBSmugglerConvoy* GetActiveConvoy() const { return ActiveConvoy.Get(); }

    // Host: spawn a Smuggler Caravan or Cartel Convoy on this map's bridge/lane right now
    AFBSmugglerConvoy* SpawnConvoy(int32 ForceKind = -1, bool bSpawnEscorts = true);

    // Host: trigger a timed live Syndicate Offer mid-battle right now
    bool TriggerOffer(int32 ForceKind = -1);

    // Host: resolve the active Syndicate Offer when a player presses [Y] Accept or [N] Defy
    void ResolveOffer(AFirebirdCharacter* By, bool bAccept);

    // Host: shooting a hanging FBTreatyLantern shatters the local truce and erupts an instant 3-way shootout!
    bool BreakTruceAt(AFirebirdCharacter* By, const FVector& At, AActor* LanternActor);

    UPROPERTY(Replicated) FFBSyndicateOffer ActiveOffer;

    UFUNCTION(NetMulticast, Reliable) void Multi_Announce(const FString& Line, FLinearColor Color, bool bTelegraphSound);
    UFUNCTION(NetMulticast, Reliable) void Multi_ShatterTreatyLantern(FVector_NetQuantize At, AActor* LanternActor);

private:
    bool ShouldRunDrama() const;
    void BuildMapRoute(int32 RouteVariant, EFBConvoyKind& OutKind, EFBFaction& OutFaction, FString& OutFactionName,
                       FString& OutRivalGangName, FString& OutQuarterKey, FString& OutRouteName, FString& OutCargo,
                       FLinearColor& OutColor, TArray<FVector>& OutPoints, float& OutSpeed) const;
    void SpawnBridgeAmbush(const TArray<FVector>& RoutePoints, EFBFaction ConvoyFaction, const FString& RivalGangName, const FString& FactionName, const FString& RouteName) const;
    void DropNearPlayer(AFirebirdCharacter* By, uint8 MinRarity) const;
    void SpawnFactionSquad(AFirebirdCharacter* NearPlayer, EFBFaction SpawnFaction, int32 Count, bool bHoldFireOnPlayers) const;

    TWeakObjectPtr<AFBSmugglerConvoy> ActiveConvoy;
    float ConvoyCooldown = 11.f;
    float OfferCooldown = 18.f;
    float ConvoyOfferDelay = -1.f;
    int32 ConvoySerial = 0;
    int32 OfferSerial = 0;
};
