#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Hollow.h"
#include "FBConvoy.generated.h"

class UBoxComponent;
class USceneComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class AFirebirdCharacter;

UENUM()
enum class EFBConvoyKind : uint8
{
    SmugglerCaravan = 0, // Dyed-canvas silk/spice/copper-coil wagon (StreetCrew / Tong / Consortium)
    CartelConvoy = 1     // Iron-plated armored bullion & contraband wain (Syndicate / Cartel)
};

// A physical 1890s Ashgate Smuggler Caravan or Cartel Convoy rolling across the map's bridges
// and avenues (TRUE_EARTH_CULTURAL_BIOMES_AND_UNDERWORLD.md). Zero neon: aged walnut timber,
// riveted wrought iron, burnished brass bands, dyed cloth canopy/pennant, rotating spoked wheels,
// and real warm lantern firelight. Shoot it open to seize contraband weapons & spike faction grudges,
// or cut a timed Safe Passage deal with its Syndicate broker mid-battle!
UCLASS()
class FIREBIRD_API AFBSmugglerConvoy : public AActor
{
    GENERATED_BODY()
public:
    AFBSmugglerConvoy();

    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    // Host: configure route, faction identity, cargo, and escorts right after spawning
    void Configure(EFBConvoyKind InKind, EFBFaction InFaction, const FString& InFactionName,
                   const FString& InQuarterKey, const FString& InRouteName, const FString& InCargoLabel,
                   const FLinearColor& InBannerColor, const TArray<FVector>& InRoute, float InSpeed = 245.f,
                   bool bSpawnEscorts = true);

    // Host: apply gunfire or blast damage; returns true if the convoy just cracked open
    bool TakeConvoyDamage(float Amount, const FVector& HitAt, AFirebirdCharacter* By);

    // Host: Syndicate Safe Passage deal accepted (turns convoy gold-lantern truce)
    void SetSafePassageTruce(bool bEnabled);

    // Host: Syndicate bribe refused -> Marshal's Bounty doubles the loot payout
    void SetMarshalBounty(bool bEnabled);

    bool IsActiveConvoy() const { return !bIntercepted && !bCompleted; }
    float HealthFraction() const { return MaxHp > 0.f ? FMath::Clamp(Hp / MaxHp, 0.f, 1.f) : 0.f; }
    float RouteProgress() const { return RouteLength > 1.f ? FMath::Clamp(DistanceTraveled / RouteLength, 0.f, 1.f) : 0.f; }

    UPROPERTY(ReplicatedUsing = OnRep_VisualConfig) EFBConvoyKind ConvoyKind = EFBConvoyKind::CartelConvoy;
    UPROPERTY(Replicated) EFBFaction Faction = EFBFaction::Syndicate;
    UPROPERTY(Replicated) FString FactionName = TEXT("La Mano d'Ambra");
    UPROPERTY(Replicated) FString QuarterKey = TEXT("venetian");
    UPROPERTY(Replicated) FString RouteName = TEXT("CANAL BRIDGE");
    UPROPERTY(Replicated) FString CargoLabel = TEXT("GOLD BULLION");
    UPROPERTY(ReplicatedUsing = OnRep_VisualConfig) FLinearColor BannerColor = FLinearColor(0.84f, 0.30f, 0.28f);

    UPROPERTY(Replicated) float Hp = 220.f;
    UPROPERTY(Replicated) float MaxHp = 220.f;
    UPROPERTY(ReplicatedUsing = OnRep_State) bool bTruce = false;
    UPROPERTY(Replicated) bool bMarshalBounty = false;
    UPROPERTY(ReplicatedUsing = OnRep_State) bool bIntercepted = false;
    UPROPERTY(Replicated) bool bCompleted = false;
    UPROPERTY(Replicated) float DistanceTraveled = 0.f;
    UPROPERTY(Replicated) float RouteLength = 1.f;

    UFUNCTION(NetMulticast, Unreliable) void Multi_HitFx(FVector_NetQuantize At);
    UFUNCTION(NetMulticast, Reliable) void Multi_CrackFx(FVector_NetQuantize At, bool bBetrayed);

private:
    UFUNCTION() void OnRep_VisualConfig();
    UFUNCTION() void OnRep_State();

    void BuildVisuals();
    void UpdateLanternState();
    void SpawnEscorts();
    void SpawnContrabandDrop();
    bool SampleGround(const FVector& Pos, float& OutZ) const;

    UPROPERTY() USceneComponent* ChassisRoot = nullptr;
    UPROPERTY() USceneComponent* VisualRoot = nullptr;
    UPROPERTY() UBoxComponent* HitHull = nullptr;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> WheelPivots;
    UPROPERTY() UPointLightComponent* ForeLantern = nullptr;
    UPROPERTY() UPointLightComponent* RearLantern = nullptr;

    TArray<FVector> Route;
    int32 WaypointIndex = 1;
    float RollSpeed = 245.f;
    float RollPhase = 0.f;
    float DustTimer = 0.f;
    float WreckAge = 0.f;
    float SmoothedZ = 0.f;
    float SmoothedPitch = 0.f;
    bool bHasGroundZ = false;
    bool bBuiltVisuals = false;
    FVector LastPos = FVector::ZeroVector;
    TArray<TWeakObjectPtr<AHollow>> Escorts;
};
