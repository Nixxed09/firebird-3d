// -FBScenario=ashgate: Live in-game playtest & proof runner for Fractal Ashgate arenas
// (L_TownTwinDay and L_TownSubwayDay). Verifies spawn/site clearances, live zero-reload
// Day <-> Night transformation (RealmSky + FBHour pieces + AFBGate portals), breachable
// barricades & persistent match marks, pneumatic launch vents, and co-op Ping/Salute.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBHall.h"
#include "FBAshgateWorld.h"
#include "FBBuriedStalker.h"
#include "FBGate.h"
#include "FBLaunchVent.h"
#include "FBRealmSkyActor.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

static AFBGate* FindGateById(UWorld* W, FName Id)
{
    if (!W) return nullptr;
    for (TActorIterator<AFBGate> It(W); It; ++It)
        if (It->GateId == Id) return *It;
    return nullptr;
}

static bool HasVisibleHourActor(UWorld* W, const TCHAR* SubTag)
{
    if (!W) return false;
    for (TActorIterator<AActor> It(W); It; ++It)
    {
        if (Cast<AFBGate>(*It)) continue;
        for (const FName& T : It->Tags)
        {
            if (T.ToString().Contains(SubTag) && !It->IsHidden())
                return true;
        }
    }
    return false;
}

void UFirebirdAutomation::TickAshgate(AFirebirdCharacter* P, float Dt)
{
    UWorld* W = GetWorld();
    if (!W || !P) return;

    const FString MapName = W->GetMapName();
    const bool bSubway = MapName.Contains(TEXT("Subway"));
    const bool bCanton = MapName.Contains(TEXT("Canton"));
    const bool bHarbor = MapName.Contains(TEXT("Harbor"));
    const FName BreachGateId = bHarbor ? FName(TEXT("gate_harbor_mid_breach")) : bCanton ? FName(TEXT("gate_canton_mid_breach")) : FName(TEXT("gate_twin_mid_breach"));
    const FVector BreachPos = bHarbor ? FVector(0.f, 720.f, 105.f) : bCanton ? FVector(0.f, -540.f, 105.f) : FVector(0.f, -320.f, 105.f);
    const FVector BreachShooter = bHarbor ? FVector(0.f, 440.f, 108.f) : bCanton ? FVector(-280.f, -540.f, 108.f) : FVector(340.f, -320.f, 108.f);
    AFBAshgateWorld* Ash = AFBAshgateWorld::Get(W);
    AFBRealmSkyActor* Sky = AFBRealmSkyActor::Get(W);
    AFirebirdHUD* Hud = nullptr;
    if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
        Hud = Cast<AFirebirdHUD>(PC->GetHUD());

    P->Input = FFirebirdInput();

    // Helper: check a world location has solid floor and zero static capsule overlap
    auto CheckClear = [&](const FVector& At, FString& Bad)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(AshClear), false, P);
        const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        FHitResult Floor;
        const bool bFloor = W->LineTraceSingleByObjectType(Floor, At + FVector(0, 0, 30), At - FVector(0, 0, 220), Solid, Q) && Floor.ImpactNormal.Z > .85f;
        if (!bFloor || W->OverlapAnyTestByObjectType(Floor.ImpactPoint + FVector(0, 0, 96), FQuat::Identity, Solid, FCollisionShape::MakeCapsule(38.f, 88.f), Q))
            Bad += FString::Printf(TEXT(" (%.0f,%.0f,%.0f)"), At.X, At.Y, At.Z);
    };

    if (Stage == 0)
    {
        if (StageT <= Dt * 1.5f)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            if (bSubway)
            {
                P->TeleportOwned(FVector(-880.f, 620.f, -1032.f), -32.f);
                AimAt(P, FVector(0.f, 0.f, -960.f));
            }
            else if (bHarbor)
            {
                P->TeleportOwned(FVector(-1240.f, -620.f, 108.f), 20.f);
                AimAt(P, FVector(0.f, -240.f, 520.f));
            }
            else if (bCanton)
            {
                P->TeleportOwned(FVector(-1180.f, -120.f, 108.f), 8.f);
                AimAt(P, FVector(0.f, 60.f, 220.f));
            }
            else
            {
                P->TeleportOwned(FVector(-520.f, -560.f, 108.f), 34.f);
                AimAt(P, FVector(120.f, -40.f, 140.f));
            }
        }
        if (StageT < 4.0f) return;

        // Core world + clearance proofs in Day state
        Proof(TEXT("ashgate_world_and_sky_present"), Ash && Sky && Sky->GetLastConditions().bValid,
            FString::Printf(TEXT("world=%d sky=%d valid=%d"), Ash != nullptr, Sky != nullptr, Sky ? Sky->GetLastConditions().bValid : 0));

        FString BadStarts;
        int32 Starts = 0;
        for (TActorIterator<APlayerStart> It(W); It; ++It, ++Starts)
            CheckClear(It->GetActorLocation(), BadStarts);
        Proof(TEXT("player_starts_clear"), Starts == 4 && BadStarts.IsEmpty(),
            FString::Printf(TEXT("%d starts%s"), Starts, *BadStarts));

        FString BadSites;
        const FFBPlace& Place = AFBHall::TownPlace(W);
        for (const FVector& S : Place.Sites) CheckClear(S, BadSites);
        for (const FVector& B : Place.Boss) CheckClear(B, BadSites);
        Proof(TEXT("enemy_and_boss_sites_clear"), BadSites.IsEmpty(),
            BadSites.IsEmpty() ? FString::Printf(TEXT("%d sites + %d boss"), Place.Sites.Num(), Place.Boss.Num()) : BadSites);

        // Co-op joy proof: Ping + Bell Salute live on HUD
        P->Server_Ping(bSubway ? FVector(0.f, 0.f, -920.f) : FVector(0.f, 0.f, 220.f), TEXT("PUSH HERE"), false);
        P->Server_Salute();
        const bool bPingOk = Hud && Hud->WorldPings.Num() > 0;
        Proof(TEXT("coop_ping_and_salute"), bPingOk && P->SaluteCount > 0,
            FString::Printf(TEXT("pings=%d salutes=%d"), Hud ? Hud->WorldPings.Num() : 0, P->SaluteCount));

        if (bSubway)
        {
            AFBGate* CulvW = FindGateById(W, FName(TEXT("gate_subway_culvert_w")));
            AFBGate* CulvE = FindGateById(W, FName(TEXT("gate_subway_culvert_e")));
            Proof(TEXT("subway_day_state"),
                CulvW && CulvW->IsShut() && CulvE && CulvE->IsShut() && HasVisibleHourActor(W, TEXT("dawn,day")),
                TEXT("culvert shut + day train visible"));
            Shot(TEXT("01-subway-day-live"));
        }
        else
        {
            AFBGate* MidB = FindGateById(W, BreachGateId);
            Proof(bHarbor ? TEXT("harbor_day_state") : bCanton ? TEXT("canton_day_state") : TEXT("twin_day_state"),
                MidB && !MidB->IsShut() && HasVisibleHourActor(W, TEXT("dawn,day")),
                TEXT("mid breach gate open + day market stalls visible"));
            Shot(bHarbor ? TEXT("01-harbor-day-live") : bCanton ? TEXT("01-canton-day-live") : TEXT("01-twin-day-live"));
        }
        Next(1);
        return;
    }

    // ---- SUBWAY BRANCH ---------------------------------------------------------
    if (bSubway)
    {
        static float VentPeakZ = -99999.f;
        if (Stage == 1)
        {
            if (StageT <= Dt * 1.5f)
            {
                VentPeakZ = -99999.f;
                // Drop right onto North Platform pneumatic launch vent (-780, 560, -1140)
                P->TeleportOwned(FVector(-780.f, 560.f, -1045.f), 90.f);
                AimAt(P, FVector(-780.f, 1100.f, -720.f));
            }
            VentPeakZ = FMath::Max(VentPeakZ, P->GetActorLocation().Z);
            if (StageT < 0.85f) return;
            Proof(TEXT("pneumatic_vent_launches_to_mezzanine"), VentPeakZ > -760.f,
                FString::Printf(TEXT("peak Z=%.0f (platform -1140, mezzanine -780)"), VentPeakZ));
            Shot(TEXT("02-subway-vent-launch"));
            Next(2);
            return;
        }
        if (Stage == 2)
        {
            // Capture Dawn & Dusk on the concourse BEFORE descending into the Buried Stalker's lair
            if (StageT <= Dt * 1.5f)
            {
                P->TeleportOwned(FVector(-880.f, 620.f, -1032.f), -32.f);
                AimAt(P, FVector(0.f, 0.f, -960.f));
                if (Ash) Ash->SetHour(FName(TEXT("dawn")), true);
            }
            if (StageT < 1.0f) return;
            Shot(TEXT("03-subway-dawn-live"));
            Next(3);
            return;
        }
        if (Stage == 3)
        {
            if (StageT <= Dt * 1.5f)
            {
                if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
            }
            if (StageT < 1.0f) return;
            const bool bClockOk = Sky && Sky->GetLastLighting().bSunActive && Sky->GetLastLighting().bLampsLit && Sky->GetLastConditions().Sun.Az > 200.0;
            Proof(TEXT("skyclock_4hour_cycle"), bClockOk,
                FString::Printf(TEXT("hour=%s sun_alt=%.1f sun_az=%.1f lamps=%d sky=%.2f"),
                    Ash ? *Ash->ActiveHour.ToString() : TEXT("?"),
                    Sky ? Sky->GetLastConditions().Sun.Alt : -1.0,
                    Sky ? Sky->GetLastConditions().Sun.Az : -1.0,
                    Sky ? int32(Sky->AreLampsLit()) : 0,
                    Sky ? Sky->GetLastLighting().SkyIntensity : 0.f));
            Shot(TEXT("04-subway-dusk-live"));
            Next(4);
            return;
        }
        if (Stage == 4)
        {
            if (StageT <= Dt * 1.5f)
            {
                if (Ash) Ash->SetHour(FName(TEXT("night")), true);
            }
            if (StageT < 1.2f) return;
            AFBGate* CulvW = FindGateById(W, FName(TEXT("gate_subway_culvert_w")));
            AFBGate* CulvE = FindGateById(W, FName(TEXT("gate_subway_culvert_e")));
            Proof(TEXT("subway_live_night_swap"),
                Ash && Ash->ActiveHour == FName(TEXT("night")) &&
                CulvW && !CulvW->IsShut() && CulvE && !CulvE->IsShut() &&
                !HasVisibleHourActor(W, TEXT("dawn,day")) && HasVisibleHourActor(W, TEXT("dusk,night")),
                TEXT("day train cleared + night train/lanterns active + culvert unbarred"));
            Shot(TEXT("05-subway-night-live"));
            Next(5);
            return;
        }
        if (Stage == 5)
        {
            // Voluntary descent down the chiseled marble stairwell into Stratum -2 ("The Sunken Vault")
            if (StageT <= Dt * 1.5f)
            {
                P->TeleportOwned(FVector(0.f, -1500.f, -1140.f), -90.f);
                AimAt(P, FVector(0.f, -2540.f, -1660.f));
            }
            if (StageT < 0.75f) return;
            Shot(TEXT("06-subway-sunken-stairs"));
            Next(6);
            return;
        }
        if (Stage == 6)
        {
            // Step onto the open flooded black-marble deep vault floor (past stair foot Y=-3580), wake The Buried Stalker, and verify dread + U2 Relic Twist!
            if (StageT <= Dt * 1.5f)
            {
                P->TeleportOwned(FVector(0.f, -3660.f, -1932.f), -90.f);
                AimAt(P, FVector(80.f, -4340.f, -1905.f));
                for (TActorIterator<AFBBuriedStalker> It(W); It; ++It)
                {
                    It->TriggerRelicTwist();
                }
            }
            if (StageT < 0.85f) return;
            AFBBuriedStalker* Stalker = nullptr;
            for (TActorIterator<AFBBuriedStalker> It(W); It; ++It) { Stalker = *It; break; }
            const bool bVaultOk = Stalker != nullptr
                && P->VaultDread > 0.25f
                && Stalker->IsRelicTaken()
                && Stalker->StalkerPhase != EFBStalkerPhase::Lurking;
            Proof(TEXT("sunken_vault_dread_and_stalker_active"), bVaultOk,
                FString::Printf(TEXT("stalker=%d dread=%.2f phase=%d alert=%.2f relic_twist=%d"),
                    Stalker != nullptr, P->VaultDread, Stalker ? int32(Stalker->StalkerPhase) : -1,
                    Stalker ? Stalker->Alertness : 0.f, Stalker ? int32(Stalker->IsRelicTaken()) : 0));
            Shot(TEXT("07-subway-sunken-vault"));
            Finish();
            Next(200);
            return;
        }
        return;
    }

    // ---- TWIN YARDS, CANTON & HARBOR BRANCH ------------------------------------
    if (Stage == 1)
    {
        if (StageT <= Dt * 1.5f)
        {
            if (bHarbor)
            {
                P->TeleportOwned(FVector(-1240.f, -620.f, 108.f), 20.f);
                AimAt(P, FVector(0.f, -240.f, 520.f));
            }
            else if (bCanton)
            {
                P->TeleportOwned(FVector(-1180.f, -120.f, 108.f), 8.f);
                AimAt(P, FVector(0.f, 60.f, 220.f));
            }
            else
            {
                P->TeleportOwned(FVector(-520.f, -560.f, 108.f), 34.f);
                AimAt(P, FVector(120.f, -40.f, 140.f));
            }
            if (Ash) Ash->ToggleDayNight(true);
        }
        if (StageT < 1.2f) return;
        AFBGate* MidB = FindGateById(W, BreachGateId);
        Proof(bHarbor ? TEXT("harbor_live_night_swap") : bCanton ? TEXT("canton_live_night_swap") : TEXT("twin_live_night_swap"),
            Ash && Ash->ActiveHour == FName(TEXT("night")) &&
            MidB && MidB->IsShut() &&
            !HasVisibleHourActor(W, TEXT("dawn,day")) && HasVisibleHourActor(W, TEXT("dusk,night")),
            TEXT("stalls hidden + night pieces active + breachable barricade shut"));
        Shot(bHarbor ? TEXT("02-harbor-night-live") : bCanton ? TEXT("02-canton-night-live") : TEXT("02-twin-night-live"));
        Next(2);
        return;
    }
    if (Stage == 2)
    {
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(BreachShooter, bHarbor ? 90.f : 180.f);
            AimAt(P, BreachPos);
            P->Loaded[0] = 6;
            P->Drum = 6;
        }
        // Aim dead-center at the shut timber barricade and fire Sixgun until smashed open
        AimAt(P, BreachPos);
        AFBGate* MidB = FindGateById(W, BreachGateId);
        if (MidB && MidB->IsShut()) P->Input.bFireHeld = true;
        if ((MidB && !MidB->IsShut() && StageT > 0.35f) || StageT > 3.5f)
        {
            const bool bBreached = MidB && !MidB->IsShut() && Ash && Ash->IsGateBreached(BreachGateId);
            Proof(TEXT("breachable_barricade_smashed"), bBreached,
                FString::Printf(TEXT("shut=%d recorded=%d hp=%.0f"), MidB ? MidB->IsShut() : -1,
                    Ash ? Ash->IsGateBreached(BreachGateId) : 0, MidB ? MidB->BreachHp : -1.f));
            Shot(bHarbor ? TEXT("03-harbor-breached") : bCanton ? TEXT("03-canton-breached") : TEXT("03-twin-breached"));
            Next(3);
        }
        return;
    }
    if (Stage == 3)
    {
        if (StageT <= Dt * 1.5f)
        {
            // Cycle Night -> Day -> Night and also test Dawnheart persistent lantern mark!
            if (Ash)
            {
                Ash->ToggleDayNight(false);   // -> Day
                P->IgniteNearestLantern(P->GetActorLocation());
                Ash->ToggleDayNight(true);    // -> Night
            }
            P->TeleportOwned(BreachShooter, bHarbor ? 90.f : 180.f);
            AimAt(P, BreachPos);
        }
        if (StageT < 1.0f) return;
        AFBGate* MidB = FindGateById(W, BreachGateId);
        Proof(TEXT("match_marks_persist_across_hours"),
            MidB && !MidB->IsShut() && Ash && Ash->BreachedGates.Num() >= 1 && Ash->LitLanternNames.Num() >= 1,
            FString::Printf(TEXT("breached_still_open=%d breached=%d lit_lanterns=%d"),
                MidB ? !MidB->IsShut() : 0, Ash ? Ash->BreachedGates.Num() : 0, Ash ? Ash->LitLanternNames.Num() : 0));
        Shot(bHarbor ? TEXT("04-harbor-marks-persist") : bCanton ? TEXT("04-canton-marks-persist") : TEXT("04-twin-marks-persist"));
        Next(4);
        return;
    }
    if (Stage == 4)
    {
        if (StageT <= Dt * 1.5f)
        {
            if (bHarbor)
            {
                P->TeleportOwned(FVector(-1240.f, -620.f, 108.f), 20.f);
                AimAt(P, FVector(0.f, -240.f, 520.f));
            }
            else if (bCanton)
            {
                P->TeleportOwned(FVector(-1180.f, -120.f, 108.f), 8.f);
                AimAt(P, FVector(0.f, 60.f, 220.f));
            }
            else
            {
                P->TeleportOwned(FVector(-520.f, -560.f, 108.f), 34.f);
                AimAt(P, FVector(120.f, -40.f, 140.f));
            }
            if (Ash) Ash->SetHour(FName(TEXT("dawn")), true);
        }
        if (StageT < 1.0f) return;
        Shot(bHarbor ? TEXT("05-harbor-dawn-live") : bCanton ? TEXT("05-canton-dawn-live") : TEXT("05-twin-dawn-live"));
        Next(5);
        return;
    }
    if (Stage == 5)
    {
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
        }
        if (StageT < 1.0f) return;
        const bool bClockOk = Sky && Sky->GetLastLighting().bSunActive && Sky->GetLastLighting().bLampsLit && Sky->GetLastConditions().Sun.Az > 200.0;
        Proof(TEXT("skyclock_4hour_cycle"), bClockOk,
            FString::Printf(TEXT("hour=%s sun_alt=%.1f sun_az=%.1f lamps=%d sky=%.2f"),
                Ash ? *Ash->ActiveHour.ToString() : TEXT("?"),
                Sky ? Sky->GetLastConditions().Sun.Alt : -1.0,
                Sky ? Sky->GetLastConditions().Sun.Az : -1.0,
                Sky ? int32(Sky->AreLampsLit()) : 0,
                Sky ? Sky->GetLastLighting().SkyIntensity : 0.f));
        Shot(bHarbor ? TEXT("06-harbor-dusk-live") : bCanton ? TEXT("06-canton-dusk-live") : TEXT("06-twin-dusk-live"));
        Finish();
        Next(200);
        return;
    }
}
