// Where a shot lands on a Hollow.
//
// The movement capsule is only for walking into things. A shot is tested against
// capsules strung between the animated bones, so it has to touch the body you see:
// between the legs is a miss, the mask is a weak spot, and a raised ember can be
// burst in the hand that holds it. `fb.ShowHitZones 1` draws them (not in Shipping).
#include "Hollow.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "EngineUtils.h"

static TAutoConsoleVariable<int32> CVarShowHitZones(TEXT("fb.ShowHitZones"), 0, TEXT("Draw the shapes shots are tested against."));

namespace FBZone
{
    const FName Head(TEXT("head")), Body(TEXT("body")), Arm(TEXT("arm")), Leg(TEXT("leg")), Ember(TEXT("ember"));
    struct FDef { const TCHAR* A; const TCHAR* B; float Extend; float Radius; const FName* Part; };
    // Extend pushes the far end past bone B, along A to B. Centimetres at scale 1.
    const FDef Walker[] = {
        { TEXT("neck"), TEXT("head"), 17.f, 14.f, &Head },
        { TEXT("pelvis"), TEXT("chest"), 0.f, 20.f, &Body },
        { TEXT("chest"), TEXT("neck"), -6.f, 24.f, &Body },
        { TEXT("upper_arm_L"), TEXT("upper_arm_R"), 4.f, 17.f, &Body },
        { TEXT("upper_arm_L"), TEXT("forearm_L"), 0.f, 12.f, &Arm },
        { TEXT("upper_arm_R"), TEXT("forearm_R"), 0.f, 12.f, &Arm },
        { TEXT("forearm_L"), TEXT("hand_L"), 18.f, 12.f, &Arm },
        { TEXT("forearm_R"), TEXT("hand_R"), 18.f, 12.f, &Arm },
        { TEXT("thigh_L"), TEXT("shin_L"), 0.f, 13.f, &Leg },
        { TEXT("thigh_R"), TEXT("shin_R"), 0.f, 13.f, &Leg },
        { TEXT("shin_L"), TEXT("foot_L"), 6.f, 11.f, &Leg },
        { TEXT("shin_R"), TEXT("foot_R"), 6.f, 11.f, &Leg },
    };
    const FDef Beast[] = {
        { TEXT("neck"), TEXT("head"), 30.f, 15.f, &Head },
        { TEXT("pelvis"), TEXT("chest"), 0.f, 21.f, &Body },
        { TEXT("chest"), TEXT("neck"), 0.f, 22.f, &Body },
        { TEXT("fore_upper_L"), TEXT("fore_lower_L"), 0.f, 11.f, &Leg },
        { TEXT("fore_upper_R"), TEXT("fore_lower_R"), 0.f, 11.f, &Leg },
        { TEXT("fore_lower_L"), TEXT("fore_foot_L"), 6.f, 9.f, &Leg },
        { TEXT("fore_lower_R"), TEXT("fore_foot_R"), 6.f, 9.f, &Leg },
        { TEXT("hind_upper_L"), TEXT("hind_lower_L"), 0.f, 12.f, &Leg },
        { TEXT("hind_upper_R"), TEXT("hind_lower_R"), 0.f, 12.f, &Leg },
        { TEXT("hind_lower_L"), TEXT("hind_foot_L"), 6.f, 9.f, &Leg },
        { TEXT("hind_lower_R"), TEXT("hind_foot_R"), 6.f, 9.f, &Leg },
    };
}

void AHollow::HitZones(TArray<FFBHitZone, TInlineAllocator<16>>& Out) const
{
    const USkeletalMeshComponent* M = GetMesh();
    const float Size = GetActorScale3D().Z;
    if (M && M->GetSkeletalMeshAsset() && M->GetBoneIndex(TEXT("head")) != INDEX_NONE)
    {
        const bool bBeast = M->GetBoneIndex(TEXT("fore_upper_L")) != INDEX_NONE;
        for (const FBZone::FDef& D : bBeast ? MakeArrayView(FBZone::Beast) : MakeArrayView(FBZone::Walker))
        {
            if (M->GetBoneIndex(D.A) == INDEX_NONE || M->GetBoneIndex(D.B) == INDEX_NONE) continue;
            FFBHitZone Z;
            Z.A = M->GetBoneLocation(D.A);
            Z.B = M->GetBoneLocation(D.B);
            Z.B += (Z.B - Z.A).GetSafeNormal() * D.Extend * Size;
            Z.Radius = D.Radius * Size * ZoneBulk;
            Z.Part = *D.Part;
            // The cross-shoulder capsule spans both arms but belongs to the chest.
            const bool bShoulders = Z.Part == FBZone::Body && FName(D.A) == TEXT("upper_arm_L");
            Z.Anchor = M->GetBoneIndex(bShoulders ? TEXT("chest") : Z.Part == FBZone::Head ? D.B : D.A);
            Out.Add(Z);
        }
        if (HoldsEmber())
        {
            FFBHitZone Z;
            Z.A = Z.B = EmberHand();
            Z.Radius = 17.f * Size;
            Z.Part = FBZone::Ember;
            Out.Add(Z);
        }
    }
    if (Out.IsEmpty())   // no art: the capsule is the body
    {
        const UCapsuleComponent* C = GetCapsuleComponent();
        const FVector Up(0, 0, C->GetScaledCapsuleHalfHeight_WithoutHemisphere());
        FFBHitZone Z;
        Z.A = GetActorLocation() - Up; Z.B = GetActorLocation() + Up;
        Z.Radius = C->GetScaledCapsuleRadius(); Z.Part = FBZone::Body;
        Out.Add(Z);
    }
}

FVector AHollow::EmberHand() const
{
    const USkeletalMeshComponent* M = GetMesh();
    if (!M || M->GetBoneIndex(TEXT("hand_R")) == INDEX_NONE) return GetActorLocation() + GetActorForwardVector() * 50.f + FVector(0, 0, 70);
    if (M->GetBoneIndex(TEXT("tip")) != INDEX_NONE) return M->GetBoneLocation(TEXT("tip"));   // the torch head, or the muzzle
    const FVector Wrist = M->GetBoneLocation(TEXT("hand_R"));
    return Wrist + (Wrist - M->GetBoneLocation(TEXT("forearm_R"))).GetSafeNormal() * 20.f * GetActorScale3D().Z;
}

bool AHollow::TraceBody(const FVector& From, const FVector& To, float Radius, FHitResult& Out) const
{
    TArray<FFBHitZone, TInlineAllocator<16>> Zones;
    HitZones(Zones);
    const FVector Dir = (To - From).GetSafeNormal();
    const double Length = (To - From).Size();
    double Best = BIG_NUMBER;
    for (const FFBHitZone& Z : Zones)
    {
        FVector OnShot, OnBone;
        FMath::SegmentDistToSegmentSafe(From, To, Z.A, Z.B, OnShot, OnBone);
        const double Gap = FVector::Dist(OnShot, OnBone);
        if (Gap > Z.Radius + Radius) continue;
        // a shot that only brushes past within its own thickness still counts, but a solid touch on
        // another part wins, and a held ember always wins: it sits in front of the hand
        double Along = FVector::DotProduct(OnShot - From, Dir) - FMath::Sqrt(FMath::Max(0.0, FMath::Square(double(Z.Radius)) - Gap * Gap));
        if (Gap > Z.Radius) Along += 25.0;
        if (Z.Part == FBZone::Ember) Along -= 60.0;
        if (Along >= Best) continue;
        Best = Along;
        const FVector Skin = OnBone + (OnShot - OnBone).GetSafeNormal() * FMath::Min(Gap, double(Z.Radius));
        Out.ImpactPoint = Gap < Z.Radius ? From + Dir * FMath::Clamp(Along + (Z.Part == FBZone::Ember ? 60.0 : 0.0), 0.0, Length) : Skin;
        Out.ImpactNormal = (Out.ImpactPoint - OnBone).GetSafeNormal();
        Out.BoneName = Z.Part;
        Out.Item = Z.Anchor;  // BoneName stays the gameplay zone, Item identifies the animated bone.
    }
    if (Best == BIG_NUMBER) return false;
    Out.bBlockingHit = true;
    Out.Location = Out.ImpactPoint;
    Out.Normal = Out.ImpactNormal;
    Out.Distance = FVector::Dist(From, Out.ImpactPoint);
    Out.HitObjectHandle = FActorInstanceHandle(const_cast<AHollow*>(this));
    Out.Component = GetCapsuleComponent();
    return true;
}

bool AHollow::TraceBodies(UWorld* World, const FVector& From, const FVector& To, float Radius, FHitResult& Out)
{
    bool bAny = false;
    const double Length = FVector::Dist(From, To);
    for (TActorIterator<AHollow> It(World); It; ++It)
    {
        if (!It->IsAlive()) continue;
        // a cheap reject before reading any bones
        const float Reach = It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 1.6f + Radius;
        if (FMath::PointDistToSegment(It->GetActorLocation(), From, To) > Reach) continue;
        FHitResult Hit;
        if (!It->TraceBody(From, To, Radius, Hit) || Hit.Distance > Length + Radius) continue;
        if (!bAny || Hit.Distance < Out.Distance) { Out = Hit; bAny = true; }
    }
    return bAny;
}

bool AHollow::IsWeakSpot(const FHitResult& Hit, const FVector& ShotDir) const
{
    return Hit.GetActor() == this && (Hit.BoneName == FBZone::Head || Hit.BoneName == FBZone::Ember);
}

void AHollow::DrawHitZones() const
{
#if ENABLE_DRAW_DEBUG
    if (!CVarShowHitZones.GetValueOnGameThread()) return;
    TArray<FFBHitZone, TInlineAllocator<16>> Zones;
    HitZones(Zones);
    for (const FFBHitZone& Z : Zones)
    {
        const FColor C = Z.Part == FBZone::Head ? FColor::Red : Z.Part == FBZone::Ember ? FColor::Yellow : Z.Part == FBZone::Body ? FColor::Green : FColor::Cyan;
        const FVector Axis = Z.B - Z.A;
        DrawDebugCapsule(GetWorld(), (Z.A + Z.B) * .5, Axis.Size() * .5 + Z.Radius, Z.Radius,
            Axis.IsNearlyZero() ? FQuat::Identity : FRotationMatrix::MakeFromZ(Axis).ToQuat(), C, false, -1.f, SDPG_Foreground, .6f);
    }
#endif
}
