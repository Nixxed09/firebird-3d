#include "FBBellkeeper.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FirebirdCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

AFBBellkeeper::AFBBellkeeper()
{
    ShellTint = FLinearColor(.16f, .165f, .21f);   // cool slate
    MaxHp = 64.f;
    CrackBelow = 22.f;
    CrackTime = 3.f;
    WindupTime = .8f;
    Speed = 260.f;
    WakeRange = 3200.f;
    GetCapsuleComponent()->InitCapsuleSize(52.f, 128.f);
}

void AFBBellkeeper::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBBellkeeper, Warded);
}

void AFBBellkeeper::BeginPlay()
{
    Super::BeginPlay();
    AttackCooldown = 2.5f;   // the first toll comes after the wave has arrived
    if (bArtShell)
    {
        GetMesh()->SetRelativeScale3D(FVector(1.4f));
    }
    USceneComponent* Root = GetCapsuleComponent();
    // the bell it carries, hung above its head: its mark at any distance
    if (UStaticMesh* BellMesh = FBArt::Mesh(TEXT("SM_FB_Bell")))
    {
        const float H = FMath::Max(1.f, 2.f * float(BellMesh->GetBounds().BoxExtent.Z));
        Bell = FB::AddPart(this, Root, TEXT("KeeperBell"), FVector(100.f * 90.f / H), FVector(10, 0, 185), FB::MakeSurface(this, FB::Brass, .4f, .35f, 1.f), BellMesh);
    }
    // ward rings: hidden until the bell rings, then placed on the warded Hollows
    if (UStaticMesh* Ring = FBArt::Mesh(TEXT("SM_FB_ResonanceRing")))
    {
        RingUnit = FMath::Max(1.f, float(Ring->GetBounds().BoxExtent.X));
        WardMat = FB::MakeGlow(this, FB::Crimson, 4.f);
        for (int32 i = 0; i < MaxWards; ++i)
        {
            UStaticMeshComponent* C = FB::AddPart(this, Root, *FString::Printf(TEXT("WardRing%d"), i), FVector(7000.f / RingUnit), FVector::ZeroVector, WardMat, Ring);
            C->SetUsingAbsoluteLocation(true);
            C->SetUsingAbsoluteRotation(true);
            C->SetCastShadow(false);
            C->SetVisibility(false);
            Rings.Add(C);
        }
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT spawn kind=bellkeeper"));
}

float AFBBellkeeper::WardScale(const AHollow* H)
{
    if (!H) return 1.f;
    for (TActorIterator<AFBBellkeeper> It(H->GetWorld()); It; ++It)
        if (It->IsAlive() && It->Warded.Contains(H)) return SparkScale;
    return 1.f;
}

void AFBBellkeeper::BreakWard(AHollow* H)
{
    if (!H) return;
    for (TActorIterator<AFBBellkeeper> It(H->GetWorld()); It; ++It)
        if (It->Warded.Remove(H))
        {
            ++It->WardsBroken;
            It->Multi_WardBroken(H->GetActorLocation());
            It->ForceNetUpdate();
            UE_LOG(LogFirebird, Display, TEXT("FB_EVENT ward_broken"));
        }
}

bool AFBBellkeeper::HasSomethingToWard() const
{
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        if (*It != this && It->IsAlive() && !It->IsA<AFBBellkeeper>() && !Warded.Contains(*It)
            && FVector::Dist(It->GetActorLocation(), GetActorLocation()) < WardRange) return true;
    return false;
}

void AFBBellkeeper::Toll()
{
    // ward the nearest Hollows that are not already warded by this bell
    TArray<AHollow*> Near;
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        if (*It != this && It->IsAlive() && !It->IsA<AFBBellkeeper>()
            && FVector::Dist(It->GetActorLocation(), GetActorLocation()) < WardRange) Near.Add(*It);
    const FVector Me = GetActorLocation();
    Near.Sort([Me](const AHollow& A, const AHollow& B) { return FVector::DistSquared(A.GetActorLocation(), Me) < FVector::DistSquared(B.GetActorLocation(), Me); });
    Warded.Reset();
    for (AHollow* H : Near) { if (Warded.Num() >= MaxWards) break; Warded.Add(H); }
    if (Warded.IsEmpty()) return;   // they fell during the tell: the bell stays silent
    WardT = WardTime;
    Multi_Toll(Warded.Num());
    ForceNetUpdate();
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT bell_ward n=%d"), Warded.Num());
}

void AFBBellkeeper::Think(float Dt)
{
    // wards fade, and a freed or broken Hollow drops out of the bell's hold
    if (WardT > 0.f)
    {
        WardT -= Dt;
        const int32 Before = Warded.Num();
        Warded.RemoveAll([](const TObjectPtr<AHollow>& H) { return !IsValid(H) || !H->IsAlive(); });
        if (WardT <= 0.f) Warded.Reset();
        if (Warded.Num() != Before) ForceNetUpdate();
    }

    float Dist = 0.f;
    AFirebirdCharacter* P = NearestPlayer(Dist);
    if (!P) return;
    const FVector To = P->GetActorLocation() - GetActorLocation();
    const FVector Dir = FVector(To.X, To.Y, 0.f).GetSafeNormal();
    const bool bSees = Sees(P);
    SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Dir.Rotation().Yaw, 0), Dt, 4.f));

    switch (State)
    {
    case EHollowState::Idle:
        if (Dist < WakeRange && bSees) { bAwake = true; State = EHollowState::Chase; }
        break;

    case EHollowState::Chase:
    {
        // keep to the back line: far enough to be hard to reach, close enough to be seen
        StrafeT -= Dt;
        if (StrafeT <= 0.f) { StrafeT = FMath::FRandRange(1.5f, 2.5f); StrafeDir = FMath::RandBool() ? 1.f : -1.f; }
        FVector Move;
        if (Dist < 1250.f) Move = -Dir;
        else if (Dist > 1900.f || !bSees) Move = Dir;
        else Move = FVector::CrossProduct(Dir, FVector::UpVector) * StrafeDir * .6f;
        AddMovementInput(Move);
        AttackCooldown -= Dt;
        if (AttackCooldown <= 0.f && !bHoldFire && HasSomethingToWard())
        {
            State = EHollowState::Windup;
            WindupT = 0.f;
            GetCharacterMovement()->StopMovementImmediately();
        }
        break;
    }

    case EHollowState::Windup:
        WindupT += Dt;
        if (WindupT >= WindupTime)
        {
            Toll();
            State = EHollowState::Chase;
            WindupT = 0.f;
            AttackCooldown = WardEvery;
        }
        break;

    case EHollowState::Cracked:
        CrackT -= Dt;
        if (CrackT <= 0.f) { State = EHollowState::Chase; AttackCooldown = 1.5f; }
        break;

    default: break;
    }
}

void AFBBellkeeper::Tick(float Dt)
{
    Super::Tick(Dt);
    if (IsActorBeingDestroyed()) return;
    const bool bAlive = IsAlive();
    // the bell swings through the tell and keeps ringing a moment after
    SwingT = State == EHollowState::Windup ? 1.f : FMath::Max(0.f, SwingT - Dt * 1.2f);
    if (Bell)
    {
        const float Swing = 28.f * SwingT * FMath::Sin(GetWorld()->GetTimeSeconds() * 14.f);
        Bell->SetRelativeRotation(FRotator(Swing, 0.f, 0.f));
        Bell->SetVisibility(bAlive);
    }
    const float Pulse = .5f + .5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f);
    if (WardMat) WardMat->SetScalarParameterValue(TEXT("Emissive"), 3.f + 3.f * Pulse);
    for (int32 i = 0; i < Rings.Num(); ++i)
    {
        AHollow* H = bAlive && Warded.IsValidIndex(i) ? Warded[i].Get() : nullptr;
        const bool bShow = IsValid(H) && H->IsAlive();
        Rings[i]->SetVisibility(bShow);
        if (!bShow) continue;
        Rings[i]->SetWorldLocation(H->GetActorLocation() - FVector(0, 0, 10));
        Rings[i]->SetWorldRotation(FRotator(0.f, GetWorld()->GetTimeSeconds() * 90.f, 0.f));
    }
}

void AFBBellkeeper::Multi_Toll_Implementation(int32 Count)
{
    const FVector At = GetActorLocation() + FVector(0, 0, 150);
    FB::Sound(this, TEXT("release"), At, 1.3f, .5f);   // a low bell, not the bright release
    AFBFx::Resonance(GetWorld(), At, FB::Crimson, 320.f, .9f);
    AFBFx::Resonance(GetWorld(), GetActorLocation() - FVector(0, 0, 100), FB::Crimson, 2.f * WardRange, .7f);
}

void AFBBellkeeper::Multi_WardBroken_Implementation(FVector_NetQuantize At)
{
    FB::Sound(this, TEXT("crack"), At, 1.f, 1.4f);
    AFBFx::Burst(GetWorld(), At, 10, FB::Crimson, 380.f, .5f, 6.f, 300.f, 6.f);
}
