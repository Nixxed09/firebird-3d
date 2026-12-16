// -FBScenario=kinds: the Hound and the Bellkeeper, each answered the way a
// player should learn to answer it (docs/REPLAY_DEPTH.md, "The roster").
//   Hound: watch the tell, sidestep once the aim locks, the lunge misses and
//   the shell gapes open, walk in and free it with the Ember Fist (it heals).
//   Bellkeeper: it rings and wards the Hollows near it; a spark barely scratches
//   a warded Hollow; one Ember Fist breaks the ward.
// Proof here is bot-played: it shows the rules work, not that they are fun.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBRange.h"
#include "FBHound.h"
#include "FBBellkeeper.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace FBKinds
{
    TWeakObjectPtr<AFBHound> Hound;
    TWeakObjectPtr<AFBBellkeeper> Keeper;
    TWeakObjectPtr<AHollow> Ward;          // the warded Hollow the bot tests against
    TArray<TWeakObjectPtr<AHollow>> Mine;  // everything this scenario spawned
    float HealthBefore = 0.f, HpBefore = 0.f;
    bool bSawTell = false, bDodged = false;

    template <class T> T* Spawn(UWorld* W, const FVector& At, const FVector& Face)
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        T* A = W->SpawnActor<T>(T::StaticClass(), At, (Face - At).GetSafeNormal2D().Rotation(), Args);
        if (A) { A->Alert(); Mine.Add(A); }
        return A;
    }
}

void UFirebirdAutomation::TickKinds(AFirebirdCharacter* P, float Dt)
{
    using namespace FBKinds;
    FFirebirdInput& I = P->Input;
    I = FFirebirdInput();
    const bool bFirstFrame = StageT <= Dt * 1.5f;
    // the course's own Hollows stand still and hold fire; only ours fight
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        if (!Mine.Contains(*It)) { It->bHoldFire = true; It->GetCharacterMovement()->DisableMovement(); }
    const FVector Me = P->GetActorLocation();
    auto Approach = [&](AActor* T, float Reach) {
        AimAt(P, T->GetActorLocation() + FVector(0, 0, 10));
        const float D = FVector::Dist2D(Me, T->GetActorLocation());
        if (D > Reach - 40.f) I.Move.Y = 1.f;
        I.bFist = D < Reach && FMath::Fmod(StageT, .45f) < Dt * 1.5f;   // one punch per 0.45 s
        return D;
    };

    switch (Stage)
    {
    case 0:   // a clear stretch of the course, then the Hound appears ahead
        if (bFirstFrame) P->TeleportOwned(FVector(6450, 0, 100), 0);
        if (StageT > 1.5f)
        {
            const FVector Fwd = P->GetActorForwardVector().GetSafeNormal2D();
            Hound = Spawn<AFBHound>(GetWorld(), Me + Fwd * 800.f + FVector(0, 0, 20), Me);
            Proof(TEXT("hound_spawned"), Hound.IsValid(), Hound.IsValid() ? TEXT("800 cm ahead") : TEXT("spawn failed"));
            Next(Hound.IsValid() ? 1 : 9);
        }
        break;

    case 1:   // the tell, the locked aim, the sidestep
    {
        AFBHound* H = Hound.Get();
        if (!H || !H->IsAlive()) { Proof(TEXT("hound_missed"), false, TEXT("hound gone before its lunge")); Next(3); break; }
        AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        if (FMath::Fmod(StageT, 1.f) < Dt)
            UE_LOG(LogFirebird, Display, TEXT("FB_AUTO hound at (%.0f, %.0f, %.0f) state=%d dist=%.0f sees=%d"), H->GetActorLocation().X, H->GetActorLocation().Y, H->GetActorLocation().Z,
                int32(H->State), FVector::Dist2D(Me, H->GetActorLocation()), P->GetController()->LineOfSightTo(H) ? 1 : 0);
        if (H->State == EHollowState::Windup)
        {
            if (!bSawTell) { bSawTell = true; Shot(TEXT("01-hound-tell")); }
            if (H->WindupT > AFBHound::LockAt + .05f) { I.Move.X = 1.f; if (!bDodged) { I.bDash = true; bDodged = true; } }
        }
        else if (bDodged) I.Move.X = 1.f;
        if (H->IsCracked())
        {
            Shot(TEXT("02-hound-open"));
            Proof(TEXT("hound_tell"), bSawTell, TEXT("windup seen before the lunge"));
            Proof(TEXT("hound_missed"), H->Hp > H->CrackBelow, FString::Printf(TEXT("skidded open at hp %.0f"), H->Hp));
            HealthBefore = P->Health = FMath::Min(P->Health, 60.f);
            Next(2);
        }
        else if (StageT > 9.f) { Proof(TEXT("hound_missed"), false, TEXT("no open shell in 9 s")); Next(3); }
        break;
    }

    case 2:   // step in and free it
    {
        AFBHound* H = Hound.Get();
        if (!H || !H->IsAlive())
        {
            Proof(TEXT("hound_freed"), P->Health > HealthBefore, FString::Printf(TEXT("health %.0f -> %.0f"), HealthBefore, P->Health));
            Next(3);
            break;
        }
        Approach(H, 230.f);
        if (StageT > 4.f) { Proof(TEXT("hound_freed"), false, TEXT("not freed in 4 s")); Next(3); }
        break;
    }

    case 3:   // the Bellkeeper at the back, two Hollows in front of it
        if (bFirstFrame)
        {
            P->TeleportOwned(FVector(6450, 0, 100), 0);
            P->Health = P->MaxHealth;
        }
        if (StageT > 1.f && !Keeper.IsValid())
        {
            const FVector Fwd = P->GetActorForwardVector().GetSafeNormal2D();
            const FVector Side = FVector::CrossProduct(Fwd, FVector::UpVector);
            for (float S : {-1.f, 1.f})
                if (AHollow* H = Spawn<AHollow>(GetWorld(), Me + Fwd * 650.f + Side * 220.f * S + FVector(0, 0, 20), Me))
                { H->bHoldFire = true; H->GetCharacterMovement()->DisableMovement(); }
            Keeper = Spawn<AFBBellkeeper>(GetWorld(), Me + Fwd * 1350.f + Side * 320.f + FVector(0, 0, 60), Me);
            Proof(TEXT("keeper_spawned"), Keeper.IsValid(), Keeper.IsValid() ? TEXT("behind two Hollows") : TEXT("spawn failed"));
            if (!Keeper.IsValid()) Next(9);
        }
        if (AFBBellkeeper* K = Keeper.Get())
        {
            AimAt(P, K->GetActorLocation() + FVector(0, 0, 60));
            if (K->Warded.Num() > 0)
            {
                for (const auto& H : K->Warded)   // the one right in front of the bot
                    if (H && (!Ward.IsValid() || H->GetDistanceTo(P) < Ward->GetDistanceTo(P))) Ward = H.Get();
                Shot(TEXT("03-bell-ward"));
                Proof(TEXT("bell_wards"), true, FString::Printf(TEXT("%d warded"), K->Warded.Num()));
                Next(4);
            }
            else if (StageT > 8.f) { Proof(TEXT("bell_wards"), false, TEXT("no toll in 7 s")); Next(9); }
        }
        break;

    case 4:   // a spark against the ward
    {
        AHollow* W = Ward.Get();
        if (!W) { Proof(TEXT("ward_turns_sparks"), false, TEXT("warded Hollow gone")); Next(9); break; }
        AimAt(P, W->GetActorLocation() + FVector(0, 0, 22));
        if (StageT > .3f && StageT < .3f + Dt * 1.5f) { HpBefore = W->Hp; I.bFirePressed = true; }
        if (StageT > .8f)
        {
            const float Drop = HpBefore - W->Hp;
            Proof(TEXT("ward_turns_sparks"), Drop > 0.f && Drop <= 18.f * AFBBellkeeper::SparkScale + .01f,
                FString::Printf(TEXT("one spark took %.1f of %.0f"), Drop, HpBefore));
            Next(5);
        }
        break;
    }

    case 5:   // the fist breaks it
    {
        AHollow* W = Ward.Get();
        AFBBellkeeper* K = Keeper.Get();
        if (!W || !K) { Proof(TEXT("fist_breaks_ward"), false, TEXT("an actor went missing")); Next(9); break; }
        if (!K->Warded.Contains(W))
        {
            Shot(TEXT("04-ward-broken"));
            Proof(TEXT("fist_breaks_ward"), K->WardsBroken > 0, FString::Printf(TEXT("%d ward(s) broken by the Ember Fist"), K->WardsBroken));
            Next(9);
            break;
        }
        Approach(W, 230.f);
        if (StageT > 5.f) { Proof(TEXT("fist_breaks_ward"), false, TEXT("still warded after 5 s")); Next(9); }
        break;
    }

    case 9:
        if (StageT > .5f) { Finish(); Next(200); }
        break;
    default: break;
    }
}
