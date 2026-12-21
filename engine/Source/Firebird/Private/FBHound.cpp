#include "FBHound.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBClockwork.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "FirebirdCharacter.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

AFBHound::AFBHound()
{
    ShellTint = FLinearColor(.10f, .048f, .032f);   // warm charcoal
    MaxHp = 24.f;
    CrackBelow = 9.f;
    WindupTime = .6f;
    Speed = 640.f;
    WakeRange = 3000.f;
    GetCapsuleComponent()->InitCapsuleSize(38.f, 62.f);
}

void AFBHound::BeginPlay()
{
    Super::BeginPlay();
    AttackCooldown = FMath::FRandRange(.9f, 1.4f);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT spawn kind=hound"));
}

namespace
{
    struct FDrive
    {
        FName Upper, Lower;
        bool bHind;
    };
    const FDrive Drives[] = {
        {TEXT("fore_upper_L"), TEXT("fore_lower_L"), false},
        {TEXT("fore_upper_R"), TEXT("fore_lower_R"), false},
        {TEXT("hind_upper_L"), TEXT("hind_lower_L"), true},
        {TEXT("hind_upper_R"), TEXT("hind_lower_R"), true},
    };
    const FDrive* DriveFor(FName Bone)
    {
        for (const auto& D : Drives) if (D.Upper == Bone || D.Lower == Bone) return &D;
        return nullptr;
    }
}

void AFBHound::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBHound, Wound);
    DOREPLIFETIME(AFBHound, Wheel);
    DOREPLIFETIME(AFBHound, Skips);
}

bool AFBHound::TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By)
{
    const float Before = Hp;
    const bool bBroke = Super::TakeShot(Damage, Hit, Dir, By);
    if (!HasAuthority() || Hp >= Before || !IsAlive()) return bBroke;
    if (Hit.BoneName == TEXT("leg"))
        if (const FDrive* D = DriveFor(GetMesh()->GetBoneName(Hit.Item)))
            Wound = D->Upper;
    Wheel = Wound;
    if (Wheel.IsNone())
    {
        double Best = BIG_NUMBER;
        for (const auto& D : Drives)
        {
            const double Dist = FVector::DistSquared(GetMesh()->GetBoneLocation(D.Upper), Hit.ImpactPoint);
            if (Dist < Best) { Best = Dist; Wheel = D.Upper; }
        }
    }
    ++Skips;
    // Keep the feet carrying their existing momentum while the pawl
    // catches. An attack already committed still has its original timing.
    RecoilT = .26f;
    ForceNetUpdate();
    return bBroke;
}

void AFBHound::Draw(float Dt)
{
    Super::Draw(Dt);
    if (GetNetMode() == NM_DedicatedServer || Wheel.IsNone()) return;
    const FDrive* D = DriveFor(Wheel);
    USkeletalMeshComponent* M = GetMesh();
    const int32 Index = M->GetBoneIndex(Wheel);
    if (!D || Index == INDEX_NONE) return;
    if (Skips != LastSkips) { SkipTime = 0.f; LastSkips = Skips; }
    if (SkipTime < .145f && SkipTime + Dt >= .145f)
        FB::Sound(this, TEXT("caster_dry"), M->GetBoneLocation(Wheel), .7f, .78f);
    SkipTime += Dt;

    // The wheel shares vertices' bone weights with the drum. Pass just
    // the two columns of the in-plane displacement to the vertex shader.
    const auto& Skeleton = M->GetSkeletalMeshAsset()->GetRefSkeleton();
    FTransform Rest = FTransform::Identity;
    for (int32 I = Index; I != INDEX_NONE; I = Skeleton.GetParentIndex(I))
        Rest *= Skeleton.GetRefBonePose()[I];
    const FVector Seat = Rest.GetLocation();
    const FQuat ToWorld = M->GetBoneTransform(Index).GetRotation() * Rest.GetRotation().Inverse();
    const float Teeth = Skips - 1.f + FBClockwork::Skip(SkipTime);
    const FQuat Turn(FVector::XAxisVector, FMath::Sign(Seat.X) * Teeth * 2. * PI / 22.);
    auto Colour = [](FVector V) { return FLinearColor(V.X, V.Y, V.Z, 1.f); };
    auto Delta = [&](FVector V) { return Colour(ToWorld.RotateVector(Turn.RotateVector(V) - V) * M->GetComponentScale().Z); };
    for (UMaterialInstanceDynamic* Mat : Coats)
    {
        if (!Mat || Mat == GlowCoat) continue;
        Mat->SetVectorParameterValue(TEXT("GearSeat"), Colour(Seat));
        Mat->SetScalarParameterValue(TEXT("GearRadius"), (D->bHind ? 9.4f : 7.8f) * .76f);
        Mat->SetVectorParameterValue(TEXT("GearY"), Delta(FVector::YAxisVector));
        Mat->SetVectorParameterValue(TEXT("GearZ"), Delta(FVector::ZAxisVector));
    }
}

void AFBHound::PlayWindupTell()
{
    // Clockwork Hound: crisp brass spring wind-up before lunging
    const FVector At = GetActorLocation();
    FB::Sound(this, TEXT("caster_chamber"), At, 0.95f, 1.85f);
    FB::Sound(this, TEXT("caster_open"), At, 0.75f, 2.15f);
    FB::Sound(this, TEXT("hollow_windup"), At, 0.75f, 1.45f);
}

FVector AFBHound::Circle(const FFBSense& S, float Far) const
{
    const FVector Centre = S.Known->At;
    float Yaw = (GetActorLocation() - Centre).Rotation().Yaw + 38.f * StrafeDir;
    // drift away from the nearest pack-mate in the ring, so they end up on opposite sides of you
    if (UFBTactics* T = UFBTactics::Get(this))
    {
        float Near = 180.f, Push = 0.f;
        for (const auto& M : T->Squad())
        {
            if (M.Get() == this || !M->IsA<AFBHound>()) continue;
            const float D = FMath::FindDeltaAngleDegrees((M->GetActorLocation() - Centre).Rotation().Yaw, Yaw);
            if (FMath::Abs(D) < Near) { Near = FMath::Abs(D); Push = D >= 0 ? 1.f : -1.f; }
        }
        if (Near < 110.f) Yaw += Push * (110.f - Near) * .6f;
        FVector Goal = Centre + FRotator(0, Yaw, 0).Vector() * Far;
        if (T->Ground(Goal, 160.f)) return Goal;
    }
    return Centre + FRotator(0, Yaw, 0).Vector() * Far;
}

void AFBHound::Think(float Dt)
{
    RecoilT = FMath::Max(0.f, RecoilT - Dt);
    FFBSense S;
    if (!Sense(S, Dt)) return;
    AFirebirdCharacter* P = S.P;
    UFBTactics* T = UFBTactics::Get(this);

    if (LungeT > 0.f)
    {
        LungeT -= Dt;
        // Memory guides the chase, never the bite. A sidestep behind a
        // counter must work even while the pack still knows where you are.
        const FVector To = P->GetActorLocation() - GetActorLocation();
        if (!bBit && S.bSees && To.Size2D() < 130.f && FMath::Abs(To.Z) < 140.f
            && !GetWorld()->LineTraceTestByObjectType(GetActorLocation(), P->GetActorLocation(),
                FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(HoundBite), false, this)))
        {
            bBit = true;
            P->Hurt(Bite, GetActorLocation(), this);
            FB::Sound(this, TEXT("fist_hit"), GetActorLocation(), .9f, .6f);
        }
        if (LungeT <= 0.f)
        {
            UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hound_lunge hit=%d"), bBit ? 1 : 0);
            if (bBit)
            {
                BackOffT = 1.1f;
                AttackCooldown = FMath::FRandRange(1.4f, 2.2f) / FMath::Max(.5f, Aggression);
            }
            else
            {
                // missed: it skids, and the shell gapes open for the Ember Fist
                State = EHollowState::Cracked;
                CrackT = 1.6f;
                AttackCooldown = 1.2f;
                Multi_Cracked();
                FB::Sound(this, TEXT("land"), GetActorLocation(), 1.f, .7f);
            }
        }
        return;
    }

    switch (State)
    {
    case EHollowState::Idle:
        if (S.Dist < WakeRange && S.bSees) Alert();
        break;

    case EHollowState::Chase:
        AttackCooldown -= Dt;
        if (!bFled && Hp < MaxHp * .6f && T->Fighters() > 1) { bFled = true; BackOffT = 1.8f; }
        StrafeT -= Dt;
        if (StrafeT <= 0.f) { StrafeT = FMath::FRandRange(1.4f, 2.6f); if (FMath::FRand() < .35f) StrafeDir = -StrafeDir; }
        if (BackOffT > 0.f)
        {
            BackOffT -= Dt;
            Go(Circle(S, 1050.f), Dt);
        }
        // it runs you down, then circles just outside your reach until its turn comes
        else if (S.Dist > 820.f || !S.bSees) Go(S.Known->At, Dt);
        else Go(Circle(S, 560.f), Dt, .85f);
        // it runs the way it faces, like a dog; only its head follows you
        if (RecoilT > 0.f)
        {
            const float Recover = FMath::SmoothStep(.1f, .26f, .26f - RecoilT);
            const float Turn = Dt * FMath::Lerp(48.f, 510.f, Recover);
            SetActorRotation(FRotator(0, FMath::FixedTurn(GetActorRotation().Yaw, Heading.Rotation().Yaw, Turn), 0));
        }
        else Face(Heading.Rotation().Yaw, Dt, 9.f);
        if (AttackCooldown <= 0.f && BackOffT <= 0.f && S.bSees && !bHoldFire && S.Dist < 800.f && S.Dist > 300.f && FMath::Abs(S.To.Z) < 150.f
            && (!T->Ready() || T->Straight(GetActorLocation(), P->GetActorLocation())) && T->Claim(this, WindupTime + .6f))
        {
            BeginWindup();
            LungeDir = S.Dir;
            GetCharacterMovement()->StopMovementImmediately();
        }
        break;

    case EHollowState::Windup:
        WindupT += Dt;
        if (WindupT <= LockAt) LungeDir = S.Dir;
        Face(LungeDir.Rotation().Yaw, Dt, 16.f);
        if (WindupT >= WindupTime)
        {
            State = EHollowState::Chase;
            WindupT = 0.f;
            LungeT = .45f;
            bBit = false;
            const FDrive* Bad = DriveFor(Wound);
            const float Thrust = FBClockwork::ChargeScale(Bad != nullptr, Bad && Bad->bHind);
            LaunchCharacter(LungeDir * (LungeSpeed * Thrust) + FVector(0, 0, 260.f * Thrust), true, true);
            FB::Sound(this, TEXT("dash"), GetActorLocation(), 1.f, .75f);
        }
        break;

    case EHollowState::Cracked:
        CrackT -= Dt;
        if (CrackT <= 0.f) { State = EHollowState::Chase; AttackCooldown = .8f; }
        break;

    default: break;
    }
}
