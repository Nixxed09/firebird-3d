#include "FBHound.h"
#include "Firebird.h"
#include "FBAudio.h"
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
        Face(Heading.Rotation().Yaw, Dt, 9.f);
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
