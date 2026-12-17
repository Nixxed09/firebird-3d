#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBBellkeeper.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;

// The bell officer: a Rebuilder in a greatcoat and a brass fire helmet, with a bell on a staff. Throws nothing.
// It hangs back, out of your sight if it can, and runs if you come for it. Every few seconds it
// rings the bell (a 0.8 s tell: it draws back its mallet and swings up, the seams flare) and
// wards up to three Hollows near it. A ward is a crimson ring at the waist.
// Sparks do a quarter of their damage to a warded Hollow; one Ember Fist
// cracks the ward. Free the Bellkeeper and every ward it holds falls.
//
// It turns a wave into a choice: dive for the keeper, or punch through.
UCLASS()
class FIREBIRD_API AFBBellkeeper : public AHollow
{
    GENERATED_BODY()

public:
    AFBBellkeeper();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static constexpr int32 MaxWards = 3;
    static constexpr float WardTime = 7.f;
    static constexpr float WardEvery = 5.5f;
    static constexpr float WardRange = 1500.f;
    static constexpr float SparkScale = .25f;

    // host: how much of a spark's damage reaches this Hollow (1 when unwarded)
    static float WardScale(const AHollow* H);
    // host: an Ember Fist landed on a warded Hollow
    static void BreakWard(AHollow* H);

    UPROPERTY(Replicated) TArray<TObjectPtr<AHollow>> Warded;
    int32 WardsBroken = 0;   // host: wards cracked by an Ember Fist

    UFUNCTION(NetMulticast, Reliable) void Multi_Toll(int32 Count);
    UFUNCTION(NetMulticast, Unreliable) void Multi_WardBroken(FVector_NetQuantize At);

protected:
    virtual void Think(float DeltaSeconds) override;
    virtual FFBBody Body() const override
    {
        if (PeopleMade()) return { TEXT("SK_FB_Officer"), TEXT("Officer"), FLinearColor::Black, 2.29f, 2.13f, TEXT("/Game/FirebirdMen"), true };
        return { TEXT("SK_FB_Keeper"), TEXT("Keeper"), FLinearColor(.9f, .04f, .06f), 1.44f, .89f };
    }
    virtual bool HoldsEmber() const override { return false; }

private:
    void Toll();
    bool HasSomethingToWard() const;

    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rings;
    UPROPERTY() UMaterialInstanceDynamic* WardMat = nullptr;
    float WardT = 0.f;
    float RingUnit = 100.f;
    float HideAgainT = 0.f;
    FVector Post = FVector::ZeroVector;   // host: where it has chosen to stand
};
