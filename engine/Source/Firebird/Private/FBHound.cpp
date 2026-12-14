#include "FBHound.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FirebirdCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

AFBHound::AFBHound()
{
    ShellTint = FLinearColor(.19f, .115f, .085f);   // warm charcoal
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
    // Low and long: the same ash shell on all fours, read by its silhouette
    // before its colour. (Pictured 2026-12-14: the mesh's Y runs across the body.)
    if (bArtShell)
    {
        GetMesh()->SetRelativeScale3D(FVector(1.3f, .8f, .62f));
    }
    // A ridge of glowing shards down the back: the Hound's mark at a distance.
    if (UStaticMesh* Shard = FBArt::Mesh(TEXT("SM_FB_AshShard")))
    {
        UMaterialInstanceDynamic* Glow = FB::MakeGlow(this, FB::Orange, 4.f);
        for (int32 i = 0; i < 3; ++i)
        {
            const FName Part(*FString::Printf(TEXT("HoundRidge%d"), i));
            UStaticMeshComponent* C = FB::AddPart(this, GetCapsuleComponent(), Part, FVector(18, 18, 44 - 8 * i), FVector(20 - 26 * i, 0, 62 - 6 * i), Glow, Shard);
            C->SetRelativeRotation(FRotator(-25.f, 0.f, 0.f));
            C->SetCastShadow(false);
        }
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT spawn kind=hound"));
}

void AFBHound::Think(float Dt)
{
    float Dist = 0.f;
    AFirebirdCharacter* P = NearestPlayer(Dist);
    if (!P) return;
    const FVector To = P->GetActorLocation() - GetActorLocation();
    const FVector Dir = FVector(To.X, To.Y, 0.f).GetSafeNormal();
    const FVector Side = FVector::CrossProduct(Dir, FVector::UpVector);
    const bool bSees = Sees(P);

    if (LungeT > 0.f)
    {
        LungeT -= Dt;
        if (!bBit && Dist < 130.f && FMath::Abs(To.Z) < 140.f)
        {
            bBit = true;
            P->Hurt(Bite, GetActorLocation());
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

    const bool bLocked = State == EHollowState::Windup && WindupT > LockAt;
    const float Yaw = bLocked ? LungeDir.Rotation().Yaw : Dir.Rotation().Yaw;
    SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Yaw, 0), Dt, State == EHollowState::Cracked ? 1.f : 10.f));

    switch (State)
    {
    case EHollowState::Idle:
        if (Dist < WakeRange && bSees) { bAwake = true; State = EHollowState::Chase; }
        break;

    case EHollowState::Chase:
        AttackCooldown -= Dt;
        if (BackOffT > 0.f)
        {
            BackOffT -= Dt;
            AddMovementInput((-Dir + Side * StrafeDir * .6f).GetSafeNormal());
            break;
        }
        StrafeT -= Dt;
        if (StrafeT <= 0.f) { StrafeT = FMath::FRandRange(.8f, 1.6f); StrafeDir = FMath::RandBool() ? 1.f : -1.f; }
        // it stalks: weaves in to lunge range, circles there, and backs off if crowded
        // (without the circle it ran faster than its cooldown and hugged you, never lunging)
        if (Dist > 650.f || !bSees) AddMovementInput((Dir + Side * StrafeDir * .35f).GetSafeNormal());
        else if (Dist < 380.f) AddMovementInput((-Dir + Side * StrafeDir * .5f).GetSafeNormal());
        else AddMovementInput((Side * StrafeDir + Dir * .15f).GetSafeNormal());
        if (AttackCooldown <= 0.f && bSees && !bHoldFire && Dist < 800.f && Dist > 300.f)
        {
            State = EHollowState::Windup;
            WindupT = 0.f;
            LungeDir = Dir;
            GetCharacterMovement()->StopMovementImmediately();
        }
        break;

    case EHollowState::Windup:
        WindupT += Dt;
        if (WindupT <= LockAt) LungeDir = Dir;
        if (WindupT >= WindupTime)
        {
            State = EHollowState::Chase;
            WindupT = 0.f;
            LungeT = .45f;
            bBit = false;
            LaunchCharacter(LungeDir * LungeSpeed + FVector(0, 0, 260.f), true, true);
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
