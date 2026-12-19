#include "FBBellkeeper.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FirebirdCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"

FFBBody AFBBellkeeper::Body() const
{
    // the bell officer: greatcoat, brass fire helmet, a bell on a staff (art/source/people)
    if (PeopleMade()) return { TEXT("SK_FB_Officer"), TEXT("Officer"), FLinearColor::Black, 2.29f, 2.13f, TEXT("/Game/FirebirdMen"), true };
    // Rebuilder Foreman (SETTING_BRIEF.md §2, STYLE_GUIDE 2026-12-16): real person in dyed crimson-oxblood greatcoat & goggles, never a metal robot.
    if (MenMade())
    {
        FFBBody B;
        B.Mesh = TEXT("SK_FB_Torchman");
        B.Clips = TEXT("Torchman");
        B.Glow = FLinearColor(1.f, .86f, .62f);
        B.FwdMetres = 2.27f;
        B.SideMetres = 2.13f;
        B.Folder = TEXT("/Game/FirebirdMen");
        B.bMan = true;
        return B;
    }
    return FFBBody{ TEXT("SK_FB_Keeper"), TEXT("Keeper"), FLinearColor(.9f, .04f, .06f), 1.44f, .89f };
}

AFBBellkeeper::AFBBellkeeper()
{
    ShellTint = FLinearColor(.066f, .072f, .098f);
    CoatTint = FLinearColor(1.75f, 0.52f, 0.42f);   // deep oxblood-crimson Rebuilder Foreman greatcoat
    MaxHp = 64.f;
    CrackBelow = 22.f;
    CrackTime = 3.f;
    WindupTime = .8f;
    Speed = 260.f;
    WakeRange = 3200.f;
    GetCapsuleComponent()->InitCapsuleSize(44.f, 92.f);
    SetActorScale3D(FVector(1.16f));                 // taller, unmistakable Foreman silhouette; boots stay flush on ground
}

void AFBBellkeeper::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBBellkeeper, Warded);
}

void AFBBellkeeper::BeginPlay()
{
    if (PeopleMade()) GetCapsuleComponent()->SetCapsuleSize(42.f, 96.f);   // a man, not the old robed giant
    Super::BeginPlay();
    AttackCooldown = 2.5f;   // the first toll comes after the wave has arrived
    USceneComponent* Root = GetCapsuleComponent();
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

void AFBBellkeeper::PlayWindupTell()
{
    // Bellkeeper: deep resonant bronze warning toll before warding nearby Hollows
    const FVector At = GetActorLocation();
    FB::Sound(this, TEXT("release"), At, 0.95f, 0.56f);
    FB::Sound(this, TEXT("hollow_windup"), At, 0.7f, 0.68f);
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

    FFBSense S;
    if (!Sense(S, Dt)) return;
    UFBTactics* T = UFBTactics::Get(this);

    switch (State)
    {
    case EHollowState::Idle:
        if (S.Dist < WakeRange && S.bSees) Alert();
        break;

    case EHollowState::Chase:
    {
        // keep to the back line, out of sight if there is somewhere to stand; run if you come for it
        HideAgainT -= Dt;
        const bool bRushed = S.bSees && S.Dist < 750.f;
        if (HideAgainT <= 0.f || (bRushed && HideAgainT < 2.5f))
        {
            HideAgainT = 4.f;
            Post = FVector::ZeroVector;
            if (bRushed || !T->FindCover(this, S.Known->At, Post))
            {
                Post = GetActorLocation() + (S.Dist < 1250.f ? -S.Dir : S.Dist > 1900.f ? S.Dir : FVector::CrossProduct(S.Dir, FVector::UpVector) * (FMath::RandBool() ? 1.f : -1.f)) * 600.f;
                T->Ground(Post, 400.f);
            }
        }
        const bool bThere = Go(Post, Dt, bRushed ? 1.25f : 1.f);
        Face(bThere || (S.bSees && !bRushed) ? S.Dir.Rotation().Yaw : Heading.Rotation().Yaw, Dt, 4.f);
        AttackCooldown -= Dt;
        if (AttackCooldown <= 0.f && !bHoldFire && HasSomethingToWard())
        {
            BeginWindup();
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
    const float Pulse = .5f + .5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f);
    if (WardMat) WardMat->SetScalarParameterValue(TEXT("Emissive"), 3.f + 3.f * Pulse);
    for (int32 i = 0; i < Rings.Num(); ++i)
    {
        AHollow* H = bAlive && Warded.IsValidIndex(i) ? Warded[i].Get() : nullptr;
        const bool bShow = IsValid(H) && H->IsAlive();
        Rings[i]->SetVisibility(false);   // the red ring is gone: a warded man is shown by the dust the bell shakes off him
        if (bShow && FMath::Fmod(GetWorld()->GetTimeSeconds(), .25f) < Dt) AFBFx::Burst(GetWorld(), H->GetActorLocation() + FVector(0, 0, 55), 3, FB::Brass, 60.f, .7f, 2.5f, 120.f, 1.5f);
        if (!bShow) continue;
        Rings[i]->SetWorldLocation(H->GetActorLocation() - FVector(0, 0, 10));
        Rings[i]->SetWorldRotation(FRotator(0.f, GetWorld()->GetTimeSeconds() * 90.f, 0.f));
    }
}

void AFBBellkeeper::Multi_Toll_Implementation(int32 Count)
{
    const FVector At = GetActorLocation() + FVector(0, 0, 150);
    FB::Sound(this, TEXT("release"), At, 1.3f, .5f);   // a low bell, not the bright release
    AFBFx::Burst(GetWorld(), At, 16, FB::Brass, 420.f, .6f, 4.f, 200.f, 1.5f);
}

void AFBBellkeeper::Multi_WardBroken_Implementation(FVector_NetQuantize At)
{
    FB::Sound(this, TEXT("crack"), At, 1.f, 1.4f);
    AFBFx::Burst(GetWorld(), At, 14, FB::Brass, 380.f, .5f, 4.f, 500.f, 2.f);
}
