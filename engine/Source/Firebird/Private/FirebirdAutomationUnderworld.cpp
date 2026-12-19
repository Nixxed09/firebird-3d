// -FBScenario=underworld: End-to-end live playtest of Underworld Map Drama on Ashgate's bridges
// (L_TownDusk Venetian Canal Bridges). Proves:
//   1. Physical Cartel Convoy / Smuggler Caravan rolling smoothly across the arched stone bridge
//      with rotating wheels, warm lanterns, faction escorts, and 3D world HUD badge.
//   2. Timed Live Syndicate Offer popping up mid-battle (no menu pause needed!).
//   3. Defying a bribe -> Marshal's Bounty -> intercepting/cracking the convoy on the bridge ->
//      contraband weapon pickup drop + live Syndicate Grudge spike + Street Wire feed.
//   4. Clean [U] Underworld Ledger overlay reflecting live grudges, convoys, and deal history.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBConvoy.h"
#include "FBUnderworldDirector.h"
#include "FBWorldDrama.h"
#include "FBWeaponPickup.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "Hollow.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

void UFirebirdAutomation::TickUnderworld(AFirebirdCharacter* P, float Dt)
{
    UWorld* W = GetWorld();
    if (!W || !P) return;

    APlayerController* PC = Cast<APlayerController>(P->GetController());
    AFirebirdHUD* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
    AFBUnderworldDirector* Dir = AFBUnderworldDirector::Get(W);
    if (!Dir) Dir = W->SpawnActor<AFBUnderworldDirector>();
    if (!Hud || !Dir) return;

    P->Input = FFirebirdInput();
    P->Health = FMath::Max(P->Health, 85.f);
    P->Sparks = FMath::Max(P->Sparks, 80);

    // Stage 0: Place Firebird on the Venetian Canal East Quay overlooking the Arched Stone Bridge & launch Cartel Convoy
    if (Stage == 0)
    {
        if (StageT <= Dt * 1.5f)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            // Stand on the East Quay bridge approach (safely east of EAST=-4400) looking straight up the Arched Stone Bridge!
            P->TeleportOwned(FVector(-4260.f, -150.f, 110.f), 174.f);
            Dir->SpawnConvoy(1, true);
        }
        if (AFBSmugglerConvoy* C = Dir->GetActiveConvoy())
            AimAt(P, C->GetActorLocation() + FVector(0.f, 0.f, 130.f));
        if (StageT > 6.0f)
        {
            AFBSmugglerConvoy* C = Dir->GetActiveConvoy();
            int32 SyndicateCount = 0, StreetCrewCount = 0;
            for (TActorIterator<AHollow> It(W); It; ++It)
            {
                if (!It->IsAlive()) continue;
                if (It->Faction == EFBFaction::Syndicate) ++SyndicateCount;
                else if (It->Faction == EFBFaction::StreetCrew) ++StreetCrewCount;
            }
            const FFBWorldDramaState& Drama0 = FBWorldDrama::State();
            Proof(TEXT("underworld_json_routes_and_offers_loaded"), Drama0.ConvoyRoutes.Num() >= 10 && Drama0.SyndicateOffers.Num() >= 5,
                FString::Printf(TEXT("routes=%d offers=%d"), Drama0.ConvoyRoutes.Num(), Drama0.SyndicateOffers.Num()));
            const bool bRolled = C && C->IsActiveConvoy() && C->DistanceTraveled > 400.f;
            const bool bOnBridge = C && C->GetActorLocation().Z > 45.f;
            Proof(TEXT("convoy_rolls_across_arched_bridge"), bRolled && bOnBridge,
                C ? FString::Printf(TEXT("dist=%.0f pos=(%.0f,%.0f,%.0f) syndicate=%d streetcrew=%d"),
                    C->DistanceTraveled, C->GetActorLocation().X, C->GetActorLocation().Y, C->GetActorLocation().Z, SyndicateCount, StreetCrewCount)
                  : TEXT("no active convoy"));
            Proof(TEXT("rival_gang_ambush_on_bridge"), SyndicateCount >= 1 && StreetCrewCount >= 1,
                FString::Printf(TEXT("syndicate=%d streetcrew=%d"), SyndicateCount, StreetCrewCount));
            Shot(TEXT("01-bridge-convoy"));
            Next(1);
        }
        return;
    }

    // Stage 1: Verify Timed Live Syndicate Offer pops mid-battle right as the convoy crosses the bridge!
    if (Stage == 1)
    {
        if (AFBSmugglerConvoy* C = Dir->GetActiveConvoy())
            AimAt(P, C->GetActorLocation() + FVector(0.f, 0.f, 130.f));
        if (StageT > 0.3f && !Dir->IsOfferActive())
            Dir->TriggerOffer(int32(EFBSyndicateOfferKind::SafePassageBribe));
        if (StageT > 1.0f && !Shots.Contains(TEXT("02-syndicate-offer")))
        {
            const bool bOfferLive = Dir->IsOfferActive() && Dir->ActiveOffer.TimeLeft > 1.f;
            Proof(TEXT("live_syndicate_offer_pops_mid_battle"), bOfferLive,
                FString::Printf(TEXT("active=%d broker=%s title=%s left=%.1fs"),
                    Dir->ActiveOffer.bActive ? 1 : 0, *Dir->ActiveOffer.BrokerName, *Dir->ActiveOffer.Title, Dir->ActiveOffer.TimeLeft));
            Shot(TEXT("02-syndicate-offer"));
        }
        if (StageT > 1.35f)
        {
            // Defy the bribe -> triggers Marshal's Bounty (2x loot) and raises Syndicate Grudge!
            P->Server_RespondOffer(false);
            Next(2);
        }
        return;
    }

    // Stage 2: Smash/intercept the Cartel Convoy on the bridge & verify contraband weapon drop + grudge spike!
    if (Stage == 2)
    {
        AFBSmugglerConvoy* C = Dir->GetActiveConvoy();
        if (C && C->IsActiveConvoy())
        {
            AimAt(P, C->GetActorLocation() + FVector(0.f, 0.f, 120.f));
            // Deliver decisive shots into the armored bullion hull on the bridge
            if (StageT > 0.5f && FMath::Fmod(StageT, 0.25f) < Dt)
                C->TakeConvoyDamage(95.f, C->GetActorLocation() + FVector(0.f, 0.f, 115.f), P);
            return;
        }
        int32 ContrabandDrops = 0;
        for (TActorIterator<AFBWeaponPickup> It(W); It; ++It)
            if (It->IsReady()) ++ContrabandDrops;
        const FFBWorldDramaState& Drama = FBWorldDrama::State();
        const bool bLootOk = Drama.ConvoysIntercepted >= 1 && ContrabandDrops >= 1 && Drama.SyndicateGrudge >= 35;
        Proof(TEXT("convoy_intercepted_drops_contraband_and_grudge"), bLootOk,
            FString::Printf(TEXT("intercepted=%d pickups=%d grudge=%d events=%d"),
                Drama.ConvoysIntercepted, ContrabandDrops, Drama.SyndicateGrudge, Drama.RecentEvents.Num()));
        // Open [U] Underworld Ledger and trigger a live Grudge Ultimatum / Black Market offer alongside it!
        Hud->bShowUnderworldPanel = true;
        Dir->TriggerOffer(int32(EFBSyndicateOfferKind::BlackMarketDrop));
        Next(3);
        return;
    }

    // Stage 3: Capture the clean [U] Underworld Ledger + second mid-battle offer, then accept it!
    if (Stage == 3)
    {
        if (StageT > 0.7f && !Shots.Contains(TEXT("03-underworld-ledger")))
            Shot(TEXT("03-underworld-ledger"));
        if (StageT > 1.05f)
        {
            P->Server_RespondOffer(true);
            const FFBWorldDramaState& Drama = FBWorldDrama::State();
            Proof(TEXT("syndicate_deal_accepted_and_logged"), Drama.DealsCut >= 1 && Drama.DealsDefied >= 1 && Drama.RecentEvents.Num() >= 3,
                FString::Printf(TEXT("deals_cut=%d deals_defied=%d events=%d"), Drama.DealsCut, Drama.DealsDefied, Drama.RecentEvents.Num()));
            Next(4);
        }
        return;
    }

    if (Stage == 4 && StageT > 0.6f)
    {
        Finish();
        Stage = 99;
    }
}
