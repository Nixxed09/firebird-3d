// -FBScenario=arms: every weapon in the table, one after another: take it from a pickup, hold it,
// aim it, fire it, let the recoil settle, reload it. A picture of each step for a person to judge.
// A new weapon is tested here with nothing to add. Bot-played: it shows the rules work, not that
// the guns feel good.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBRange.h"
#include "FBHall.h"
#include "FBWeaponPickup.h"
#include "FBSunBolt.h"
#include "Components/StaticMeshComponent.h"
#include "FBWeapons.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "GameFramework/CharacterMovementComponent.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

// Standalone inspection only. Change the actual holder of the cached
// weapon surfaces without writing a selected hero to the player's save.
void UFirebirdAutomation::TickFinishes(AFirebirdCharacter* P)
{
    if (GetWorld()->GetNetMode() != NM_Standalone || StageT < .5f) return;
    static const FName Holders[] = {TEXT("nix"), TEXT("odo"), TEXT("riley")};
    constexpr int32 Last = 2 * UE_ARRAY_COUNT(Holders);
    if (Stage < Last && Stage % 2 == 0)
    {
        const FName Wanted = Holders[Stage / 2];
        for (int32 Index = 0; Index < FBHeroes::Count; ++Index)
            if (FName(FBHeroes::Get(Index).Id) == Wanted)
            {
                P->Server_SetHero(uint8(Index));
                Next(Stage + 1);
                return;
            }
        Proof(TEXT("holder"), false, Wanted.ToString());
        Finish();
        return;
    }
    auto* Enamel = P->GunFinish(false);
    auto* Metal = P->GunFinish(true);
    auto HasFinish = [&](USceneComponent* Root, UMaterialInterface* Material)
    {
        if (!Root) return false;
        TArray<USceneComponent*> Parts;
        Root->GetChildrenComponents(true, Parts);
        for (auto* Part : Parts)
            if (const auto* Mesh = Cast<UMeshComponent>(Part))
                if (Mesh->IsRegistered() && Mesh->GetMaterials().Contains(Material)) return true;
        return false;
    };
    auto* View = P->ViewRoots.FindRef(0);
    auto* Body = P->BodyRoots.FindRef(0);
    if (Stage == 1)
    {
        auto Coated = [&](UStaticMeshComponent* Part)
        {
            const int32 Slot = Part ? Part->GetMaterialIndex(TEXT("M_CaseSteel")) : INDEX_NONE;
            return Slot != INDEX_NONE && Part->GetMaterial(Slot) == Enamel;
        };
        Proof(TEXT("shield"), Coated(P->GunBody) && Coated(P->GunGate),
              TEXT("holder enamel on recoil shield and hinged loading gate"));
        Proof(TEXT("inlays"), HasFinish(P->GunCylinder, Enamel) && HasFinish(P->GunBody, Metal)
            && HasFinish(Body, Enamel) && HasFinish(Body, Metal) && View != Body && Body && View,
            TEXT("barrel and moving drum, both distances"));
    }
    if (Stage < Last)
    {
        Shot(FString::Printf(TEXT("%02d-%s"), 1 + Stage / 2, FBHeroes::Get(P->HeroIndex).Id));
        Next(Stage + 1);
        return;
    }
    bool bMatches = true;
    TSet<FColor> Dyes;
    const uint8 Original = P->HeroIndex;
    for (int32 Index = 0; Index < FBHeroes::Count; ++Index)
    {
        P->HeroIndex = uint8(Index);
        P->OnRep_HeroIndex();
        const auto& Hero = FBHeroes::Get(Index);
        FLinearColor E = FLinearColor::Black, M = FLinearColor::Black;
        bMatches &= Enamel->GetVectorParameterValue(FName(TEXT("Color")), E)
            && Metal->GetVectorParameterValue(FName(TEXT("Color")), M)
            && E.Equals(FMath::Lerp(Hero.Coat, Hero.Trim, .16f) * FLinearColor(.34f, .34f, .34f, 1.f))
            && M.Equals(Hero.Metal)
            && Enamel == P->GunFinish(false) && Metal == P->GunFinish(true);
        Dyes.Add(E.ToFColorSRGB());
    }
    P->HeroIndex = Original;
    P->OnRep_HeroIndex();
    Proof(TEXT("roster"), bMatches && Dyes.Num() == FBHeroes::Count && P->Drum == 6,
          FString::Printf(TEXT("%d distinct enamels, %d rounds"), Dyes.Num(), P->Drum));
    int32 Fitted = 0;
    for (uint8 Kind = 1; Kind < uint8(EFBWeapon::Count); ++Kind)
    {
        auto* Near = P->ViewWeapon(Kind);
        auto* Far = P->BodyWeapon(Kind);
        if (HasFinish(Near, Metal) && HasFinish(Far, Metal)) ++Fitted;
        if (Near) Near->SetVisibility(false, true);
        if (Far) Far->SetVisibility(false, true);
    }
    Proof(TEXT("fittings"), Fitted == int32(EFBWeapon::Count) - 1,
          FString::Printf(TEXT("%d long guns, both distances"), Fitted));
    Finish();
}

namespace FBArms
{
    TSet<TWeakObjectPtr<AFBSunBolt>> Rockets;
    bool RocketShape = false, RocketMoved = false, RocketGone = false;
    bool FireShotPending = false;
    FVector RocketStart = FVector::ZeroVector;
    int32 Kind = 0;
    TWeakObjectPtr<AHollow> Target;
    TWeakObjectPtr<AFBWeaponPickup> Pickup;
    float PitchBefore = 0.f, PitchTop = 0.f, DealtBefore = 0.f;
    int32 DrumBefore = 0, SparksBefore = 0, HitsBefore = 0, WeakBefore = 0;

    // how far the gun's moving parts have travelled from rest
    TArray<FVector> Rest;
    float Travel = 0.f;
    void WatchParts(const AFirebirdCharacter* P, bool bRest)
    {
        const USkeletalMeshComponent* R = P->HeldRig();
        if (!R) return;
        if (bRest) { Rest.Reset(); Travel = 0.f; }
        for (int32 i = 0; i < R->GetNumBones(); ++i)
        {
            const FTransform T = R->GetSocketTransform(R->GetBoneName(i), RTS_Component);
            const FVector Tip = T.TransformPositionNoScale(FVector(7, 7, 7));   // a point off the pivot, so turning counts
            if (bRest) Rest.Add(Tip);
            else if (Rest.IsValidIndex(i)) Travel = FMath::Max(Travel, float(FVector::Dist(Tip, Rest[i])));
        }
    }

    AHollow* Stand(UWorld* W, const FVector& At)
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        AHollow* H = W->SpawnActor<AHollow>(AHollow::StaticClass(), At, FRotator(0, 180, 0), Args);
        if (H) { H->bHoldFire = true; H->GetCharacterMovement()->DisableMovement(); }
        return H;
    }
}

// On LAN: the host gives everyone the next gun every few seconds. Each computer then proves that its
// own gun arrived, hurt something through the host, and that the other player's gun shows too.
namespace FBCarry { TMap<uint8, float> Dealt; TSet<uint8> Seen; float Last = 0.f; float GiveAt = 0.f; int32 Turn = 0; bool bKilled = false, bWasDead = false, bProved = false, bLiftKill = false, bLiftProved = false, bSawLift = false, bDownArmed = false; float BackAt = 0.f; }

void UFirebirdAutomation::TickCarry(AFirebirdCharacter* P, AFBHall* Hall)
{
    using namespace FBCarry;
    if (!FParse::Param(FCommandLine::Get(), TEXT("FBCarry")) || Hall->Wave == 0) return;
    const float Now = GetWorld()->GetTimeSeconds();
    constexpr int32 Others = int32(EFBWeapon::Count) - 1;
    // "When you die you lose all your loot except the base gun": everyone dies once, holding good guns
    if (P->HasAuthority() && !bKilled && Turn >= 4 && Now > GiveAt - 1.f)
    {
        bKilled = true;
        GiveAt = Now + 8.f;
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) { It->Held[0].Rarity = 3; It->Hurt(9999.f, It->GetActorLocation() + FVector(0, 0, 100)); }
    }
    if (P->bDead) { bWasDead = true; BackAt = Now; }
    else if (bWasDead && !bProved && Now > BackAt + 1.f)
    {
        bProved = true;
        Proof(TEXT("death_loses_guns"), P->Held[0].Kind == 0 && P->Held[0].Rarity == 0 && P->Held[1].IsEmpty() && P->Held[2].IsEmpty() && P->Slot == 0,
            FString::Printf(TEXT("sixgun rarity %d, slot 2 %s, slot 3 %s"), P->Held[0].Rarity, P->Held[1].IsEmpty() ? TEXT("empty") : TEXT("FULL"), P->Held[2].IsEmpty() ? TEXT("empty") : TEXT("FULL")));
    }
    // and a friend who lifts you keeps your guns: later only P2 falls, P1 comes for them (FBRespawn.cpp)
    if (P->HasAuthority() && bProved && !bLiftKill && Turn >= 7)
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            if (It->PlayerIndex == 1 && !It->bDead && !It->Held[1].IsEmpty())
            {
                bLiftKill = true;
                GiveAt = Now + 30.f;
                It->ProtectedUntil = 0.f;
                It->Hurt(9999.f, It->GetActorLocation() + FVector(0, 0, 100));
            }
    if (P->PlayerIndex == 1 && bProved && !bLiftProved)
    {
        if (P->bDead && Hall->Lifted(1)) bSawLift = true;
        if (P->bDead && !P->Held[1].IsEmpty()) bDownArmed = true;
        if (!P->bDead && bDownArmed && (bSawLift || Now > BackAt + 15.f))
        {
            bLiftProved = true;
            Proof(TEXT("lift_keeps_guns"), bSawLift && !P->Held[1].IsEmpty() && P->Health < P->MaxHealth,
                FString::Printf(TEXT("lifted=%d slot 2 %s health %.0f"), bSawLift, P->Held[1].IsEmpty() ? TEXT("empty") : TEXT("kept"), P->Health));
        }
    }
    if (P->HasAuthority() && Now > GiveAt)
    {
        GiveAt = Now + 5.f;
        int32 Seat = 0;
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It, ++Seat)
        {
            FFBHeld Dropped;
            It->GiveWeapon(uint8(1 + (Turn + Seat * 2) % Others), uint8(Turn % 5), true, Dropped);
            It->Sparks = It->MaxSparks;
        }
        ++Turn;
    }
    if (P->DamageDealt > Last) Dealt.FindOrAdd(P->WeaponKind()) += P->DamageDealt - Last;
    Last = P->DamageDealt;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
        if (*It != P && It->WeaponKind() != 0 && It->ShowsBodyWeapon(It->WeaponKind())) Seen.Add(It->WeaponKind());
}

void UFirebirdAutomation::ProveCarry(AFirebirdCharacter* P)
{
    if (!FParse::Param(FCommandLine::Get(), TEXT("FBCarry"))) return;
    Proof(TEXT("death_rule_tested"), FBCarry::bProved, TEXT("died once and came back"));
    FString List;
    int32 Guns = 0;
    for (const auto& D : FBCarry::Dealt) { Guns += D.Key != 0; List += FString::Printf(TEXT("%s %.0f  "), FBWeapons::Get(D.Key).Id, D.Value); }
    Proof(TEXT("carry_guns_hurt"), Guns >= 3, List);
    Proof(TEXT("carry_friend_gun_shown"), FBCarry::Seen.Num() >= 3, FString::Printf(TEXT("%d kinds seen in the other player's hand"), FBCarry::Seen.Num()));
}

void UFirebirdAutomation::TickArms(AFirebirdCharacter* P, float Dt)
{
    using namespace FBArms;
    FFirebirdInput& I = P->Input;
    I = FFirebirdInput();
    const bool bFirst = StageT <= Dt * 1.5f;
    const bool RocketOnly = Scenario == TEXT("rocket");
    if (Stage == 0 && bFirst) Kind = RocketOnly ? int32(EFBWeapon::SunLance) : 0;
    auto At = [&](float T) { return StageT >= T && StageT < T + Dt; };   // true on exactly one frame
    const FFBWeaponDef& D = FBWeapons::Get(uint8(Kind));
    auto Name = [&](const TCHAR* Step) { return FString::Printf(TEXT("%d-%s-%s"), Kind + 1, D.Id, Step); };
    const FVector Here(6450, 0, 100);
    auto Look = [&] { if (Target.IsValid()) AimAt(P, Target->GetActorLocation() + FVector(0, 0, 22)); };

    if (Stage == 0)
    {
        if (bFirst)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            TArray<AHollow*> Old;
            for (TActorIterator<AHollow> It(GetWorld()); It; ++It) Old.Add(*It);
            for (AHollow* H : Old) H->Destroy();
            for (TActorIterator<AFBRange> It(GetWorld()); It; ++It) It->SetActorTickEnabled(false);   // no waves while we measure
            P->TeleportOwned(Here, 0);
        }
        // The damage-direction mark, once: a hit from behind, then one from the front-left (no health is taken).
        if (Kind == 0)
        {
            const FVector Fwd = P->GetControlRotation().Vector().GetSafeNormal2D(), Left(Fwd.Y, -Fwd.X, 0.f);   // +Y is right in Unreal
            if (At(1.0f)) { P->LastHurtFrom = P->GetActorLocation() - Fwd * 600.f; P->HurtDirT = 1.f; P->DamageFlash = .45f; }
            if (At(1.15f)) Shot(TEXT("0-hurt-behind"));
            if (At(1.7f)) { P->LastHurtFrom = P->GetActorLocation() + (Fwd + Left) * 500.f; P->HurtDirT = 1.f; }
            if (At(1.85f)) Shot(TEXT("0-hurt-front-left"));
        }
        if (StageT > 2.5f) Next(1);
        return;
    }
    switch (Stage)
    {
    case 1:   // a fresh target and a full pocket, then the weapon from a pickup
        if (bFirst)
        {
            for (TActorIterator<AHollow> It(GetWorld()); It; ++It) It->SetActorHiddenInGame(true), It->SetLifeSpan(.01f);
            P->TeleportOwned(Here, 0);
            P->Sparks = P->MaxSparks;
            if (Kind > 0)
            {
                Pickup = GetWorld()->SpawnActor<AFBWeaponPickup>(Here + FVector(170, 0, -100), FRotator::ZeroRotator);
                if (Pickup.IsValid()) Pickup->Fill(uint8(Kind), uint8(Kind % 5));
            }
        }
        if (Kind == 0) { if (StageT > .6f) Next(2); break; }
        if (StageT < .9f) AimAt(P, Here + FVector(170, 0, -30));
        if (At(.8f)) Shot(Name(TEXT("a-pickup")));
        if (At(.9f))
        {
            Proof(FString::Printf(TEXT("%s_pickup_in_reach"), D.Id), P->NearPickup() == Pickup.Get() && Pickup.IsValid(), TEXT("the prompt offers it"));
            I.bUse = true;
        }
        if (StageT > 1.1f)
        {
            Proof(FString::Printf(TEXT("%s_taken_and_in_hand"), D.Id), P->WeaponKind() == Kind && P->Drum == D.Mag,
                FString::Printf(TEXT("slot %d holds %s, %d loaded"), P->Slot + 1, P->Weapon().Id, P->Drum));
            if (Pickup.IsValid()) Pickup->Destroy();
            Next(2);
        }
        break;
    case 2:   // hip
        if (bFirst) Target = Stand(GetWorld(), Here + FVector(Kind == int32(EFBWeapon::CoachGun) ? 420 : 900, 0, 0));
        Look();
        if (StageT > 1.1f)
        {
            Proof(FString::Printf(TEXT("%s_ready"), D.Id), P->EquipT <= 0.f, FString::Printf(TEXT("%.2f s left to draw"), P->EquipT));
            Shot(Name(TEXT("b-hip")));
            Next(3);
        }
        break;
    case 3:   // aim
        I.bAimHeld = true;
        Look();
        if (StageT > .7f)
        {
            Proof(FString::Printf(TEXT("%s_aims"), D.Id), P->AimBlend > .98f && P->SpreadDeg <= D.Stand * D.AimedSpread + .02f,
                FString::Printf(TEXT("aim %.2f, cone %.2f deg"), P->AimBlend, P->SpreadDeg));
            if (!D.SightRear.IsZero())
            {
                // both ends of the sights must sit on the crosshair, or both the same hold under it (D.HoldUnder)
                const FVector2D Off = P->SightError();
                Proof(FString::Printf(TEXT("%s_sights_line_up"), D.Id), FMath::Abs(Off.X - D.HoldUnder) < .4f && FMath::Abs(Off.Y - D.HoldUnder) < .4f,
                    FString::Printf(TEXT("rear %.2f deg, front %.2f deg off (hold %.1f)"), Off.X, Off.Y, D.HoldUnder));
            }
            Shot(Name(TEXT("c-aim")));
            Next(4);
        }
        break;
    case 4:   // one aimed shot at a body, with nobody correcting the climb
        I.bAimHeld = true;
        if (bFirst)
        {
            PitchBefore = PitchTop = FRotator::NormalizeAxis(P->GetControlRotation().Pitch);
            DrumBefore = P->Drum; SparksBefore = P->Sparks; DealtBefore = P->DamageDealt; HitsBefore = P->ConfirmedHits;
            Rockets.Reset();
            FireShotPending = false;
            RocketShape = RocketMoved = RocketGone = false;
        }
        WatchParts(P, bFirst);
        if (At(.1f)) I.bFirePressed = true;
        if (Kind == int32(EFBWeapon::SunLance))
        {
            bool Visible = false;
            for (TActorIterator<AFBSunBolt> It(GetWorld()); It; ++It)
            {
                if (It->GetOwner() != P || It->IsHidden()) continue;
                Visible = true;
                if (Rockets.IsEmpty())
                {
                    RocketStart = It->GetActorLocation();
                    int32 Fins = 0;
                    bool Casing = false, Plume = false, Solid = false;
                    TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
                    for (const auto* Part : Parts)
                    {
                        Fins += Part->GetName().StartsWith(TEXT("Vane")) ? 1 : 0;
                        Casing |= Part->GetFName() == "Casing";
                        Plume |= Part->GetFName() == "Plume";
                        Solid |= Part->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
                    }
                    RocketShape = Fins == 4 && Casing && Plume && !Solid;
                }
                Rockets.Add(TWeakObjectPtr<AFBSunBolt>(*It));
                if (!RocketMoved && FVector::Dist(RocketStart, It->GetActorLocation()) > 80.f)
                {
                    RocketMoved = true;
                    Shot(Name(TEXT("rocket-flight")));
                }
            }
            if (!Visible && RocketMoved) RocketGone = true;
        }
        PitchTop = FMath::Max(PitchTop, FRotator::NormalizeAxis(P->GetControlRotation().Pitch));
        // Unreal keeps only the last screenshot request of a frame. At 30 fps
        // the first 80 cm of flight and the normal firing picture coincide.
        if (At(.1f + 2.f * Dt)) FireShotPending = true;
        if (FireShotPending && !bShotTaken)
        {
            Shot(Name(TEXT("d-fire")));
            FireShotPending = false;
        }
        if (D.bCycleShot && At(.1f + D.Interval * .45f)) Shot(Name(TEXT("e-cycle")));
        if (StageT > 1.4f)
        {
            const float Pitch = FRotator::NormalizeAxis(P->GetControlRotation().Pitch);
            const float Climb = PitchTop - PitchBefore, Left = Pitch - PitchBefore;
            if (Kind == int32(EFBWeapon::SunLance))
                Proof(TEXT("rocket_flight"), Rockets.Num() == 1 && RocketShape && RocketMoved && RocketGone,
                    FString::Printf(TEXT("actors=%d shape=%d moved=%d gone=%d"), Rockets.Num(), RocketShape, RocketMoved, RocketGone));
            Proof(FString::Printf(TEXT("%s_one_shot_one_round"), D.Id), DrumBefore - P->Drum == 1 || (D.Mag == 1 && P->IsReloading()) || (D.Mag == 1 && P->Drum <= 1),
                FString::Printf(TEXT("%d to %d loaded"), DrumBefore, P->Drum));
            Proof(FString::Printf(TEXT("%s_spends_sparks"), D.Id), SparksBefore - P->Sparks == D.SparkCost, FString::Printf(TEXT("%d sparks"), SparksBefore - P->Sparks));
            Proof(FString::Printf(TEXT("%s_hurts"), D.Id), P->ConfirmedHits > HitsBefore && P->DamageDealt > DealtBefore,
                FString::Printf(TEXT("%.0f damage at %.0f m"), P->DamageDealt - DealtBefore, Target.IsValid() ? P->GetDistanceTo(Target.Get()) / 100.f : 0.f));
            Proof(FString::Printf(TEXT("%s_climbs_and_settles"), D.Id), Climb > D.KickUp * .3f && Left < Climb * .6f,
                FString::Printf(TEXT("climbed %.2f deg, %.2f left"), Climb, Left));
            if (D.bCycleShot) Proof(FString::Printf(TEXT("%s_parts_move_per_shot"), D.Id), Travel > 1.f, FString::Printf(TEXT("%.1f cm"), Travel));
            Next(5);
        }
        break;
    case 5:   // the head: a weak spot pays more
        I.bAimHeld = true;
        if (bFirst)
        {
            if (Target.IsValid()) Target->Destroy();
            Target = Stand(GetWorld(), Here + FVector(Kind == int32(EFBWeapon::CoachGun) ? 420 : 900, 0, 0));
            WeakBefore = P->WeakHits;
            P->Sparks = P->MaxSparks;
        }
        if (Target.IsValid())
        {
            TArray<FFBHitZone, TInlineAllocator<16>> Zones;
            Target->HitZones(Zones);
            for (const FFBHitZone& Z : Zones) if (Z.Part == TEXT("head")) AimAt(P, FMath::Lerp(Z.A, Z.B, .75f));
        }
        if (StageT > .6f && StageT < .6f + Dt) { if (P->Drum == 0 && !P->IsReloading()) I.bReload = true; }
        if (StageT > D.Reload + 1.f && P->WeakHits == WeakBefore && P->Drum > 0 && !P->IsReloading()) I.bFirePressed = At(D.Reload + 1.1f);
        if (At(D.Reload + 1.1f) && Target.IsValid())
        {
            FHitResult Hit;
            const FVector Eye = P->Camera->GetComponentLocation();
            AHollow::TraceBodies(GetWorld(), Eye, Eye + P->GetControlRotation().Vector() * 3000.f, 6.f, Hit);
            TArray<FFBHitZone, TInlineAllocator<16>> Zones;
            Target->HitZones(Zones);
            for (const FFBHitZone& Z : Zones) UE_LOG(LogFirebird, Display, TEXT("FB_ARMS zone %s z %.0f to %.0f, radius %.0f"), *Z.Part.ToString(), Z.A.Z, Z.B.Z, Z.Radius);
            UE_LOG(LogFirebird, Display, TEXT("FB_ARMS head shot meets %s at %s, drum %d"), *Hit.BoneName.ToString(), *Hit.ImpactPoint.ToString(), P->Drum);
        }
        if (StageT > D.Reload + 2.f)
        {
            if (D.BoltSpeed <= 0.f) Proof(FString::Printf(TEXT("%s_weak_spot"), D.Id), P->WeakHits > WeakBefore, FString::Printf(TEXT("%d weak hits"), P->WeakHits - WeakBefore));
            Next(6);
        }
        break;
    case 6:   // hold the trigger: the rhythm is the table's, the cone opens, then the reload
        if (bFirst) { DrumBefore = P->Drum; if (Target.IsValid()) Target->Destroy(); P->Sparks = P->MaxSparks; AimAt(P, Here + FVector(2000, 0, 60)); }
        I.bFireHeld = P->Drum > 0 && StageT < 1.f;
        if (At(.7f)) Shot(Name(TEXT("f-burst")));
        if (D.bAuto && At(.95f))   // held down, the cone has to open, and stay usable
            Proof(FString::Printf(TEXT("%s_spreads_when_held"), D.Id), P->SpreadDeg > D.Stand + .3f && P->SpreadDeg < D.Stand + D.BloomMax + .01f, FString::Printf(TEXT("%.2f deg after a second, %.2f rested"), P->SpreadDeg, D.Stand));
        if (At(1.f) && D.bAuto) Proof(FString::Printf(TEXT("%s_fire_rate"), D.Id), FMath::Abs((DrumBefore - P->Drum) - 1.f / D.Interval) <= 2.f,
            FString::Printf(TEXT("%d shots in a second"), DrumBefore - P->Drum));
        if (StageT > 1.4f) Next(7);
        break;
    case 7:
        if (bFirst) { P->Drum = FMath::Min(P->Drum, D.Mag - 1); I.bReload = true; }   // never already full
        WatchParts(P, bFirst);
        if (At(D.Reload * .5f)) Shot(Name(TEXT("g-reload")));
        if (StageT > D.Reload * 2.f + .6f)
        {
            Proof(FString::Printf(TEXT("%s_reloads"), D.Id), P->Drum == D.Mag && !P->IsReloading(), FString::Printf(TEXT("%d of %d"), P->Drum, D.Mag));
            if (D.bCycleReload) Proof(FString::Printf(TEXT("%s_parts_move_in_reload"), D.Id), Travel > 1.f, FString::Printf(TEXT("%.1f cm"), Travel));
            if (RocketOnly) { Finish(); Next(200); break; }
            if (++Kind < int32(EFBWeapon::Count)) { Next(1); break; }
            Kind = 0;
            Next(8);
        }
        break;
    case 8:   // three slots: the sixgun never leaves the first, and the keys and the wheel reach them all
        if (At(.1f)) I.Slot = 1;
        if (At(.4f)) Proof(TEXT("slot_1_is_the_sixgun"), P->Slot == 0 && P->WeaponKind() == 0, P->Weapon().Id);
        if (At(.5f)) I.Cycle = -1;
        if (At(.8f)) Proof(TEXT("wheel_wraps_to_slot_3"), P->Slot == 2, FString::Printf(TEXT("slot %d"), P->Slot + 1));
        if (At(.9f)) { P->ResetWeapons(); }
        if (At(1.2f)) Proof(TEXT("reset_leaves_the_sixgun"), P->Slot == 0 && P->Held[1].IsEmpty() && P->Held[2].IsEmpty(), P->Weapon().Id);
        if (StageT > 1.4f) { Finish(); Next(200); }
        break;
    default: break;
    }
}
