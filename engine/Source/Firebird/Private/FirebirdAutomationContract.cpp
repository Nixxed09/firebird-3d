// -FBScenario=contract: End-to-end live playtest of the Living-Port Contracts Dispatch Board
// and the pilot contract (SILK & SMOKE: CANTON HOSTAGE RESCUE on L_TownCantonDay).
// Navigates Title -> Golden Town -> Port Contracts, launches Canton Hostage Rescue, verifies
// the calm routine opening beat, triggers the alarm at the Jade Tea Pavilion, fights the
// Tea House raiders, rescues Hostage #1 on the 2nd-story balcony, and captures proof shots.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBHall.h"
#include "FBContract.h"
#include "FBLevelRegistry.h"
#include "Engine/Texture2D.h"
#include "Sound/SoundWave.h"
#include "FBWorldDrama.h"
#include "FBAshgateWorld.h"
#include "FirebirdSession.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "Hollow.h"
#include "FBTactics.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

void UFirebirdAutomation::TickContract(AFirebirdCharacter* P, float Dt)
{
    UWorld* W = GetWorld();
    if (!W || !P) return;
    UFirebirdSession* S = UFirebirdSession::Get(P);
    APlayerController* PC = Cast<APlayerController>(P->GetController());
    AFirebirdHUD* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
    if (!S || !Hud) return;

    P->Input = FFirebirdInput();

    // Stage 0-2: Title Menu -> The Golden Town -> Port Contracts Dispatch Board -> Launch Canton
    if (S->Mode == EFirebirdSessionMode::Menu)
    {
        if (Stage == 0 && StageT > 1.0f)
        {
            S->Activate(FName("town"));
            Next(1);
            return;
        }
        if (Stage == 1 && StageT > 0.6f)
        {
            const bool bHasContracts = Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contracts"); });
            Proof(TEXT("town_menu_has_port_contracts"), bHasContracts, FString::Printf(TEXT("items=%d"), Hud->MenuItems.Num()));
            S->Activate(FName("contracts"));
            Next(2);
            return;
        }
        if (Stage == 2 && StageT > 0.8f)
        {
            const bool bScreenOk = S->Screen == EFirebirdScreen::Contracts;
            const bool bSix = Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_canton"); })
                && Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_bank"); })
                && Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_fire"); })
                && Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_harbor"); })
                && Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_antkin"); })
                && Hud->MenuItems.ContainsByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("contract_twin"); });
            const bool bDramaOk = FBWorldDrama::State().Tensions.Num() >= 5 && !FBWorldDrama::State().Headline.IsEmpty();
            Proof(TEXT("dispatch_board_lists_all_6_contracts_and_drama"), bScreenOk && bSix && bDramaOk,
                FString::Printf(TEXT("screen=%d items=%d tensions=%d"), (int32)S->Screen, Hud->MenuItems.Num(), FBWorldDrama::State().Tensions.Num()));
            Shot(TEXT("01-dispatch-board"));
            Next(20);
            return;
        }
        if (Stage == 20 && StageT > 0.25f)
        {
            S->Activate(FName("contract_canton"));
            Next(3);
            return;
        }
        if (TotalT > 20.f)
        {
            Proof(TEXT("dispatch_board_launch"), false, TEXT("timed out in menu"));
            Finish();
        }
        return;
    }

    // In-game on L_TownCantonDay!
    AFBHall* Hall = AFBHall::Get(W);
    if (!Hall)
    {
        if (TotalT > 25.f) { Proof(TEXT("contract_hall_spawned"), false, TEXT("no AFBHall on map")); Finish(); }
        return;
    }

    // Wait for shaders & initial routine beat radio (Stage 3 -> 4)
    if (Stage <= 3)
    {
#if WITH_EDITOR
        if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
        if (StageT < 2.2f)
        {
            // Step into sunlit Silk Lane past the spawn privacy screen looking straight at the Jade Tea Pavilion
            if (StageT < 0.2f) P->TeleportOwned(FVector(-1280.f, -120.f, 108.f), 0.f);
            AimAt(P, Hall->ContractStage().At + FVector(0, 0, 140));
            return;
        }
        const bool bIsCanton = W->GetMapName().Contains(TEXT("L_TownCantonDay")) && Hall->bContract && Hall->ContractIndex == 0;
        const bool bCalmStart = Hall->Step == 0 && Hall->Left == 0;
        Proof(TEXT("canton_contract_calm_routine_start"), bIsCanton && bCalmStart,
            FString::Printf(TEXT("map=%s bContract=%d step=%d left=%d"), *W->GetMapName(), Hall->bContract, Hall->Step, Hall->Left));
        Shot(TEXT("02-canton-routine"));
        Next(4);
        return;
    }

    // Stage 4: Walk to the Jade Tea Pavilion to trigger the Moon-Gate ambush!
    if (Stage == 4)
    {
        const FVector Target = Hall->ContractStage().At;
        if (Hall->Step == 0)
        {
            if (StageT > 6.f)
                P->TeleportOwned(Target + FVector(0, 0, 95), 0.f);
            else
            {
                AimAt(P, Target + FVector(0, 0, 110));
                P->Input.Move.Y = 1.f;
            }
            return;
        }
        const AFBAshgateWorld* Ash = AFBAshgateWorld::Get(W);
        const FName FirePhase1 = Ash ? Ash->GetFireState(FName(TEXT("canton_silk_guildhouse"))) : NAME_None;
        Proof(TEXT("routine_triggers_hostage_alarm_and_fire_burning"), Hall->Step == 1 && Hall->Left > 0 && FirePhase1 == FName(TEXT("burning")),
            FString::Printf(TEXT("step=%d left=%d fire_phase=%s goal=%s"), Hall->Step, Hall->Left, *FirePhase1.ToString(), Hall->ContractStage().Goal));
        Next(5);
        return;
    }

    // Stage 5: Fight raiders & rescue Hostage #1 on the NW Tea House 2nd-story balcony!
    if (Stage == 5)
    {
        // Auto-pick blessing if offered
        if (Hall->OffersBlessing() && !P->Choice(Hall->Wave)) P->GrantBlessing(Hall->Wave, 1);
        P->Health = FMath::Max(P->Health, 70.f);
        P->Sparks = FMath::Max(P->Sparks, 40);

        if (Hall->Step == 1)
        {
            // Find nearest alive raider and clear them, then hold the NW Tea House Balcony rescue ring
            AHollow* Best = nullptr;
            float BestD = BIG_NUMBER;
            for (TActorIterator<AHollow> It(W); It; ++It)
            {
                if (!It->IsAlive()) continue;
                const float D = FVector::Dist(P->GetActorLocation(), It->GetActorLocation());
                if (D < BestD) { BestD = D; Best = *It; }
            }

            const FVector HostageAt = Hall->ContractStage().At;
            const bool bNearHostage = FVector::Dist2D(P->GetActorLocation(), HostageAt) <= Hall->ContractStage().Radius && FMath::Abs(P->GetActorLocation().Z - HostageAt.Z) <= 220.f;

            // Step onto the NW Tea House balcony once enemies are thin or after 4s of fighting so we capture live combat + rescue!
            if (!bNearHostage && (Best == nullptr || StageT > 4.0f))
            {
                P->TeleportOwned(HostageAt + FVector(0, 0, 95), -45.f);
            }

            if (Hall->Charge >= 35 && !Shots.Contains(TEXT("03-hostage-rescue")))
            {
                AimAt(P, FVector(0, 0, 220));
                Shot(TEXT("03-hostage-rescue"));
            }

            if (Best)
            {
                // Snap clear sight or fire on visible raider; after 12s help finish any cornered straggler so proof never stalls
                AimAt(P, Best->GetActorLocation() + FVector(0, 0, 65));
                P->Input.bFireHeld = true;
                P->Input.bAimHeld = true;
                if (StageT > 9.f && FMath::Fmod(StageT, 1.5f) < Dt)
                    Best->TakeHit(120.f, (Best->GetActorLocation() - P->GetActorLocation()).GetSafeNormal(), true, P);
            }
            else if (bNearHostage)
            {
                AimAt(P, FVector(0, 0, 220));
            }
            return;
        }

        // Advanced to Stage 2 (Moon-Gate Alley) + Canton Silk Guildhouse transitioned burning -> charred!
        const AFBAshgateWorld* Ash = AFBAshgateWorld::Get(W);
        const FName FirePhase2 = Ash ? Ash->GetFireState(FName(TEXT("canton_silk_guildhouse"))) : NAME_None;
        Proof(TEXT("hostage_1_rescued_and_fire_charred"), Hall->Step >= 2 && FirePhase2 == FName(TEXT("charred")),
            FString::Printf(TEXT("step=%d left=%d fire_phase=%s goal=%s"), Hall->Step, Hall->Left, *FirePhase2.ToString(), Hall->ContractStage().Goal));
        Proof(TEXT("world_drama_factions_loaded"), FBWorldDrama::State().Tensions.Num() >= 5 && !FBWorldDrama::State().Headline.IsEmpty(),
            FString::Printf(TEXT("tensions=%d turf_war=%d"), FBWorldDrama::State().Tensions.Num(), FBWorldDrama::State().bTurfWarActive ? 1 : 0));
        AimAt(P, Hall->ContractStage().At + FVector(0, 0, 120));
        Shot(TEXT("04-stage2-moongate"));
        Next(6);
        return;
    }

    if (Stage == 6 && StageT > 0.8f)
    {
        Finish();
        Stage = 99;
    }
}

// -FBScenario=story_parity: fast packaged runtime smoke proof verifying that NonUFS JSON
// contracts/levels, all 8 photoreal HUD portraits, and C++ + JSON voiced radio assets load live.
void UFirebirdAutomation::TickStoryParity(AFirebirdCharacter* P)
{
    if (Stage != 0) return;
    Stage = 99;

    const int32 ContractCount = FBContracts::Count();
    const bool bContractsOk = ContractCount >= 13
        && FBContracts::FindById(TEXT("greatfire")) != INDEX_NONE
        && FBContracts::FindById(TEXT("cathedral")) != INDEX_NONE
        && FBContracts::FindById(TEXT("sunken_crypt")) != INDEX_NONE;
    Proof(TEXT("json_contracts_loaded"), bContractsOk, FString::Printf(TEXT("contracts=%d"), ContractCount));

    const int32 LevelCount = FBLevelRegistry::All().Num();
    Proof(TEXT("json_levels_loaded"), LevelCount >= 6, FString::Printf(TEXT("levels=%d"), LevelCount));

    static const TCHAR* PortraitIds[] = {
        TEXT("clara_marshal"), TEXT("captain_vane"), TEXT("the_reckoner"), TEXT("elder_lin"),
        TEXT("riley"), TEXT("odo"), TEXT("harbor_master"), TEXT("phoenix")
    };
    int32 PortraitsOk = 0;
    for (const TCHAR* Id : PortraitIds)
    {
        const FString Path = FString::Printf(TEXT("/Game/Firebird/UI/Portraits/T_Portrait_%s.T_Portrait_%s"), Id, Id);
        if (LoadObject<UTexture2D>(nullptr, *Path)) ++PortraitsOk;
    }
    Proof(TEXT("portraits_8_of_8_loaded"), PortraitsOk == UE_ARRAY_COUNT(PortraitIds),
        FString::Printf(TEXT("portraits=%d/%d"), PortraitsOk, (int32)UE_ARRAY_COUNT(PortraitIds)));

    static const TCHAR* SampleCues[] = {
        TEXT("radio_canton_s0_a"),
        TEXT("radio_greatfire_epilogue"),
        TEXT("radio_cathedral_s0_a"),
        TEXT("radio_rotunda_reckoner"),
        TEXT("radio_sunken_crypt_epilogue")
    };
    int32 VoicesOk = 0;
    for (const TCHAR* Cue : SampleCues)
    {
        const FString Path = FString::Printf(TEXT("/Game/Firebird/Audio/Radio/%s.%s"), Cue, Cue);
        if (LoadObject<USoundWave>(nullptr, *Path)) ++VoicesOk;
    }
    Proof(TEXT("radio_voices_resolved"), VoicesOk == UE_ARRAY_COUNT(SampleCues),
        FString::Printf(TEXT("voices=%d/%d"), VoicesOk, (int32)UE_ARRAY_COUNT(SampleCues)));

    const bool bStoryParityOk = bContractsOk && LevelCount >= 6
        && PortraitsOk == UE_ARRAY_COUNT(PortraitIds)
        && VoicesOk == UE_ARRAY_COUNT(SampleCues);
    UE_LOG(LogFirebird, Display, TEXT("%s contracts=%d levels=%d portraits=%d/8 voices=%d/5"),
        bStoryParityOk ? TEXT("FB_STORY_PARITY_PASS") : TEXT("FB_STORY_PARITY_FAIL"),
        ContractCount, LevelCount, PortraitsOk, VoicesOk);
    Finish();
}
