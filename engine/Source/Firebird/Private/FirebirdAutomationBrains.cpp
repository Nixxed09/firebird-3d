// -FBScenario=brains: the bad guys themselves. What they look like side by side, where a shot
// counts, and whether they really find their way, hide, come from the side, take turns and aim ahead.
// Proof here is checked by a bot: it shows the rules work, not that they are fun or look good.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBTactics.h"
#include "FBRange.h"
#include "FBHound.h"
#include "FBImpactResponse.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "FBBellkeeper.h"
#include "FirebirdCharacter.h"
#include "ForgeTitan.h"
#include "Hollow.h"
#include "EmberProjectile.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/IConsoleManager.h"

namespace FBBrains
{
    const FVector Here(7050, 0, 100);      // where the player stands: the near side of the course arena
    TArray<TWeakObjectPtr<AHollow>> Mine;
    TArray<TWeakObjectPtr<AActor>> Walls;
    TWeakObjectPtr<AHollow> One;
    float Spread = 0.f, MaxLead = 0.f, SeenAt = -1.f;
    int32 Covers = 0, Flanks = 0, Dodges = 0, Throws = 0, Steps = 0;
    bool bShotFight = false, bShotCover = false;

    AHollow* Spawn(UWorld* W, UClass* Kind, const FVector& At, float Scale = 1.f)
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        AHollow* H = W->SpawnActor<AHollow>(Kind, FTransform((Here - At).GetSafeNormal2D().Rotation(), At, FVector(Scale)), Args);
        if (H) Mine.Add(H);
        return H;
    }
    void Still(AHollow* H) { H->bHoldFire = true; H->WakeRange = 0.f; H->GetCharacterMovement()->DisableMovement(); }
    void Clear()
    {
        for (auto& H : Mine) if (H.IsValid()) H->Destroy();
        Mine.Reset();
    }
    void Wall(UWorld* W, const FVector& At, const FVector& Size)
    {
        AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(At, FRotator::ZeroRotator);
        A->SetMobility(EComponentMobility::Movable);
        A->GetStaticMeshComponent()->SetStaticMesh(FB::Cube());
        A->GetStaticMeshComponent()->SetMaterial(0, FB::MakeSurface(A, FB::Limestone));
        A->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
        A->GetStaticMeshComponent()->SetCanEverAffectNavigation(true);
        A->SetActorScale3D(Size / 100.f);
        Walls.Add(A);
    }
    void Zones(bool bOn) { if (auto* V = IConsoleManager::Get().FindConsoleVariable(TEXT("fb.ShowHitZones"))) V->Set(bOn ? 1 : 0); }
}

// -FBMen with -FBViews: a Torchman and a Warden stand before each of those cameras, in a new pose each time
void FBMenPose(AFirebirdCharacter* P, const FVector& Eye, const FRotator& Look, int32 Pose)
{
    using namespace FBBrains;
    Clear();
    P->SetActorHiddenInGame(true);
    if (auto* PC = Cast<APlayerController>(P->GetController())) if (PC->MyHUD) PC->MyHUD->bShowHUD = false;
    const FRotator Flat(0, Look.Yaw, 0);
    for (int32 i = 0; i < 2; ++i)
    {
        AHollow* H = Spawn(P->GetWorld(), AHollow::StaticClass(), Eye + Flat.RotateVector(FVector(300.f + 45.f * i, i ? 75.f : -75.f, 0)));
        if (!H) continue;
        if (i) H->Arm(EFBKit::Rifle);
        Still(H);
        H->SetActorRotation(FRotator(0, Look.Yaw + (i ? 190.f : 165.f), 0));
        H->State = Pose % 3 == 1 ? EHollowState::Windup : Pose % 3 == 2 ? EHollowState::Cracked : EHollowState::Idle;
        H->WindupT = Pose % 3 == 1 ? H->WindupTime * .8f : 0.f;
    }
    if (AHollow* Dog = Spawn(P->GetWorld(), AFBHound::StaticClass(), Eye + Flat.RotateVector(FVector(235.f, 10.f, 0))))   // and their hound, in front
    {
        Still(Dog);
        Dog->SetActorRotation(FRotator(0, Look.Yaw + 140.f, 0));
        Dog->State = Pose % 3 == 1 ? EHollowState::Windup : Pose % 3 == 2 ? EHollowState::Cracked : EHollowState::Idle;
        Dog->WindupT = Pose % 3 == 1 ? Dog->WindupTime * .8f : 0.f;
    }
}

// -FBPortraits: no checks, just three clean close-ups of each kind for the Game Studio (waiting, about to attack, cracked open)
static bool Portraits(UFirebirdAutomation* Auto, AFirebirdCharacter* P, float T, TFunctionRef<void(const FString&)> Shoot)
{
    using namespace FBBrains;
    struct FSitter { const TCHAR* Name; UClass* Kind; float Away, Scale; bool bRisen; };
    const FSitter Sitters[] = {
        { TEXT("hollow"), AHollow::StaticClass(), 330.f, 1.f, false }, { TEXT("zombie"), AHollow::StaticClass(), 330.f, 1.f, true },
        { TEXT("hound"), AFBHound::StaticClass(), 290.f, 1.f, false }, { TEXT("bellkeeper"), AFBBellkeeper::StaticClass(), 440.f, 1.f, false },
        { TEXT("titan"), AForgeTitan::StaticClass(), 660.f, 2.f, false },
        { TEXT("hit"), AHollow::StaticClass(), 330.f, 1.f, false } };   // last: the moment a shot lands on its shoulder
    static int32 At = -1;
    static bool bShot = false;
    const int32 Now = FMath::FloorToInt(T / 2.f), Who = Now / 3, Pose = Now % 3;
    if (Who >= UE_ARRAY_COUNT(Sitters)) { Clear(); return true; }
    const FSitter& S = Sitters[Who];
    if (auto* PC = Cast<APlayerController>(P->GetController())) if (PC->MyHUD) PC->MyHUD->bShowHUD = false;
    P->SetActorHiddenInGame(true);
    if (Now != At)
    {
        At = Now;
        bShot = false;
        if (Pose == 0)
        {
            Clear();
            P->TeleportOwned(Here, 0);
            One = Spawn(P->GetWorld(), S.Kind, Here + FVector(S.Away, 0, S.Scale > 1.f ? 110.f : 20.f), S.Scale);
            One->bUndead = S.bRisen;
            Still(One.Get());
            One->SetActorRotation(FRotator(0, 158.f, 0));   // a little turned, so the shape reads
        }
    }
    AHollow* H = One.Get();
    if (!H) return true;
    if (Who == UE_ARRAY_COUNT(Sitters) - 1)
    {
        if (Pose > 0) { Clear(); return true; }
        if (T - Now * 2.f > 1.42f)
        {
            const FVector Eye = P->GetActorLocation() + FVector(0, 0, 60), Mark = H->GetActorLocation() + FVector(0, 30, 45);
            FHitResult Hit;
            if (H->TraceBody(Eye, Eye + (Mark - Eye) * 1.3f, 2.f, Hit)) H->Multi_Hit(false, Hit.ImpactPoint, (Mark - Eye).GetSafeNormal());
        }
    }
    else if (Pose < 2)
    {
        H->State = Pose == 0 ? EHollowState::Idle : EHollowState::Windup;
        H->WindupT = Pose == 1 ? H->WindupTime * .8f : 0.f;
    }
    else if (!H->IsCracked())   // a real hit cracks it, so the picture is what a player sees
    {
        H->CrackTime = 9.f;
        H->Hp = H->CrackBelow + 1.f;
        H->TakeHit(2.f, FVector::ForwardVector, false, P);
    }
    H->SetActorRotation(FRotator(0, Pose == 1 ? 165.f : 158.f, 0));
    if (!bShot && T - Now * 2.f > 1.5f) { bShot = true; Shoot(FString::Printf(TEXT("%s-%d"), S.Name, Pose + 1)); }
    return false;
}

void UFirebirdAutomation::TickBrains(AFirebirdCharacter* P, float Dt)
{
    using namespace FBBrains;
    UWorld* W = GetWorld();
    UFBTactics* T = UFBTactics::Get(W);
    FFirebirdInput& I = P->Input;
    I = FFirebirdInput();
    const bool bFirst = StageT <= Dt * 1.5f;
    for (TActorIterator<AFBRange> It(W); It; ++It) It->SetActorTickEnabled(false);
    for (TActorIterator<AHollow> It(W); It; ++It) if (!Mine.Contains(*It)) It->Destroy();   // the course's own sit this out
    P->Health = P->MaxHealth;
    const FVector Eye = P->GetActorLocation() + FVector(0, 0, 60);
    // A controlled, one-shot comparison. Freeze the shooter, AI and global
    // wear so the settled frame isolates the local material change.
    if (Scenario == TEXT("impacts") && Stage < 9)
    {
        using namespace FBImpact;
        const bool bDog = Stage >= 4;
        const FString Label = bDog ? TEXT("hound") : TEXT("coat");
        if (Stage % 4 == 0 && bFirst)
        {
            Clear();
            P->TeleportOwned(Here, 0);
            P->SetActorHiddenInGame(true);
            if (auto* PC = Cast<APlayerController>(P->GetController())) if (PC->MyHUD) PC->MyHUD->bShowHUD = false;
            One = Spawn(W, bDog ? AFBHound::StaticClass() : AHollow::StaticClass(), Here + FVector(202, 0, bDog ? -30 : 0));
            if (One.IsValid())
            {
                Still(One.Get());
                One->SetActorRotation(FRotator(0, bDog ? 95.f : 175.f, 0));
                One->SetActorTickEnabled(false);
            }
        }
        AHollow* H = One.Get();
        if (!H || !H->GetMesh()->GetSkeletalMeshAsset())
        {
            Proof(Label + TEXT("_mesh"), false, TEXT("missing test subject"));
            Next(9);
            return;
        }
        USkeletalMeshComponent* Mesh = H->GetMesh();
        const FVector Target = Mesh->GetBoneLocation(TEXT("chest"));
        AimAt(P, Target);
        if (Stage % 4 == 0 && StageT > 2.f)
        {
            Mesh->bPauseAnims = true;
            Proof(Label + TEXT("_clean"), H->ImpactMarkCount() == 0, Mesh->GetSkeletalMeshAsset()->GetName());
            Shot(Label + TEXT("-1-clean"));
            Next(Stage + 1);
        }
        else if (Stage % 4 == 1 && StageT > .25f)
        {
            FHitResult Hit;
            const FVector Dir = (Target - Eye).GetSafeNormal();
            const bool bContact = H->TraceBody(Eye, Eye + Dir * 450., 1.f, Hit);
            const float Before = H->Hp;
            if (bContact) H->TakeShot(2.f, Hit, Dir, P);
            Proof(Label + TEXT("_shot"), bContact && Hit.BoneName == TEXT("body") && H->Hp < Before && H->ImpactMarkCount() == 1,
                FString::Printf(TEXT("part=%s bone=%d hp=%.1f marks=%d"), *Hit.BoneName.ToString(), Hit.Item, H->Hp, H->ImpactMarkCount()));
            FMarks Test;
            bool bOk = Record(Test, *Mesh, Hit);
            FLinearColor Bound = FLinearColor::Black;
            bool bBound = false;
            for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
                if (auto* Mat = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(Slot)))
                    if (Mat->GetVectorParameterValue(FName(TEXT("ImpactA")), Bound)) { bBound = true; break; }
            Proof(Label + TEXT("_material"), bBound && bOk && Test[0].Equals(FVector(Bound.R, Bound.G, Bound.B), .1),
                FString::Printf(TEXT("ImpactA %s"), *Bound.ToString()));
            bOk &= Record(Test, *Mesh, Hit) && Test.Num() == 1;
            Hit.ImpactPoint += FVector(0, 0, 24);
            bOk &= Record(Test, *Mesh, Hit) && Test.Num() == 2;
            const FVector Second = Test.IsEmpty() ? FVector::ZeroVector : FVector(Test[0]);
            Hit.ImpactPoint += FVector(0, 0, 24);
            bOk &= Record(Test, *Mesh, Hit) && Test.Num() == 2 && Test[1].Equals(Second) && !Test[0].Equals(Second);
            Hit.BoneName = TEXT("ember");
            bOk &= !Record(Test, *Mesh, Hit);
            Hit.BoneName = TEXT("body");
            Hit.Item = INDEX_NONE;
            bOk &= !Record(Test, *Mesh, Hit) && Test.Num() == 2;
            Proof(Label + TEXT("_capacity"), bOk, TEXT("merge repeat, keep newest two, skip ember and missing bone"));
            Next(Stage + 1);
        }
        else if (Stage % 4 == 2 && StageT > .066f)
        {
            Shot(Label + TEXT("-2-contact"));
            Next(Stage + 1);
        }
        else if (Stage % 4 == 3 && StageT > 1.3f)
        {
            Shot(Label + TEXT("-3-settled"));
            if (bDog)
            {
                const bool bOk = Resolve(EBody::Clockwork, TEXT("leg"), false).Surface == EFBImpactSurface::Brass
                    && Resolve(EBody::Coat, TEXT("body"), false).Surface == EFBImpactSurface::Cloth
                    && Resolve(EBody::Coat, TEXT("head"), false).Surface == EFBImpactSurface::Brass
                    && Resolve(EBody::Coat, TEXT("ember"), false).Surface == EFBImpactSurface::Fire
                    && Resolve(EBody::Shell, TEXT("body"), false).Surface == EFBImpactSurface::Stone;
                Proof(TEXT("surfaces"), bOk, TEXT("clockwork, coat, goggles, ember, shell"));
                Next(9);
            }
            else Next(4);
        }
        return;
    }
    if (Stage < 9 && FParse::Param(FCommandLine::Get(), TEXT("FBPortraits")))
    {
        if (One.IsValid()) AimAt(P, One->GetActorLocation() + FVector(0, 0, One->IsA<AFBHound>() ? -5.f : One->GetActorScale3D().Z > 1.f ? 10.f : 15.f));
        if (Portraits(this, P, StageT, [this](const FString& N) { Shot(N); })) Next(9);
        return;
    }

    switch (Stage)
    {
    case 0:   // the whole family, side by side
        if (bFirst)
        {
            P->TeleportOwned(Here, 0);
            Still(Spawn(W, AHollow::StaticClass(), FVector(7480, -130, 100)));
            AHollow* Risen = Spawn(W, AHollow::StaticClass(), FVector(7480, -330, 100));
            Risen->bUndead = true;
            Still(Risen);
            Still(Spawn(W, AFBHound::StaticClass(), FVector(7440, 60, 70)));
            Still(Spawn(W, AFBBellkeeper::StaticClass(), FVector(7520, 260, 135)));
            Still(Spawn(W, AForgeTitan::StaticClass(), FVector(8050, 40, 200), 2.f));
        }
        AimAt(P, FVector(7480, -20, 110));
        if (StageT > 2.f && Steps == 0) { Shot(TEXT("01-family")); ++Steps; }
        if (StageT > 2.4f) Zones(true);
        if (StageT > 2.7f && Steps == 1) { Shot(TEXT("02-family-hit-zones")); ++Steps; }
        if (StageT > 3.1f)
        {
            Zones(false);
            int32 Dressed = 0;
            for (auto& H : Mine) if (H.IsValid() && H->GetMesh()->GetSkeletalMeshAsset() && Cast<UFBHollowAnim>(H->GetMesh()->GetAnimInstance())) ++Dressed;
            Proof(TEXT("five_bodies"), Dressed == 5, FString::Printf(TEXT("%d of 5 kinds wear their own body and move it"), Dressed));
            Clear();
            One = Spawn(W, AHollow::StaticClass(), FVector(7500, 0, 100));
            Still(One.Get());
            Next(1);
        }
        break;

    case 1:   // where a shot counts
        if (StageT > 1.f)
        {
            AHollow* H = One.Get();
            TArray<FFBHitZone, TInlineAllocator<16>> Z;
            H->HitZones(Z);
            FVector Head = FVector::ZeroVector, LegL = FVector::ZeroVector, LegR = FVector::ZeroVector, Arm = FVector::ZeroVector;
            int32 Legs = 0;
            for (const auto& Q : Z)
            {
                if (Q.Part == TEXT("head")) Head = FMath::Lerp(Q.A, Q.B, .75);
                if (Q.Part == TEXT("arm")) Arm = FMath::Lerp(Q.A, Q.B, .5);
                if (Q.Part == TEXT("leg")) { if (Legs == 2) LegL = FMath::Lerp(Q.A, Q.B, .6); if (Legs == 3) LegR = FMath::Lerp(Q.A, Q.B, .6); ++Legs; }
            }
            auto Try = [&](const FVector& At) {
                FHitResult Hit;
                return AHollow::TraceBodies(W, Eye, Eye + (At - Eye).GetSafeNormal() * 3000.f, 1.f, Hit) ? Hit.BoneName.ToString() : FString(TEXT("miss"));
            };
            const FString A = Try(Head), B = Try((LegL + LegR) * .5f), C = Try(Head + FVector(0, 42, 0)), D = Try(Arm);
            Proof(TEXT("head_is_weak"), A == TEXT("head"), FString::Printf(TEXT("aimed at the mask (z %.0f): %s"), Head.Z, *A));
            Proof(TEXT("between_legs_misses"), B == TEXT("miss"), FString::Printf(TEXT("between the shins (%.0f cm apart): %s"), FVector::Dist(LegL, LegR), *B));
            Proof(TEXT("past_the_ear_misses"), C == TEXT("miss"), FString::Printf(TEXT("42 cm beside the mask: %s (the old capsule would have said hit)"), *C));
            Proof(TEXT("arm_is_arm"), D == TEXT("arm"), FString::Printf(TEXT("aimed at the forearm: %s"), *D));
            Clear();
            Wall(W, FVector(7480, 0, 150), FVector(40, 700, 300));
            Wall(W, FVector(7760, -560, 150), FVector(260, 40, 300));
            Wall(W, FVector(7760, 560, 150), FVector(260, 40, 300));
            Next(2);
        }
        break;

    case 2:   // is there a map of the floor, and does it know about a wall that was not there before?
        if (bFirst) T->Reach(FVector(7700, 0, 100));
        if (StageT > 2.5f)
        {
            TArray<FVector> Way;
            bool bWhole = false;
            const bool bFound = T->Route(FVector(7850, 0, 100), FVector(7150, 0, 100), Way, &bWhole);
            float Long = 0.f;
            for (int32 N = 1; N < Way.Num(); ++N) Long += FVector::Dist(Way[N - 1], Way[N]);
            Proof(TEXT("finds_a_way_round"), bFound && bWhole && Long > 820.f, FString::Printf(TEXT("700 cm apart with a wall between: a %.0f cm walk in %d legs"), Long, Way.Num() - 1));
            One = Spawn(W, AHollow::StaticClass(), FVector(7850, 0, 100));
            One->bHoldFire = true;
            One->Alert();
            SeenAt = -1.f;
            Next(3);
        }
        break;

    case 3:   // it walks round to you
    {
        AHollow* H = One.Get();
        AimAt(P, FVector(7480, 0, 120));
        const bool bSees = H && !T->Blocked(H->GetActorLocation() + FVector(0, 0, 60), Eye);
        if (bSees || StageT > 8.f)
        {
            Proof(TEXT("comes_round_the_wall"), bSees, FString::Printf(TEXT("%.1f s from behind the wall to a clear view"), StageT));
            Shot(TEXT("03-round-the-wall"));
            One->bHoldFire = false;
            Next(4);
        }
        break;
    }

    case 4:   // shoot the ember out of its hand
    {
        AHollow* H = One.Get();
        if (!H) { Proof(TEXT("ember_bursts_in_hand"), false, TEXT("it went missing")); Next(5); break; }
        AimAt(P, H->GetActorLocation() + FVector(0, 0, 60));
        if (H->State == EHollowState::Windup && H->WindupT > H->WindupTime * .75f)
        {
            Shot(TEXT("04-the-tell"));
            const bool bOpen = !T->Blocked(Eye, H->GetActorLocation() + FVector(0, 0, 60));
            Proof(TEXT("tell_in_the_open"), bOpen, bOpen ? TEXT("you can see it wind up") : TEXT("it wound up out of sight"));
            const FVector Hand = H->EmberHand();
            FHitResult Hit;
            const bool bHit = AHollow::TraceBodies(W, Eye, Eye + (Hand - Eye).GetSafeNormal() * 3000.f, 1.f, Hit);
            const float Was = H->Hp;
            if (bHit) H->TakeShot(10.f, Hit, (Hand - Eye).GetSafeNormal(), P);
            Proof(TEXT("ember_bursts_in_hand"), bHit && Hit.BoneName == TEXT("ember") && H->State != EHollowState::Windup && Was - H->Hp >= 22.f,
                FString::Printf(TEXT("hit %s: the throw is off and it took %.0f"), *Hit.BoneName.ToString(), Was - H->Hp));
            Clear();
            Next(5);
        }
        else if (StageT > 12.f) { Proof(TEXT("ember_bursts_in_hand"), false, TEXT("no throw in 12 s")); Clear(); Next(5); }
        break;
    }

    case 5:   // four of them at full skill, for half a minute
        if (bFirst)
        {
            T->MostAttacking = 0;
            for (const FVector& At : { FVector(7850, -250, 100), FVector(7850, 250, 100), FVector(8100, -500, 100), FVector(8100, 500, 100) })
                if (AHollow* H = Spawn(W, AHollow::StaticClass(), At)) { H->Skill = 2; H->MaxHp = H->Hp = 4000.f; H->CrackBelow = 0.f; H->Alert(); }
        }
        else
        {
            // the bot strafes and shoots at whichever is nearest its sights
            AHollow* Best = nullptr;
            float Near = BIG_NUMBER;
            float Low = 180.f, High = -180.f;
            Covers = Flanks = Dodges = 0;
            for (auto& M : Mine)
            {
                if (!M.IsValid()) continue;
                Covers += M->CoversTaken; Flanks += M->Flanks; Dodges += M->Dodges;
                MaxLead = FMath::Max(MaxLead, M->LastLead);
                if (StageT > 12.f && M->Hp > 2000.f && M == Mine[0]) M->Hp = 2000.f;   // one badly hurt: does it hide?
                const float Yaw = (M->GetActorLocation() - P->GetActorLocation()).Rotation().Yaw;
                Low = FMath::Min(Low, Yaw); High = FMath::Max(High, Yaw);
                const float D = FVector::Dist(M->GetActorLocation(), P->GetActorLocation());
                if (!T->Blocked(Eye, M->GetActorLocation()) && D < Near) { Near = D; Best = M.Get(); }
                if (!bShotCover && M->Tactic == EFBTactic::Cover && M->GetVelocity().Size2D() < 40.f && T->Blocked(Eye, M->GetActorLocation() + FVector(0, 0, 60)))
                {
                    bShotCover = true;
                    UE_LOG(LogFirebird, Display, TEXT("FB_AUTO in cover at (%.0f, %.0f)"), M->GetActorLocation().X, M->GetActorLocation().Y);
                }
            }
            Spread = FMath::Max(Spread, High - Low);
            if (Best) AimAt(P, Best->GetActorLocation() + FVector(0, 0, 20));
            I.Move.X = FMath::Sin(StageT * 1.3f) > 0 ? 1.f : -1.f;
            I.bFireHeld = Best && FMath::Fmod(StageT, 3.f) < 1.6f;
            P->Sparks = P->MaxSparks;
            if (FMath::Abs(P->GetActorLocation().Y) > 650.f || FMath::Abs(P->GetActorLocation().X - Here.X) > 350.f) P->TeleportOwned(Here, 0);
            if (!bShotFight && StageT > 6.f && Best) { bShotFight = true; Shot(TEXT("05-four-of-them")); }
        }
        if (StageT > 30.f)
        {
            Shot(TEXT("06-still-at-it"));
            Proof(TEXT("takes_cover"), Covers > 0 && bShotCover, FString::Printf(TEXT("ran for cover %d times; stood hidden from you: %s"), Covers, bShotCover ? TEXT("yes") : TEXT("no")));
            Proof(TEXT("comes_from_the_side"), Flanks > 0 && Spread > 60.f, FString::Printf(TEXT("%d flanks; at the widest they stood %.0f degrees apart"), Flanks, Spread));
            Proof(TEXT("takes_turns"), T->MostAttacking >= 1 && T->MostAttacking <= 3, FString::Printf(TEXT("never more than %d winding up at once out of 4"), T->MostAttacking));
            Proof(TEXT("aims_ahead"), MaxLead > 40.f, FString::Printf(TEXT("led a running player by up to %.0f cm"), MaxLead));
            Proof(TEXT("hops_out_of_your_aim"), Dodges > 0, FString::Printf(TEXT("%d dodges under fire"), Dodges));
            Clear();
            for (auto& A : Walls) if (A.IsValid()) A->Destroy();
            Spread = 0.f;
            Next(6);
        }
        break;

    case 6:   // two hounds in the open
        if (bFirst)
        {
            P->TeleportOwned(FVector(7600, 0, 100), 0);
            for (float S : { -150.f, 150.f }) if (AHollow* H = Spawn(W, AFBHound::StaticClass(), FVector(8250, S, 80))) { H->Skill = 2; H->bHoldFire = true; H->Alert(); }
        }
        if (Mine.Num() > 1 && Mine[0].IsValid() && Mine[1].IsValid())
        {
            const FVector Me = P->GetActorLocation();
            Spread = FMath::Max(Spread, FMath::Abs(FMath::FindDeltaAngleDegrees((Mine[0]->GetActorLocation() - Me).Rotation().Yaw, (Mine[1]->GetActorLocation() - Me).Rotation().Yaw)));
            AimAt(P, Mine[0]->GetActorLocation());
            if (StageT > 3.f && Steps == 2) { Shot(TEXT("07-hound-circling")); ++Steps; }
        }
        if (StageT > 8.f)
        {
            Proof(TEXT("hounds_surround"), Spread > 100.f, FString::Printf(TEXT("%.0f degrees apart at the widest"), Spread));
            Clear();
            Next(7);
        }
        break;

    case 7:   // how they go: one released, one shot down
        if (bFirst)
            for (float S : { -120.f, 120.f }) Still(Spawn(W, AHollow::StaticClass(), FVector(7980, S, 100)));
        AimAt(P, FVector(7980, 0, 110));
        if (StageT > 1.f && Steps == 3)
        {
            ++Steps;
            Mine[0]->State = EHollowState::Cracked;
            Mine[0]->TakeHit(50.f, FVector::ForwardVector, true, P);
            Mine[1]->TakeHit(500.f, FVector::ForwardVector, false, P);
        }
        if (StageT > 1.5f && Steps == 4) { ++Steps; Shot(TEXT("08-released-and-broken")); }
        if (StageT > 5.f)   // a man lies there a moment before he burns away
        {
            int32 Left = 0;
            for (TActorIterator<AHollow> It(W); It; ++It) ++Left;
            Proof(TEXT("they_burn_away"), Left == 0, FString::Printf(TEXT("%d bodies left after 4 s"), Left));
            Next(9);
        }
        break;

    case 9:
        if (StageT > .5f) { Finish(); Next(200); }
        break;
    default: break;
    }
}
