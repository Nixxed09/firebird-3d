// -FBScenario=ashgate: Live in-game playtest & proof runner for Fractal Ashgate arenas
// (L_TownTwinDay and L_TownSubwayDay). Verifies spawn/site clearances, live zero-reload
// Day <-> Night transformation (RealmSky + FBHour pieces + AFBGate portals), breachable
// barricades & persistent match marks, pneumatic launch vents, and co-op Ping/Salute.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBHall.h"
#include "FBLevelRegistry.h"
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
    const bool bBarcelona = MapName.Contains(TEXT("Barcelona"));
    const bool bCathedral = MapName.Contains(TEXT("Cathedral"));
    const bool bRotunda = MapName.Contains(TEXT("Rotunda"));
    const bool bGalleria = MapName.Contains(TEXT("Galleria"));
    const bool bHagiaSophia = MapName.Contains(TEXT("HagiaSophia"));
    const bool bSunkenCrypt = MapName.Contains(TEXT("SunkenCrypt"));
    const FName BreachGateId = bSunkenCrypt ? FName(TEXT("gate_sc_mid_breach")) : bHagiaSophia ? FName(TEXT("gate_hs_mid_breach")) : bGalleria ? FName(TEXT("gate_gal_mid_breach")) : bRotunda ? FName(TEXT("gate_rot_mid_breach")) : bCathedral ? FName(TEXT("gate_cath_mid_breach")) : bBarcelona ? FName(TEXT("gate_bcn_mid_breach")) : bHarbor ? FName(TEXT("gate_harbor_mid_breach")) : bCanton ? FName(TEXT("gate_canton_mid_breach")) : FName(TEXT("gate_twin_mid_breach"));
    const FVector BreachPos = bSunkenCrypt ? FVector(0.f, 580.f, 105.f) : bHagiaSophia ? FVector(760.f, 0.f, 105.f) : bGalleria ? FVector(955.f, 0.f, 105.f) : bRotunda ? FVector(820.f, 0.f, 105.f) : bCathedral ? FVector(360.f, 0.f, 105.f) : bBarcelona ? FVector(0.f, -640.f, 105.f) : bHarbor ? FVector(0.f, 720.f, 105.f) : bCanton ? FVector(0.f, -540.f, 105.f) : FVector(0.f, -320.f, 105.f);
    const FVector BreachShooter = bSunkenCrypt ? FVector(0.f, 280.f, 108.f) : bHagiaSophia ? FVector(450.f, 0.f, 108.f) : bGalleria ? FVector(650.f, 0.f, 108.f) : bRotunda ? FVector(520.f, 0.f, 108.f) : bCathedral ? FVector(60.f, 0.f, 108.f) : bBarcelona ? FVector(340.f, -640.f, 108.f) : bHarbor ? FVector(0.f, 440.f, 108.f) : bCanton ? FVector(-280.f, -540.f, 108.f) : FVector(340.f, -320.f, 108.f);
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
            else if (bSunkenCrypt)
            {
                P->TeleportOwned(FVector(-820.f, 420.f, 132.f), -46.f);
                AimAt(P, FVector(0.f, -720.f, 210.f));
            }
            else if (bHagiaSophia)
            {
                P->TeleportOwned(FVector(-3160.f, -160.f, 142.f), 3.f);
                AimAt(P, FVector(-1000.f, 0.f, 980.f));
            }
            else if (bGalleria)
            {
                P->TeleportOwned(FVector(-3140.f, -160.f, 138.f), 3.f);
                AimAt(P, FVector(-1400.f, 0.f, 840.f));
            }
            else if (bRotunda)
            {
                P->TeleportOwned(FVector(-2680.f, -180.f, 118.f), 4.f);
                AimAt(P, FVector(-1400.f, 0.f, 760.f));
            }
            else if (bCathedral)
            {
                P->TeleportOwned(FVector(-2740.f, -200.f, 118.f), 5.f);
                AimAt(P, FVector(-1150.f, 0.f, 1080.f));
            }
            else if (bBarcelona)
            {
                P->TeleportOwned(FVector(-1220.f, -160.f, 118.f), 7.f);
                AimAt(P, FVector(0.f, 0.f, 210.f));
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
            if (bBarcelona || bCathedral || bRotunda || bGalleria || bHagiaSophia || bSunkenCrypt)
            {
                const FString WantSlug = bSunkenCrypt ? TEXT("sunken_crypt") : bHagiaSophia ? TEXT("hagia_sophia") : bGalleria ? TEXT("galleria") : bRotunda ? TEXT("rotunda") : bCathedral ? TEXT("cathedral") : TEXT("barcelona");
                const FFBLevelDef* LvlDef = FBLevelRegistry::FindBySlug(WantSlug);
                Proof(TEXT("level_manifest_loaded"), LvlDef != nullptr && LvlDef->bHasPlace && LvlDef->Moments.Num() >= 5,
                    FString::Printf(TEXT("slug=%s sites=%d moments=%d"),
                        LvlDef ? *LvlDef->Slug : TEXT("none"),
                        LvlDef ? LvlDef->Place.Sites.Num() : 0,
                        LvlDef ? LvlDef->Moments.Num() : 0));
            }
            AFBGate* MidB = FindGateById(W, BreachGateId);
            Proof(bSunkenCrypt ? TEXT("sunken_crypt_day_state") : bHagiaSophia ? TEXT("hagia_sophia_day_state") : bGalleria ? TEXT("galleria_day_state") : bRotunda ? TEXT("rotunda_day_state") : bCathedral ? TEXT("cathedral_day_state") : bBarcelona ? TEXT("barcelona_day_state") : bHarbor ? TEXT("harbor_day_state") : bCanton ? TEXT("canton_day_state") : TEXT("twin_day_state"),
                MidB && !MidB->IsShut() && HasVisibleHourActor(W, TEXT("dawn,day")),
                TEXT("mid breach gate open + day pieces visible"));
            Shot(bSunkenCrypt ? TEXT("01-sunken_crypt-day-live") : bHagiaSophia ? TEXT("01-hagia_sophia-day-live") : bGalleria ? TEXT("01-galleria-day-live") : bRotunda ? TEXT("01-rotunda-day-live") : bCathedral ? TEXT("01-cathedral-day-live") : bBarcelona ? TEXT("01-barcelona-day-live") : bHarbor ? TEXT("01-harbor-day-live") : bCanton ? TEXT("01-canton-day-live") : TEXT("01-twin-day-live"));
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
            if (bSunkenCrypt)
            {
                P->TeleportOwned(FVector(-820.f, 420.f, 132.f), -46.f);
                AimAt(P, FVector(0.f, -720.f, 210.f));
            }
            else if (bHagiaSophia)
            {
                P->TeleportOwned(FVector(-3160.f, -160.f, 142.f), 3.f);
                AimAt(P, FVector(-1000.f, 0.f, 980.f));
            }
            else if (bGalleria)
            {
                P->TeleportOwned(FVector(-3140.f, -160.f, 138.f), 3.f);
                AimAt(P, FVector(-1400.f, 0.f, 840.f));
            }
            else if (bRotunda)
            {
                P->TeleportOwned(FVector(-2680.f, -180.f, 118.f), 4.f);
                AimAt(P, FVector(-1400.f, 0.f, 760.f));
            }
            else if (bCathedral)
            {
                P->TeleportOwned(FVector(-2740.f, -200.f, 118.f), 5.f);
                AimAt(P, FVector(-1150.f, 0.f, 1080.f));
            }
            else if (bBarcelona)
            {
                P->TeleportOwned(FVector(-1220.f, -160.f, 118.f), 7.f);
                AimAt(P, FVector(0.f, 0.f, 210.f));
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
            if (Ash) Ash->ToggleDayNight(true);
        }
        if (StageT < 1.2f) return;
        AFBGate* MidB = FindGateById(W, BreachGateId);
        Proof(bSunkenCrypt ? TEXT("sunken_crypt_live_night_swap") : bHagiaSophia ? TEXT("hagia_sophia_live_night_swap") : bGalleria ? TEXT("galleria_live_night_swap") : bRotunda ? TEXT("rotunda_live_night_swap") : bCathedral ? TEXT("cathedral_live_night_swap") : bBarcelona ? TEXT("barcelona_live_night_swap") : bHarbor ? TEXT("harbor_live_night_swap") : bCanton ? TEXT("canton_live_night_swap") : TEXT("twin_live_night_swap"),
            Ash && Ash->ActiveHour == FName(TEXT("night")) &&
            MidB && MidB->IsShut() &&
            !HasVisibleHourActor(W, TEXT("dawn,day")) && HasVisibleHourActor(W, TEXT("dusk,night")),
            TEXT("day pieces hidden + night pieces active + breachable barricade shut"));
        Shot(bSunkenCrypt ? TEXT("02-sunken_crypt-night-live") : bHagiaSophia ? TEXT("02-hagia_sophia-night-live") : bGalleria ? TEXT("02-galleria-night-live") : bRotunda ? TEXT("02-rotunda-night-live") : bCathedral ? TEXT("02-cathedral-night-live") : bBarcelona ? TEXT("02-barcelona-night-live") : bHarbor ? TEXT("02-harbor-night-live") : bCanton ? TEXT("02-canton-night-live") : TEXT("02-twin-night-live"));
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
            Shot(bSunkenCrypt ? TEXT("03-sunken_crypt-breached") : bHagiaSophia ? TEXT("03-hagia_sophia-breached") : bGalleria ? TEXT("03-galleria-breached") : bRotunda ? TEXT("03-rotunda-breached") : bCathedral ? TEXT("03-cathedral-breached") : bBarcelona ? TEXT("03-barcelona-breached") : bHarbor ? TEXT("03-harbor-breached") : bCanton ? TEXT("03-canton-breached") : TEXT("03-twin-breached"));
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
        Shot(bSunkenCrypt ? TEXT("04-sunken_crypt-marks-persist") : bHagiaSophia ? TEXT("04-hagia_sophia-marks-persist") : bGalleria ? TEXT("04-galleria-marks-persist") : bRotunda ? TEXT("04-rotunda-marks-persist") : bCathedral ? TEXT("04-cathedral-marks-persist") : bBarcelona ? TEXT("04-barcelona-marks-persist") : bHarbor ? TEXT("04-harbor-marks-persist") : bCanton ? TEXT("04-canton-marks-persist") : TEXT("04-twin-marks-persist"));
        Next(4);
        return;
    }
    if (Stage == 4)
    {
        if (StageT <= Dt * 1.5f)
        {
            if (bSunkenCrypt)
            {
                P->TeleportOwned(FVector(-820.f, 420.f, 132.f), -46.f);
                AimAt(P, FVector(0.f, -720.f, 210.f));
            }
            else if (bHagiaSophia)
            {
                P->TeleportOwned(FVector(-3160.f, -160.f, 142.f), 3.f);
                AimAt(P, FVector(-1000.f, 0.f, 980.f));
            }
            else if (bGalleria)
            {
                P->TeleportOwned(FVector(-3140.f, -160.f, 138.f), 3.f);
                AimAt(P, FVector(-1400.f, 0.f, 840.f));
            }
            else if (bRotunda)
            {
                P->TeleportOwned(FVector(-2680.f, -180.f, 118.f), 4.f);
                AimAt(P, FVector(-1400.f, 0.f, 760.f));
            }
            else if (bCathedral)
            {
                P->TeleportOwned(FVector(-2740.f, -200.f, 118.f), 5.f);
                AimAt(P, FVector(-1150.f, 0.f, 1080.f));
            }
            else if (bBarcelona)
            {
                P->TeleportOwned(FVector(-1220.f, -160.f, 118.f), 7.f);
                AimAt(P, FVector(0.f, 0.f, 210.f));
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
            if (Ash) Ash->SetHour(FName(TEXT("dawn")), true);
        }
        if (StageT < 1.0f) return;
        Shot(bSunkenCrypt ? TEXT("05-sunken_crypt-dawn-live") : bHagiaSophia ? TEXT("05-hagia_sophia-dawn-live") : bGalleria ? TEXT("05-galleria-dawn-live") : bRotunda ? TEXT("05-rotunda-dawn-live") : bCathedral ? TEXT("05-cathedral-dawn-live") : bBarcelona ? TEXT("05-barcelona-dawn-live") : bHarbor ? TEXT("05-harbor-dawn-live") : bCanton ? TEXT("05-canton-dawn-live") : TEXT("05-twin-dawn-live"));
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
        Shot(bSunkenCrypt ? TEXT("06-sunken_crypt-dusk-live") : bHagiaSophia ? TEXT("06-hagia_sophia-dusk-live") : bGalleria ? TEXT("06-galleria-dusk-live") : bRotunda ? TEXT("06-rotunda-dusk-live") : bCathedral ? TEXT("06-cathedral-dusk-live") : bBarcelona ? TEXT("06-barcelona-dusk-live") : bHarbor ? TEXT("06-harbor-dusk-live") : bCanton ? TEXT("06-canton-dusk-live") : TEXT("06-twin-dusk-live"));
        if (bBarcelona || bCathedral || bRotunda || bGalleria || bHagiaSophia || bSunkenCrypt)
        {
            Next(6);
            return;
        }
        Finish();
        Next(200);
        return;
    }
    if (bSunkenCrypt && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB upstairs onto the 2nd-story North Cloister Triforium Gallery (Z=420 cm)!
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
            P->TeleportOwned(FVector(-1760.f, 1210.f, 108.f), 0.f);
            AimAt(P, FVector(-200.f, 1210.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -640.f)
        {
            AimAt(P, FVector(-200.f, 1210.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P, FVector(0.f, -1440.f, 160.f));
        }
        const bool bReachedGal = (Loc.Z > 480.f && Loc.X > -980.f);
        if ((bReachedGal && StageT > 2.6f) || StageT > 5.8f)
        {
            Proof(TEXT("cloister_gallery_walkable"), bReachedGal,
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            Next(7);
        }
        return;
    }
    if (bSunkenCrypt && Stage == 7)
    {
        // Frame the haunting South Crypt Descent Portal cleanly after settling 0.6s
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(0.f, -1080.f, 128.f), -90.f);
            AimAt(P, FVector(0.f, -2050.f, -180.f));
        }
        if (StageT < 0.65f) return;
        AimAt(P, FVector(0.f, -2050.f, -180.f));
        Shot(TEXT("07-sunken_crypt-stairs-dusk"));
        Next(8);
        return;
    }
    if (bSunkenCrypt && Stage == 8)
    {
        // VOLUNTARY SCARY DESCENT into the flooded Catacomb Ossuary Crypt (Z=-714 cm): wake AFBBuriedStalker,
        // verify real VaultDread + Relic Twist + extractable stairs, and check Cafe Deja Vu upstairs!
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("night")), true);
            P->TeleportOwned(FVector(0.f, -2780.f, -606.f), -90.f);
            AimAt(P, FVector(120.f, -4020.f, -580.f));
            for (TActorIterator<AFBBuriedStalker> It(W); It; ++It)
            {
                It->TriggerRelicTwist();
            }
        }
        if (StageT < 0.95f) return;
        AFBBuriedStalker* Stalker = nullptr;
        for (TActorIterator<AFBBuriedStalker> It(W); It; ++It) { Stalker = *It; break; }
        bool bCafePresent = false;
        for (TActorIterator<AActor> It(W); It; ++It)
            if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
        const bool bCryptOk = Stalker != nullptr
            && P->VaultDread > 0.25f
            && Stalker->IsRelicTaken()
            && Stalker->StalkerPhase != EFBStalkerPhase::Lurking;
        Proof(TEXT("catacomb_crypt_dread_and_stalker"), bCryptOk,
            FString::Printf(TEXT("stalker=%d dread=%.2f phase=%d alert=%.2f relic_twist=%d"),
                Stalker != nullptr, P->VaultDread, Stalker ? int32(Stalker->StalkerPhase) : -1,
                Stalker ? Stalker->Alertness : 0.f, Stalker ? int32(Stalker->IsRelicTaken()) : 0));
        Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW Cloister door tagged FBCafeDejaVu") : TEXT("missing"));
        AimAt(P, FVector(120.f, -4020.f, -580.f));
        Shot(TEXT("08-sunken_crypt-vault-night"));
        Finish();
        Next(200);
        return;
    }
    if (bHagiaSophia && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT WALK: step straight through the Imperial Triple-Portal Facade beneath the Golden Pendentive Dome!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-2260.f, 0.f, 108.f), 0.f);
            AimAt(P, FVector(0.f, 0.f, 940.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -1080.f)
        {
            AimAt(P, FVector(0.f, 0.f, 920.f));
            P->Input.Move.Y = 1.f;
        }
        if ((Loc.X >= -1080.f && StageT > 0.9f) || StageT > 4.2f)
        {
            Proof(TEXT("imperial_portal_walk_into_basilica"), Loc.X > -1340.f,
                FString::Printf(TEXT("walked_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            if (Ash) Ash->SetHour(FName(TEXT("day")), true);
            AimAt(P, FVector(0.f, 0.f, 980.f));
            Shot(TEXT("07-hagia_sophia-dome-day"));
            Next(7);
        }
        return;
    }
    if (bHagiaSophia && Stage == 7)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB: start on flat clear vestibule (-1760, 1210), climb all 20 Proconnesian steps
        // (X=-1680..-1060, Y=1120..1300, Z=0->420) onto the 2nd-story Imperial Marble Gallery overlooking the Omphalion & Chandeliers!
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
            P->TeleportOwned(FVector(-1760.f, 1210.f, 108.f), 0.f);
            AimAt(P, FVector(-200.f, 1210.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -320.f)
        {
            AimAt(P, FVector(-200.f, 1210.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else if (Loc.Y > 1055.f)
        {
            AimAt(P, FVector(-260.f, 880.f, Loc.Z));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            // Come to a crisp standstill overlooking the golden nave & chandeliers before capturing
            AimAt(P, FVector(120.f, -240.f, 360.f));
        }
        const bool bReachedGal = (Loc.Z > 480.f && Loc.X > -980.f);
        if ((bReachedGal && Loc.Y <= 1070.f && StageT > 3.6f) || StageT > 6.5f)
        {
            bool bCafePresent = false;
            for (TActorIterator<AActor> It(W); It; ++It)
                if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
            Proof(TEXT("imperial_gallery_walkable"), bReachedGal,
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW Imperial Forecourt door tagged FBCafeDejaVu") : TEXT("missing"));
            AimAt(P, FVector(120.f, -240.f, 360.f));
            Shot(TEXT("08-hagia_sophia-gallery-dusk"));
            Finish();
            Next(200);
        }
        return;
    }
    if (bGalleria && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT WALK: step straight through Mengoni's Piazza del Duomo Triumphal Arch into the Glass-Vaulted Nave!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-2460.f, 0.f, 108.f), 0.f);
            AimAt(P, FVector(0.f, 0.f, 920.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -1180.f)
        {
            AimAt(P, FVector(0.f, 0.f, 880.f));
            P->Input.Move.Y = 1.f;
        }
        if ((Loc.X >= -1180.f && StageT > 0.9f) || StageT > 4.2f)
        {
            Proof(TEXT("triumphal_arch_walk_into_galleria"), Loc.X > -1420.f,
                FString::Printf(TEXT("walked_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            if (Ash) Ash->SetHour(FName(TEXT("day")), true);
            AimAt(P, FVector(0.f, 0.f, 940.f));
            Shot(TEXT("07-galleria-dome-day"));
            Next(7);
        }
        return;
    }
    if (bGalleria && Stage == 7)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB: start on flat clear vestibule (-1980, 595), climb all 20 wide travertine steps
        // (X=-1860..-1240, Y=510..685, Z=0->420) straight onto the 2nd-story wrought-iron Promenade Balcony overlooking the Octagon!
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
            P->TeleportOwned(FVector(-1980.f, 595.f, 108.f), 0.f);
            AimAt(P, FVector(-220.f, 595.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -240.f)
        {
            AimAt(P, FVector(-120.f, 595.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P, FVector(120.f, -320.f, 320.f));
        }
        const bool bReachedProm = (Loc.Z > 480.f && Loc.X > -1120.f);
        if ((bReachedProm && StageT > 2.4f) || StageT > 6.5f)
        {
            bool bCafePresent = false;
            for (TActorIterator<AActor> It(W); It; ++It)
                if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
            Proof(TEXT("promenade_balcony_walkable"), bReachedProm,
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW Piazza Forecourt door tagged FBCafeDejaVu") : TEXT("missing"));
            AimAt(P, FVector(120.f, -320.f, 320.f));
            Shot(TEXT("08-galleria-promenade-dusk"));
            Finish();
            Next(200);
        }
        return;
    }
    if (bRotunda && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT WALK: step straight through the Pantheon Octostyle Portico under the Coffered Oculus Dome!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-1850.f, 0.f, 108.f), 0.f);
            AimAt(P, FVector(0.f, 0.f, 780.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -860.f)
        {
            AimAt(P, FVector(0.f, 0.f, 760.f));
            P->Input.Move.Y = 1.f;
        }
        if ((Loc.X >= -860.f && StageT > 0.9f) || StageT > 4.0f)
        {
            Proof(TEXT("portico_walk_into_rotunda"), Loc.X > -1040.f,
                FString::Printf(TEXT("walked_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            if (Ash) Ash->SetHour(FName(TEXT("day")), true);
            AimAt(P, FVector(0.f, 0.f, 720.f));
            Shot(TEXT("07-rotunda-dome-day"));
            Next(7);
        }
        return;
    }
    if (bRotunda && Stage == 7)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB: start cleanly INSIDE the circular drum (-770, 1290 -> R=1502 < 1580),
        // climb all 20 travertine steps (X=-700..-100, Z=0->420) onto the upper landing, then turn South onto Whispering Gallery!
        if (StageT <= Dt * 1.5f)
        {
            if (Ash) Ash->SetHour(FName(TEXT("dusk")), true);
            P->TeleportOwned(FVector(-770.f, 1290.f, 108.f), 0.f);
            AimAt(P, FVector(40.f, 1290.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < 10.f && Loc.Y > 1160.f)
        {
            AimAt(P, FVector(60.f, 1290.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else if (Loc.Y > 1035.f)
        {
            AimAt(P, FVector(20.f, 700.f, Loc.Z));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P, FVector(0.f, 0.f, 260.f));
        }
        const bool bReachedGal = (Loc.Z > 480.f && Loc.Y < 1120.f);
        if ((bReachedGal && StageT > 2.4f) || StageT > 6.5f)
        {
            bool bCafePresent = false;
            for (TActorIterator<AActor> It(W); It; ++It)
                if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
            Proof(TEXT("whispering_gallery_walkable"), bReachedGal,
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW Forecourt door tagged FBCafeDejaVu") : TEXT("missing"));
            AimAt(P, FVector(0.f, 0.f, 340.f));
            Shot(TEXT("08-rotunda-gallery-dusk"));
            Finish();
            Next(200);
        }
        return;
    }
    if (bCathedral && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT WALK: step through the open Great West Portal into the soaring Gothic Nave!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-1360.f, 0.f, 108.f), 0.f);
            AimAt(P, FVector(1450.f, 0.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -820.f)
        {
            AimAt(P, FVector(1450.f, 0.f, 440.f));
            P->Input.Move.Y = 1.f;
        }
        if ((Loc.X >= -820.f && StageT > 0.8f) || StageT > 3.5f)
        {
            Proof(TEXT("west_portal_walk_into_nave"), Loc.X > -980.f,
                FString::Printf(TEXT("walked_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            AimAt(P, FVector(1450.f, 0.f, 420.f));
            Shot(TEXT("07-cathedral-nave-dusk"));
            Next(7);
        }
        return;
    }
    if (bCathedral && Stage == 7)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB: start on flat vestibule (-1050, 850), climb all 20 wide stone steps
        // (X=-960..-320, Z=0->420) onto the upper landing, walk to Bay 2 arch center (X=0), then turn South onto Triforium!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-1050.f, 850.f, 108.f), 0.f);
            AimAt(P, FVector(0.f, 850.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -25.f && Loc.Y > 640.f)
        {
            AimAt(P, FVector(40.f, 850.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else if (Loc.Y > 520.f)
        {
            AimAt(P, FVector(0.f, 360.f, Loc.Z));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P, FVector(1400.f, 0.f, 360.f));
        }
        const bool bReachedTrif = (Loc.Z > 480.f && Loc.Y < 595.f);
        if ((bReachedTrif && StageT > 2.4f) || StageT > 6.5f)
        {
            bool bCafePresent = false;
            for (TActorIterator<AActor> It(W); It; ++It)
                if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
            Proof(TEXT("triforium_balcony_walkable"), bReachedTrif,
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)"), Loc.X, Loc.Y, Loc.Z));
            Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW Parvis cloister door tagged FBCafeDejaVu") : TEXT("missing"));
            AimAt(P, FVector(1400.f, 0.f, 360.f));
            Shot(TEXT("08-cathedral-triforium-dusk"));
            Finish();
            Next(200);
        }
        return;
    }
    if (bBarcelona && Stage == 6)
    {
        // REAL NORMAL-INPUT SWEPT STAIR CLIMB: start at foot of NW portico stairs (Z=0), walk East up all 24
        // Montjuic stone steps to the Z=420 landing, then turn South through the open French doorway onto the balcony!
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-2320.f, 1525.f, 108.f), 0.f);
            AimAt(P, FVector(-1550.f, 1525.f, 440.f));
        }
        const FVector Loc = P->GetActorLocation();
        if (Loc.X < -1560.f && Loc.Y > 1360.f)
        {
            // Walk straight East up the staircase with real normal movement input
            AimAt(P, FVector(-1520.f, 1525.f, FMath::Max(Loc.Z + 40.f, 440.f)));
            P->Input.Move.Y = 1.f;
        }
        else if (Loc.Y > 1185.f)
        {
            // Turn South from the Z=420 upper landing straight through the French doorway onto the Piano Nobile balcony!
            AimAt(P, FVector(-1520.f, 1050.f, Loc.Z));
            P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P, FVector(0.f, 0.f, 160.f));
        }
        const bool bReachedBalcony = (Loc.Z > 480.f && Loc.Y < 1260.f);
        if ((bReachedBalcony && StageT > 1.8f) || StageT > 5.0f)
        {
            FString BadBalc;
            CheckClear(FVector(-1340.f, 1160.f, 538.f), BadBalc);
            CheckClear(FVector(1340.f, -1160.f, 538.f), BadBalc);
            Proof(TEXT("piano_nobile_balconies_walkable"), bReachedBalcony && BadBalc.IsEmpty(),
                FString::Printf(TEXT("climbed_to=(%.0f,%.0f,%.0f)%s"), Loc.X, Loc.Y, Loc.Z, *BadBalc));
            AimAt(P, FVector(0.f, 0.f, 160.f));
            Shot(TEXT("07-barcelona-balcony-dusk"));
            Next(7);
        }
        return;
    }
    if (bBarcelona && Stage == 7)
    {
        // Close-up visual inspection of the shaded Porxos portico gallery, storefronts, cafe tables & Cafe Deja Vu door
        if (StageT <= Dt * 1.5f)
        {
            P->TeleportOwned(FVector(-2240.f, -920.f, 108.f), -102.f);
            AimAt(P, FVector(-2390.f, -1520.f, 150.f));
        }
        if (StageT < 0.75f) return;
        bool bCafePresent = false;
        for (TActorIterator<AActor> It(W); It; ++It)
        {
            if (It->ActorHasTag(FName(TEXT("FBCafeDejaVu")))) { bCafePresent = true; break; }
        }
        Proof(TEXT("cafe_deja_vu_door_present"), bCafePresent, bCafePresent ? TEXT("SW corner portico door tagged FBCafeDejaVu") : TEXT("missing"));
        Shot(TEXT("08-barcelona-portico-cafe"));
        Finish();
        Next(200);
        return;
    }
}
