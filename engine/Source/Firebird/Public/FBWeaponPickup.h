#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBWeapons.h"
#include "FBWeaponPickup.generated.h"

class AFirebirdCharacter;

// A weapon standing in a pillar of its rarity's colour. Walk over it with a free slot and it is
// yours; with full hands, look at it and press use to swap. What you drop stays there.
UCLASS()
class FIREBIRD_API AFBWeaponPickup : public AActor
{
    GENERATED_BODY()
public:
    AFBWeaponPickup();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static constexpr float Reach = 240.f;
    static constexpr int32 FreshSparks = 24;

    UPROPERTY(Replicated) FFBHeld Gun;
    bool IsReady() const { return !Gun.IsEmpty(); }
    void Fill(uint8 Kind, uint8 Rarity);               // host
    void Clear();                                      // host
    void Take(AFirebirdCharacter* By, bool bAsked);    // host
    float EmptyFor = 0.f;                              // host: seconds since it was taken

private:
    void Show();
    FFBHeld Shown;
    bool bFresh = true;      // the first to take it gets sparks with it; a dropped gun brings none
    float Clock = 0.f;
    UPROPERTY() USceneComponent* Turn;
    UPROPERTY() USceneComponent* Model = nullptr;
    UPROPERTY() TArray<class UStaticMeshComponent*> Ring;
    UPROPERTY() class UStaticMeshComponent* Beam;
    UPROPERTY() class UPointLightComponent* Light;
};

// Stocks the hall: the host places four pickups when a round begins, refills them every wave with
// better luck each time, and takes everything back when the round is over. It only watches AFBHall,
// so any map that runs a hall round has weapons with nothing to set up.
UCLASS()
class FIREBIRD_API UFBArmory : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UFBArmory, STATGROUP_Tickables); }
    virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

private:
    void Place();
    void Stock(AFBWeaponPickup* At, float Luck);
    UPROPERTY() TArray<AFBWeaponPickup*> Spots;
    TArray<uint8> Bag;       // every kind comes up once before any comes up twice
    int32 SeenWave = 0;
    bool bPlaced = false;
    float Think = 0.f;
};
