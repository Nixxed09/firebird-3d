#include "FBUnderworldDirector.h"
#include "FBWorldDrama.h"
#include "FBHall.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHudStyle.h"
#include "FBWeaponPickup.h"
#include "FBWeapons.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "FirebirdSession.h"
#include "Hollow.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Net/UnrealNetwork.h"

static FAutoConsoleCommandWithWorldAndArgs GCmdFBConvoy(
    TEXT("fb.convoy"),
    TEXT("Dispatch a Smuggler Caravan or Cartel Convoy across the map bridge: fb.convoy [smuggler|cartel]"),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        if (!World || World->GetNetMode() == NM_Client) return;
        AFBUnderworldDirector* D = AFBUnderworldDirector::Get(World);
        if (!D) D = World->SpawnActor<AFBUnderworldDirector>();
        if (!D) return;
        int32 ForceKind = -1;
        if (Args.Num() >= 1)
        {
            if (Args[0].Equals(TEXT("smuggler"), ESearchCase::IgnoreCase)) ForceKind = 0;
            else if (Args[0].Equals(TEXT("cartel"), ESearchCase::IgnoreCase)) ForceKind = 1;
        }
        D->SpawnConvoy(ForceKind, true);
    }));

static FAutoConsoleCommandWithWorldAndArgs GCmdFBOffer(
    TEXT("fb.offer"),
    TEXT("Pop a timed live Syndicate offer mid-battle: fb.offer [0..4]"),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        if (!World || World->GetNetMode() == NM_Client) return;
        AFBUnderworldDirector* D = AFBUnderworldDirector::Get(World);
        if (!D) D = World->SpawnActor<AFBUnderworldDirector>();
        if (!D) return;
        const int32 ForceKind = Args.Num() >= 1 ? FCString::Atoi(*Args[0]) : -1;
        D->TriggerOffer(ForceKind);
    }));

AFBUnderworldDirector::AFBUnderworldDirector()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = 0.1f;
    SetNetUpdateFrequency(10.f);
}

void AFBUnderworldDirector::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBUnderworldDirector, ActiveOffer);
}

AFBUnderworldDirector* AFBUnderworldDirector::Get(UWorld* World)
{
    if (World) for (TActorIterator<AFBUnderworldDirector> It(World); It; ++It) return *It;
    return nullptr;
}

void AFBUnderworldDirector::BeginPlay()
{
    Super::BeginPlay();
    FBWorldDrama::EnsureLoaded();
    if (!HasAuthority())
    {
        SetActorTickEnabled(false);
        return;
    }
    ConvoyCooldown = 10.f;
    OfferCooldown = 22.f;
}

bool AFBUnderworldDirector::ShouldRunDrama() const
{
    UWorld* W = GetWorld();
    if (!W || !AFBHall::IsTown(W)) return false;
    if (const UFirebirdSession* S = UFirebirdSession::Get(this))
        if (S->InMenu() || S->bPaused) return false;
    if (const AFBHall* Hall = AFBHall::Get(W))
    {
        if (Hall->Competitive() || Hall->bWaiting || Hall->Winner >= 0) return false;
        // Don't interrupt calm Stage 0 opening beat of a Port Contract until the alarm breaks!
        if (Hall->bContract && Hall->Step == 0 && Hall->Left == 0) return false;
    }
    return true;
}

void AFBUnderworldDirector::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!HasAuthority()) return;

    // Tick active timed Syndicate Offer countdown
    if (ActiveOffer.bActive)
    {
        ActiveOffer.TimeLeft = FMath::Max(0.f, ActiveOffer.TimeLeft - Dt);
        // Cancel a Safe Passage bribe automatically if the convoy already died or departed
        if (ActiveOffer.Kind == EFBSyndicateOfferKind::SafePassageBribe &&
            (!IsValid(ActiveOffer.TargetConvoy) || !ActiveOffer.TargetConvoy->IsActiveConvoy()))
        {
            ActiveOffer.bActive = false;
            ActiveOffer.TimeLeft = 0.f;
            ForceNetUpdate();
        }
        else if (ActiveOffer.TimeLeft <= 0.f)
        {
            const FString Broker = ActiveOffer.BrokerName;
            ActiveOffer.bActive = false;
            FBWorldDrama::PushEvent(FString::Printf(TEXT("OFFER EXPIRED: %s PULLED THE WIRE"), *Broker.ToUpper()));
            Multi_Announce(FString::Printf(TEXT("%s: Offer pulled — too slow, Firebird."), *Broker.ToUpper()), FBUI::Muted, false);
            OfferCooldown = 30.f;
            ForceNetUpdate();
        }
    }

    if (!ShouldRunDrama()) return;

    // Keep track of whether our rolling convoy is still live
    if (ActiveConvoy.IsValid() && !ActiveConvoy->IsActiveConvoy())
        ActiveConvoy.Reset();

    // Pop a contextual Safe Passage Bribe a few seconds after a Convoy rolls onto the bridge!
    if (ConvoyOfferDelay > 0.f)
    {
        ConvoyOfferDelay -= Dt;
        if (ConvoyOfferDelay <= 0.f && ActiveConvoy.IsValid() && ActiveConvoy->IsActiveConvoy() && !ActiveOffer.bActive)
        {
            TriggerOffer(int32(EFBSyndicateOfferKind::SafePassageBribe));
            OfferCooldown = 34.f;
        }
    }

    // Dispatch periodic Smuggler Caravans / Cartel Convoys across the map bridges & lanes
    if (!ActiveConvoy.IsValid())
    {
        ConvoyCooldown -= Dt;
        if (ConvoyCooldown <= 0.f)
        {
            SpawnConvoy(-1, true);
            ConvoyCooldown = 44.f;
        }
    }

    // Dispatch timed live Syndicate Offers mid-battle even between convoys
    if (!ActiveOffer.bActive)
    {
        OfferCooldown -= Dt;
        if (OfferCooldown <= 0.f)
        {
            TriggerOffer(-1);
            OfferCooldown = 36.f;
        }
    }
}

void AFBUnderworldDirector::BuildMapRoute(int32 RouteVariant, EFBConvoyKind& OutKind, EFBFaction& OutFaction,
                                          FString& OutFactionName, FString& OutRivalGangName, FString& OutQuarterKey,
                                          FString& OutRouteName, FString& OutCargo, FLinearColor& OutColor,
                                          TArray<FVector>& OutPoints, float& OutSpeed) const
{
    const FString Map = GetWorld() ? GetWorld()->GetMapName() : FString();
    OutSpeed = 225.f;
    OutPoints.Reset();
    OutRivalGangName = TEXT("The Sluice-Rats");

    // 1) Primary source of truth: canonical ashgate-factions.json convoy_routes[] (validated by validate_ashgate_world.py!)
    const TArray<FFBConvoyRouteDef>& JsonRoutes = FBWorldDrama::State().ConvoyRoutes;
    TArray<const FFBConvoyRouteDef*> ExactMatches, PrefixMatches, FallbackMatches;
    for (const FFBConvoyRouteDef& R : JsonRoutes)
    {
        if (Map.EndsWith(R.Map)) ExactMatches.Add(&R);
        else if (R.Map != TEXT("L_Town") && Map.Contains(R.Map)) PrefixMatches.Add(&R);
        else if (R.Map == TEXT("L_Town")) FallbackMatches.Add(&R);
    }
    const TArray<const FFBConvoyRouteDef*>& ChosenPool = !ExactMatches.IsEmpty() ? ExactMatches
        : !PrefixMatches.IsEmpty() ? PrefixMatches : FallbackMatches;
    if (!ChosenPool.IsEmpty())
    {
        const FFBConvoyRouteDef& Pick = *ChosenPool[RouteVariant % ChosenPool.Num()];
        OutKind = Pick.bCartel ? EFBConvoyKind::CartelConvoy : EFBConvoyKind::SmugglerCaravan;
        OutFaction = Pick.bSyndicateTier ? EFBFaction::Syndicate : EFBFaction::StreetCrew;
        OutFactionName = Pick.FactionName;
        OutRivalGangName = Pick.RivalGangName.IsEmpty() ? TEXT("Rival Street Crew") : Pick.RivalGangName;
        OutQuarterKey = Pick.Quarter;
        OutRouteName = Pick.RouteName;
        OutCargo = Pick.Cargo;
        OutColor = Pick.BannerColor;
        OutPoints = Pick.Waypoints;
        OutSpeed = Pick.Speed;
        return;
    }

    // 2) Safe built-in fallback if ashgate-factions.json is absent
    const bool bFlip = (RouteVariant % 2) == 1;

    if (Map.EndsWith(TEXT("L_TownDusk")))
    {
        // Venetian Adriatic Canal Quarter: Two iconic bridges spanning the canal (WEST=-7400 to EAST=-4400)!
        if (!bFlip)
        {
            OutKind = EFBConvoyKind::CartelConvoy;
            OutFaction = EFBFaction::Syndicate;
            OutFactionName = TEXT("La Mano d'Ambra");
            OutQuarterKey = TEXT("venetian");
            OutRouteName = TEXT("ARCHED CANAL BRIDGE");
            OutCargo = TEXT("GOLD BULLION & LENSES");
            OutColor = FLinearColor(0.84f, 0.30f, 0.24f);
            OutSpeed = 215.f;
            OutPoints = {
                FVector(-7550.f, 0.f, 10.f),
                FVector(-6750.f, 0.f, 130.f),
                FVector(-5900.f, 0.f, 260.f),
                FVector(-5050.f, 0.f, 130.f),
                FVector(-4150.f, 0.f, 10.f)
            };
        }
        else
        {
            OutKind = EFBConvoyKind::SmugglerCaravan;
            OutFaction = EFBFaction::StreetCrew;
            OutFactionName = TEXT("The Sluice-Rats");
            OutQuarterKey = TEXT("venetian");
            OutRouteName = TEXT("SOUTH TIMBER FOOTBRIDGE");
            OutCargo = TEXT("SMUGGLED GLASS & SPARKS");
            OutColor = FLinearColor(0.82f, 0.50f, 0.22f);
            OutSpeed = 240.f;
            OutPoints = {
                FVector(-4150.f, -1350.f, 10.f),
                FVector(-5900.f, -1350.f, 10.f),
                FVector(-7550.f, -1350.f, 10.f)
            };
        }
    }
    else if (Map.Contains(TEXT("L_TownHarbor")))
    {
        // Harbor Wharf & Mooring Docks: North Pier Timber Bridges spanning both Boat Slips + Customs Quay!
        if (!bFlip)
        {
            OutKind = EFBConvoyKind::CartelConvoy;
            OutFaction = EFBFaction::Syndicate;
            OutFactionName = TEXT("Black-Tar Stevedore Mob");
            OutQuarterKey = TEXT("harbor");
            OutRouteName = TEXT("NORTH PIER BRIDGES");
            OutCargo = TEXT("HARBOR BULLION CRATES");
            OutColor = FLinearColor(0.26f, 0.38f, 0.54f);
            OutSpeed = 225.f;
            OutPoints = {
                FVector(-1720.f, 10.f, 10.f),
                FVector(-710.f, 10.f, 10.f),
                FVector(0.f, 10.f, 10.f),
                FVector(710.f, 10.f, 10.f),
                FVector(1720.f, 10.f, 10.f)
            };
        }
        else
        {
            OutKind = EFBConvoyKind::SmugglerCaravan;
            OutFaction = EFBFaction::StreetCrew;
            OutFactionName = TEXT("Iron-Hook Dock Rats");
            OutQuarterKey = TEXT("harbor");
            OutRouteName = TEXT("CUSTOMS SEAWALL QUAY");
            OutCargo = TEXT("AIRSHIP COIL FREIGHT");
            OutColor = FLinearColor(0.46f, 0.56f, 0.68f);
            OutSpeed = 245.f;
            OutPoints = {
                FVector(1720.f, 300.f, 10.f),
                FVector(0.f, 300.f, 10.f),
                FVector(-1720.f, 300.f, 10.f)
            };
        }
    }
    else if (Map.Contains(TEXT("L_TownCanton")))
    {
        // Canton Lantern Quarter: S-bend Silk Lane & Moon-Gate Run!
        OutKind = bFlip ? EFBConvoyKind::SmugglerCaravan : EFBConvoyKind::CartelConvoy;
        OutFaction = bFlip ? EFBFaction::StreetCrew : EFBFaction::Syndicate;
        OutFactionName = bFlip ? TEXT("Red-Tassel Alley Boys") : TEXT("Jade Lantern Tong");
        OutQuarterKey = TEXT("canton");
        OutRouteName = bFlip ? TEXT("LANTERN WALK") : TEXT("MOON-GATE SILK LANE");
        OutCargo = bFlip ? TEXT("CONTRABAND TEA & COILS") : TEXT("SILK & ASTROLABE CRATES");
        OutColor = bFlip ? FLinearColor(0.84f, 0.24f, 0.18f) : FLinearColor(0.22f, 0.54f, 0.42f);
        OutSpeed = 225.f;
        if (!bFlip)
        {
            OutPoints = {
                FVector(-1680.f, -540.f, 10.f),
                FVector(-620.f, -540.f, 10.f),
                FVector(0.f, -860.f, 10.f),
                FVector(620.f, -540.f, 10.f),
                FVector(1680.f, -540.f, 10.f)
            };
        }
        else
        {
            OutPoints = {
                FVector(1680.f, 540.f, 10.f),
                FVector(620.f, 540.f, 10.f),
                FVector(0.f, 860.f, 10.f),
                FVector(-620.f, 540.f, 10.f),
                FVector(-1680.f, 540.f, 10.f)
            };
        }
    }
    else if (Map.EndsWith(TEXT("L_TownDawn")))
    {
        // Levantine Grand Spice Bazaar: West Gate Overland Caravan Road
        OutKind = EFBConvoyKind::SmugglerCaravan;
        OutFaction = EFBFaction::Syndicate;
        OutFactionName = TEXT("Saffron Ledger Consortium");
        OutQuarterKey = TEXT("levantine");
        OutRouteName = TEXT("WEST GATE BAZAAR ROAD");
        OutCargo = TEXT("SPICE & COPPER COILS");
        OutColor = FLinearColor(0.88f, 0.64f, 0.20f);
        OutPoints = {
            FVector(-11000.f, 0.f, 10.f),
            FVector(-9400.f, 0.f, 10.f),
            FVector(-7900.f, 0.f, 10.f)
        };
    }
    else if (Map.Contains(TEXT("L_TownTwin")))
    {
        // Hanseatic Twin Yards: Guild Cooperage Cart Lane
        OutKind = bFlip ? EFBConvoyKind::SmugglerCaravan : EFBConvoyKind::CartelConvoy;
        OutFaction = bFlip ? EFBFaction::StreetCrew : EFBFaction::Syndicate;
        OutFactionName = bFlip ? TEXT("Bung-Hammer Coopers") : TEXT("Rhenish Cellar Cartel");
        OutQuarterKey = TEXT("hanseatic");
        OutRouteName = bFlip ? TEXT("SOUTH COOPERAGE ALLEY") : TEXT("NORTH GUILD LANE");
        OutCargo = TEXT("CLOCKWORK & SPARK CASKS");
        OutColor = FLinearColor(0.26f, 0.48f, 0.30f);
        const float LaneY = bFlip ? -880.f : 860.f;
        OutPoints = {
            FVector(-1360.f, LaneY, 10.f),
            FVector(0.f, LaneY, 10.f),
            FVector(1360.f, LaneY, 10.f)
        };
    }
    else if (Map.Contains(TEXT("L_TownSubway")))
    {
        // 1870s Pneumatic Underway: Brass-Key Exchange Platform Contraband Cart
        OutKind = EFBConvoyKind::SmugglerCaravan;
        OutFaction = EFBFaction::Syndicate;
        OutFactionName = TEXT("Brass-Key Exchange");
        OutQuarterKey = TEXT("underway");
        OutRouteName = bFlip ? TEXT("SOUTH STATION PLATFORM") : TEXT("NORTH STATION PLATFORM");
        OutCargo = TEXT("PNEUMATIC SPARK CONDUITS");
        OutColor = FLinearColor(0.24f, 0.56f, 0.46f);
        const float PlatY = bFlip ? -540.f : 540.f;
        OutPoints = {
            FVector(-1620.f, PlatY, -1130.f),
            FVector(0.f, PlatY, -1130.f),
            FVector(1620.f, PlatY, -1130.f)
        };
    }
    else if (Map.EndsWith(TEXT("L_TownRoad")))
    {
        // Whole Town March: Roll right across the Arched Canal Bridge toward Town Square!
        OutKind = EFBConvoyKind::CartelConvoy;
        OutFaction = EFBFaction::Syndicate;
        OutFactionName = TEXT("La Mano d'Ambra");
        OutQuarterKey = TEXT("venetian");
        OutRouteName = TEXT("CANAL BRIDGE TO SQUARE");
        OutCargo = TEXT("ASSAY GOLD BULLION");
        OutColor = FLinearColor(0.84f, 0.30f, 0.24f);
        OutPoints = {
            FVector(-7550.f, 0.f, 10.f),
            FVector(-5900.f, 0.f, 260.f),
            FVector(-4150.f, 0.f, 10.f),
            FVector(-1800.f, -450.f, 10.f),
            FVector(950.f, -450.f, 10.f)
        };
    }
    else
    {
        // Acropolis Town Square (L_Town / L_TownFire / L_TownVault): Assay Bullion Convoy across the Plaza
        OutKind = bFlip ? EFBConvoyKind::SmugglerCaravan : EFBConvoyKind::CartelConvoy;
        OutFaction = EFBFaction::Syndicate;
        OutFactionName = bFlip ? TEXT("Tammany Coal Machine") : TEXT("White Marble Ring");
        OutQuarterKey = bFlip ? TEXT("bowery") : TEXT("acropolis");
        OutRouteName = TEXT("ACROPOLIS PLAZA AVENUE");
        OutCargo = bFlip ? TEXT("CONTRABAND COAL & SPARKS") : TEXT("ASSAY EXCHANGE BULLION");
        OutColor = bFlip ? FLinearColor(0.44f, 0.42f, 0.48f) : FLinearColor(0.76f, 0.68f, 0.50f);
        OutPoints = {
            FVector(-1850.f, -520.f, 10.f),
            FVector(-200.f, -520.f, 10.f),
            FVector(1550.f, -240.f, 10.f),
            FVector(1550.f, 920.f, 10.f),
            FVector(-1200.f, 1150.f, 10.f)
        };
    }
}

AFBSmugglerConvoy* AFBUnderworldDirector::SpawnConvoy(int32 ForceKind, bool bSpawnEscorts)
{
    if (!HasAuthority() || !GetWorld()) return nullptr;
    if (ActiveConvoy.IsValid() && ActiveConvoy->IsActiveConvoy())
        ActiveConvoy->Destroy();

    EFBConvoyKind Kind = EFBConvoyKind::CartelConvoy;
    EFBFaction Faction = EFBFaction::Syndicate;
    FString FactionName, RivalGangName, QuarterKey, RouteName, Cargo;
    FLinearColor Color;
    TArray<FVector> Points;
    float Speed = 230.f;

    BuildMapRoute(ConvoySerial++, Kind, Faction, FactionName, RivalGangName, QuarterKey, RouteName, Cargo, Color, Points, Speed);
    if (ForceKind == 0) Kind = EFBConvoyKind::SmugglerCaravan;
    else if (ForceKind == 1) Kind = EFBConvoyKind::CartelConvoy;

    if (Points.Num() < 2) return nullptr;

    FActorSpawnParameters Args;
    Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    AFBSmugglerConvoy* Convoy = GetWorld()->SpawnActor<AFBSmugglerConvoy>(AFBSmugglerConvoy::StaticClass(), Points[0], FRotator::ZeroRotator, Args);
    if (!Convoy) return nullptr;

    Convoy->Configure(Kind, Faction, FactionName, QuarterKey, RouteName, Cargo, Color, Points, Speed, bSpawnEscorts);
    ActiveConvoy = Convoy;
    ConvoyOfferDelay = 4.5f; // Syndicate broker wires a Safe Passage offer shortly after rolling onto the bridge!

    // Live 3-Way Rival Gang Ambush on the bridge when Turf War or Syndicate Grudge is hot!
    const FFBWorldDramaState& Drama = FBWorldDrama::State();
    if (bSpawnEscorts && (Drama.bTurfWarActive || Drama.SyndicateGrudge >= 35))
        SpawnBridgeAmbush(Points, Faction, RivalGangName, FactionName, RouteName);

    const TCHAR* KindLabel = (Kind == EFBConvoyKind::CartelConvoy) ? TEXT("CARTEL CONVOY") : TEXT("SMUGGLER CARAVAN");
    const FString Wire = FString::Printf(TEXT("ASHGATE WIRE: %s %s ROLLING ACROSS %s  •  INTERCEPT FOR CONTRABAND!"),
        *FactionName.ToUpper(), KindLabel, *RouteName);
    FBWorldDrama::PushEvent(FString::Printf(TEXT("%s %s SPOTTED ON %s"), *FactionName.ToUpper(), KindLabel, *RouteName));
    Multi_Announce(Wire, FBUI::Gold, true);

    UE_LOG(LogFirebird, Display, TEXT("FB_UNDERWORLD convoy_spawned kind=%s faction=%s rival=%s route=%s pts=%d"),
        KindLabel, *FactionName, *RivalGangName, *RouteName, Points.Num());
    return Convoy;
}

void AFBUnderworldDirector::SpawnBridgeAmbush(const TArray<FVector>& RoutePoints, EFBFaction ConvoyFaction,
                                              const FString& RivalGangName, const FString& FactionName,
                                              const FString& RouteName) const
{
    if (!HasAuthority() || !GetWorld() || RoutePoints.Num() < 2) return;
    const int32 MidIdx = RoutePoints.Num() / 2;
    const FVector AmbushCenter = RoutePoints[MidIdx];
    const FVector Dir = (RoutePoints[MidIdx] - RoutePoints[FMath::Max(0, MidIdx - 1)]).GetSafeNormal2D();
    const FVector Side(-Dir.Y, Dir.X, 0.f);
    const EFBFaction RivalFaction = (ConvoyFaction == EFBFaction::Syndicate) ? EFBFaction::StreetCrew : EFBFaction::Syndicate;

    int32 Spawned = 0;
    for (int32 i = 0; i < 2; ++i)
    {
        const float Sign = (i == 0) ? 1.f : -1.f;
        FVector Pos = AmbushCenter + Dir * 220.f + Side * (Sign * 145.f);
        FHitResult Ground;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(BridgeAmbush), false, this);
        if (GetWorld()->LineTraceSingleByObjectType(Ground, Pos + FVector(0, 0, 260), Pos - FVector(0, 0, 420), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
            Pos = Ground.ImpactPoint + FVector(0, 0, 96.f);
        else
            Pos.Z += 96.f;

        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        if (AHollow* H = GetWorld()->SpawnActor<AHollow>(AHollow::StaticClass(), Pos, (-Dir).Rotation(), Args))
        {
            if (i == 1) H->Arm(EFBKit::Rifle);
            H->SetFaction(RivalFaction);
            H->Skill = 1;
            H->Aggression = 1.0f;
            H->Alert();
            ++Spawned;
        }
    }
    if (Spawned > 0)
    {
        FBWorldDrama::PushEvent(FString::Printf(TEXT("3-WAY AMBUSH: %s HITTING %s ON %s!"),
            *RivalGangName.ToUpper(), *FactionName.ToUpper(), *RouteName));
        UE_LOG(LogFirebird, Display, TEXT("FB_UNDERWORLD bridge_ambush rival=%s vs=%s count=%d"),
            *RivalGangName, *FactionName, Spawned);
    }
}

bool AFBUnderworldDirector::TriggerOffer(int32 ForceKind)
{
    if (!HasAuthority() || !GetWorld()) return false;

    const FFBWorldDramaState& Drama = FBWorldDrama::State();
    EFBSyndicateOfferKind Pick = EFBSyndicateOfferKind::BlackMarketDrop;

    if (ForceKind >= 0 && ForceKind <= int32(EFBSyndicateOfferKind::GrudgeUltimatum))
    {
        Pick = static_cast<EFBSyndicateOfferKind>(ForceKind);
    }
    else if (ActiveConvoy.IsValid() && ActiveConvoy->IsActiveConvoy() && !ActiveConvoy->bTruce && !ActiveConvoy->bMarshalBounty)
    {
        Pick = EFBSyndicateOfferKind::SafePassageBribe;
    }
    else if (Drama.SyndicateGrudge >= 45 && (OfferSerial % 2 == 0))
    {
        Pick = EFBSyndicateOfferKind::GrudgeUltimatum;
    }
    else
    {
        static const EFBSyndicateOfferKind Rotation[] = {
            EFBSyndicateOfferKind::MercenaryFlank,
            EFBSyndicateOfferKind::BlackMarketDrop,
            EFBSyndicateOfferKind::AntKinTruce
        };
        Pick = Rotation[OfferSerial % UE_ARRAY_COUNT(Rotation)];
    }

    FFBSyndicateOffer O;
    O.bActive = true;
    O.OfferId = ++OfferSerial;
    O.Kind = Pick;
    O.Duration = 16.f;
    O.TimeLeft = O.Duration;
    O.SparkCost = 0;
    O.TargetConvoy = nullptr;

    switch (Pick)
    {
    case EFBSyndicateOfferKind::SafePassageBribe:
    {
        AFBSmugglerConvoy* C = ActiveConvoy.Get();
        const FString FName = (C && C->IsActiveConvoy()) ? C->FactionName : TEXT("La Mano d'Ambra");
        const FString RName = (C && C->IsActiveConvoy()) ? C->RouteName : TEXT("CANAL BRIDGE");
        O.BrokerName = FName;
        O.Title = TEXT("BRIDGE SAFE-PASSAGE BRIBE");
        O.Pitch = FString::Printf(TEXT("Let our %s wagon cross untouched — we'll drop contraband & +35 Sparks."), *RName);
        O.AcceptTag = TEXT("+35 SPARKS & RARE GUN  •  WATCH -8");
        O.DeclineTag = TEXT("MARSHAL BOUNTY (2x LOOT)  •  GRUDGE +10");
        O.Accent = FBUI::Gold;
        O.TargetConvoy = C;
        break;
    }
    case EFBSyndicateOfferKind::MercenaryFlank:
        O.BrokerName = TEXT("Jade Lantern Tong");
        O.Title = TEXT("HIRE STREET FLANKERS");
        O.Pitch = TEXT("Pay 18 Sparks — our Red-Tassel crew will ambush rival Rebuilders mid-fight!");
        O.AcceptTag = TEXT("-18 SPARKS  •  RIVAL CREW FLANKERS");
        O.DeclineTag = TEXT("KEEP SPARKS  •  STAY INDEPENDENT");
        O.Accent = FBUI::Ember;
        O.SparkCost = 18;
        break;

    case EFBSyndicateOfferKind::BlackMarketDrop:
        O.BrokerName = TEXT("Saffron Ledger Consortium");
        O.Title = TEXT("CONTRABAND ARMS CACHE");
        O.Pitch = TEXT("Look away from West Gate tariffs — we'll crack an Epic weapon cache at your feet.");
        O.AcceptTag = TEXT("EPIC CONTRABAND GUN  •  GRUDGE -8");
        O.DeclineTag = TEXT("REFUSE BRIBE  •  WATCH TRUST +10");
        O.Accent = FBUI::Gold;
        break;

    case EFBSyndicateOfferKind::AntKinTruce:
        O.BrokerName = TEXT("Brass-Key Exchange");
        O.Title = TEXT("UNDERWAY BELL OVERCHARGE");
        O.Pitch = TEXT("Spare the tunnel scouts — we'll surge your Bell Blaster & mend the squad (+35 HP).");
        O.AcceptTag = TEXT("BELL READY + 35 HP  •  ANT-KIN +15");
        O.DeclineTag = TEXT("HOLD THE LINE  •  WATCH TRUST +6");
        O.Accent = FBUI::Aether;
        break;

    case EFBSyndicateOfferKind::GrudgeUltimatum:
        O.BrokerName = TEXT("Black-Tar Stevedore Mob");
        O.Title = TEXT("BLOOD-GRUDGE ULTIMATUM");
        O.Pitch = TEXT("You wrecked our shipments! Pay 20 Sparks tribute now or face our Enforcers!");
        O.AcceptTag = TEXT("-20 SPARKS  •  COOL GRUDGE -18");
        O.DeclineTag = TEXT("DEFY MOB  •  ENFORCER AMBUSH (+45 BOUNTY)");
        O.Accent = FBUI::Blood;
        O.SparkCost = 20;
        break;
    }

    // Override from canonical ashgate-factions.json syndicate_offers[] so JSON is the single source of truth!
    const FString WantKind =
        Pick == EFBSyndicateOfferKind::SafePassageBribe ? TEXT("safe_passage_bribe") :
        Pick == EFBSyndicateOfferKind::MercenaryFlank   ? TEXT("mercenary_flank") :
        Pick == EFBSyndicateOfferKind::BlackMarketDrop  ? TEXT("black_market_drop") :
        Pick == EFBSyndicateOfferKind::AntKinTruce      ? TEXT("antkin_truce") :
                                                          TEXT("grudge_ultimatum");
    for (const FFBSyndicateOfferDef& Def : Drama.SyndicateOffers)
    {
        if (!Def.Kind.Equals(WantKind, ESearchCase::IgnoreCase)) continue;
        if (Pick != EFBSyndicateOfferKind::SafePassageBribe) O.BrokerName = Def.BrokerName;
        O.Title = Def.Title;
        if (Pick != EFBSyndicateOfferKind::SafePassageBribe) O.Pitch = Def.Pitch;
        O.AcceptTag = Def.AcceptTag;
        O.DeclineTag = Def.DeclineTag;
        O.SparkCost = Def.SparkCost;
        O.Duration = FMath::Max(8.f, Def.DurationSec);
        O.TimeLeft = O.Duration;
        break;
    }

    ActiveOffer = O;
    FBWorldDrama::PushEvent(FString::Printf(TEXT("LIVE OFFER: %s — %s"), *O.BrokerName.ToUpper(), *O.Title));
    Multi_Announce(FString::Printf(TEXT("%s WIRE: %s"), *O.BrokerName.ToUpper(), *O.Title), O.Accent, true);
    ForceNetUpdate();

    UE_LOG(LogFirebird, Display, TEXT("FB_UNDERWORLD offer_triggered id=%d kind=%d broker=%s"), O.OfferId, int32(O.Kind), *O.BrokerName);
    return true;
}

void AFBUnderworldDirector::ResolveOffer(AFirebirdCharacter* By, bool bAccept)
{
    if (!HasAuthority() || !ActiveOffer.bActive) return;

    const FFBSyndicateOffer O = ActiveOffer;
    if (bAccept && O.SparkCost > 0 && By && By->Sparks < O.SparkCost)
    {
        Multi_Announce(FString::Printf(TEXT("NEED %d SPARKS TO CUT THIS DEAL WITH %s"), O.SparkCost, *O.BrokerName.ToUpper()), FBUI::Blood, false);
        return;
    }

    ActiveOffer.bActive = false;
    ActiveOffer.TimeLeft = 0.f;

    if (bAccept && O.SparkCost > 0 && By)
        By->Sparks = FMath::Max(0, By->Sparks - O.SparkCost);

    switch (O.Kind)
    {
    case EFBSyndicateOfferKind::SafePassageBribe:
        if (bAccept)
        {
            if (IsValid(O.TargetConvoy) && O.TargetConvoy->IsActiveConvoy())
                O.TargetConvoy->SetSafePassageTruce(true);
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (It->bDead) continue;
                It->Sparks = FMath::Min(It->MaxSparks, It->Sparks + 35);
                It->Health = FMath::Min(It->MaxHealth, It->Health + 20.f);
            }
            DropNearPlayer(By, 2);
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, true, -12, -8, 0);
            Multi_Announce(FString::Printf(TEXT("DEAL CUT: %s HAS SAFE PASSAGE  •  +35 SPARKS & CONTRABAND DROPPED"), *O.BrokerName.ToUpper()), FBUI::Gold, true);
        }
        else
        {
            if (IsValid(O.TargetConvoy) && O.TargetConvoy->IsActiveConvoy())
                O.TargetConvoy->SetMarshalBounty(true);
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, false, 10, 8, 0);
            Multi_Announce(FString::Printf(TEXT("MARSHAL BOUNTY SET! SMASH %s CONVOY FOR DOUBLE REWARD!"), *O.BrokerName.ToUpper()), FBUI::Ember, true);
        }
        break;

    case EFBSyndicateOfferKind::MercenaryFlank:
        if (bAccept)
        {
            SpawnFactionSquad(By, EFBFaction::StreetCrew, 2, true);
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, true, -6, -4, 0);
            Multi_Announce(TEXT("RED-TASSEL FLANKERS DEPLOYED! 3-WAY STREET CLASH ERUPTING!"), FBUI::Ember, true);
        }
        else
        {
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, false, 4, 5, 0);
            Multi_Announce(TEXT("OFFER DECLINED: STAYING INDEPENDENT OF THE TONG."), FBUI::Cream, false);
        }
        break;

    case EFBSyndicateOfferKind::BlackMarketDrop:
        if (bAccept)
        {
            DropNearPlayer(By, 3);
            if (By) By->Sparks = FMath::Min(By->MaxSparks, By->Sparks + 24);
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, true, -8, -10, 0);
            Multi_Announce(TEXT("CONTRABAND CACHE CRACKED! EPIC WEAPON DROPPED NEARBY."), FBUI::Gold, true);
        }
        else
        {
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, false, 6, 10, 0);
            Multi_Announce(TEXT("BRIBE REFUSED! ASHGATE WATCH TRUST +10."), FBUI::Aether, true);
        }
        break;

    case EFBSyndicateOfferKind::AntKinTruce:
        if (bAccept)
        {
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (It->bDead) continue;
                It->BellReadyAt = 0.f;
                It->Health = FMath::Min(It->MaxHealth, It->Health + 35.f);
            }
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, true, 6, 0, 15);
            Multi_Announce(TEXT("UNDERWAY SURGE! BELL BLASTER READY & SQUAD HEALED +35 HP."), FBUI::Aether, true);
        }
        else
        {
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, false, 0, 6, -6);
            Multi_Announce(TEXT("TUNNEL OFFER DECLINED  •  WATCH TRUST +6."), FBUI::Cream, false);
        }
        break;

    case EFBSyndicateOfferKind::GrudgeUltimatum:
        if (bAccept)
        {
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, true, -18, -6, 0);
            Multi_Announce(TEXT("TRIBUTE PAID: BLACK-TAR MOB CALLED OFF THEIR HIT-SQUAD (-18 GRUDGE)."), FBUI::Gold, true);
        }
        else
        {
            SpawnFactionSquad(By, EFBFaction::Syndicate, 2, false);
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                if (!It->bDead) It->Sparks = FMath::Min(It->MaxSparks, It->Sparks + 45);
            FBWorldDrama::RecordSyndicateDeal(O.BrokerName, O.Title, false, 14, 15, 0);
            Multi_Announce(TEXT("ULTIMATUM DEFIED! BLACK-TAR ENFORCERS INCOMING  •  +45 BOUNTY SPARKS!"), FBUI::Blood, true);
        }
        break;
    }

    OfferCooldown = 36.f;
    ForceNetUpdate();
}

void AFBUnderworldDirector::DropNearPlayer(AFirebirdCharacter* By, uint8 MinRarity) const
{
    if (!HasAuthority() || !GetWorld()) return;
    if (!By)
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) { By = *It; break; }
    if (!By) return;

    FVector DropAt = By->GetActorLocation() + By->GetActorForwardVector().GetSafeNormal2D() * 210.f;
    FHitResult Ground;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(ContrabandDrop), false, By);
    if (GetWorld()->LineTraceSingleByObjectType(Ground, DropAt + FVector(0, 0, 140), DropAt - FVector(0, 0, 320), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
        DropAt = Ground.ImpactPoint + FVector(0, 0, 8.f);

    FActorSpawnParameters Args;
    Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    if (AFBWeaponPickup* Pickup = GetWorld()->SpawnActor<AFBWeaponPickup>(AFBWeaponPickup::StaticClass(), DropAt, FRotator::ZeroRotator, Args))
    {
        static const uint8 Pool[] = { uint8(EFBWeapon::CoilCarbine), uint8(EFBWeapon::Repeater), uint8(EFBWeapon::LongRifle), uint8(EFBWeapon::SunLance) };
        const uint8 Kind = Pool[FMath::RandRange(0, UE_ARRAY_COUNT(Pool) - 1)];
        Pickup->Fill(Kind, FMath::Clamp<uint8>(MinRarity, 2, 3));
        AFBFx::Burst(GetWorld(), DropAt + FVector(0, 0, 40), 12, FB::Amber, 340.f, 0.45f, 3.2f, 420.f, 12.f);
    }
}

void AFBUnderworldDirector::SpawnFactionSquad(AFirebirdCharacter* NearPlayer, EFBFaction SpawnFaction, int32 Count, bool bHoldFireOnPlayers) const
{
    if (!HasAuthority() || !GetWorld()) return;
    if (!NearPlayer)
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) { NearPlayer = *It; break; }
    if (!NearPlayer) return;

    const FVector Base = NearPlayer->GetActorLocation();
    const FVector Fwd = NearPlayer->GetActorForwardVector().GetSafeNormal2D();
    const FVector Right = NearPlayer->GetActorRightVector().GetSafeNormal2D();

    for (int32 i = 0; i < Count; ++i)
    {
        const float Side = (i % 2 == 0) ? 1.f : -1.f;
        FVector At = Base + Fwd * 760.f + Right * (Side * 260.f);
        FHitResult Ground;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(FactionSquad), false, NearPlayer);
        if (GetWorld()->LineTraceSingleByObjectType(Ground, At + FVector(0, 0, 260), At - FVector(0, 0, 420), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
            At = Ground.ImpactPoint + FVector(0, 0, 96.f);

        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        if (AHollow* H = GetWorld()->SpawnActor<AHollow>(AHollow::StaticClass(), At, (Base - At).GetSafeNormal2D().Rotation(), Args))
        {
            if (i == 1) H->Arm(EFBKit::Rifle);
            H->SetFaction(SpawnFaction);
            H->Skill = 1;
            H->Aggression = 1.15f;
            H->bMercenaryAlly = bHoldFireOnPlayers;
            H->Alert();
            AFBFx::Burst(GetWorld(), At, 8, FB::Limestone, 240.f, 0.4f, 4.f, 360.f, 0.f);
        }
    }
}

void AFBUnderworldDirector::Multi_Announce_Implementation(const FString& Line, FLinearColor Color, bool bTelegraphSound)
{
    if (!GetWorld()) return;
    if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
    {
        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
            Hud->Say(Line, 5.f, Color);
    }
    if (bTelegraphSound)
        FB::Sound2D(this, TEXT("riley_radio"), 0.55f, 1.05f);
}

void AFBUnderworldDirector::Multi_ShatterTreatyLantern_Implementation(FVector_NetQuantize At, AActor* LanternActor)
{
    if (IsValid(LanternActor))
    {
        LanternActor->SetActorHiddenInGame(true);
        LanternActor->SetActorEnableCollision(false);
    }
    if (UWorld* W = GetWorld())
    {
        AFBFx::Impact(W, At, FVector::UpVector, EFBImpactSurface::Glass, 1.85f);
        AFBFx::Resonance(W, FVector(At), FB::Amber, 290.f, 0.55f);
        FB::Sound(this, TEXT("crack"), At, 1.35f, 0.85f);
        FB::Sound(this, TEXT("hollow_break"), At, 0.85f, 1.25f);
    }
}

bool AFBUnderworldDirector::BreakTruceAt(AFirebirdCharacter* By, const FVector& At, AActor* LanternActor)
{
    if (!HasAuthority() || !GetWorld()) return false;
    if (IsValid(LanternActor) && LanternActor->IsHidden()) return false;

    Multi_ShatterTreatyLantern(At, LanternActor);

    // Mutate persistent World Drama state: ignite 3-way Turf War & log to [U] Underworld Ledger!
    FFBWorldDramaState& S = FBWorldDrama::State();
    S.bTurfWarActive = true;
    S.SyndicateGrudge = FMath::Clamp(S.SyndicateGrudge + 12, 0, 100);
    const FString EventLine = TEXT("TRUCE BROKEN! TREATY LANTERN SHATTERED  •  3-WAY TURF WAR ERUPTED!");
    FBWorldDrama::PushEvent(EventLine);
    S.LastOutcomeNote = EventLine;
    FBWorldDrama::SaveState();

    Multi_Announce(TEXT("RILEY: TREATY LANTERN SHATTERED! RIVAL CREWS JUST TURNED ON EACH OTHER!"), FBUI::Ember, true);

    // Flip half of nearby living enemies to rival factions so an instant 3-way shootout breaks out!
    const bool bSubway = GetWorld()->GetMapName().Contains(TEXT("Subway")) || GetWorld()->GetMapName().Contains(TEXT("Vault"));
    const EFBFaction FactionA = bSubway ? EFBFaction::Rebuilder : EFBFaction::Syndicate;
    const EFBFaction FactionB = bSubway ? EFBFaction::AntKin : EFBFaction::StreetCrew;
    int32 Nearby = 0;
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        if (!It->IsAlive() || FVector::Dist(It->GetActorLocation(), At) > 2800.f) continue;
        It->SetFaction((Nearby % 2 == 0) ? FactionA : FactionB);
        It->Alert();
        ++Nearby;
    }
    // If the street was quiet (e.g. Free Roam / Duel), spawn a rival pair so the player sees the brawl immediately!
    if (Nearby < 2)
    {
        SpawnFactionSquad(By, FactionA, 1, false);
        SpawnFactionSquad(By, FactionB, 1, false);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_TRUCE_BROKEN at=(%.0f,%.0f,%.0f) nearby_flipped=%d grudge=%d"), At.X, At.Y, At.Z, Nearby, S.SyndicateGrudge);
    return true;
}
