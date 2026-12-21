// -FBScenario=town: the golden town in the running game, where the fire burns and the light is what a
// player gets. Pictures for a person to judge, and checks that nobody can start, spawn or pick up a gun
// inside a wall. Start it on one of the town maps (tools/ue-capture.ps1 -Scenario town -Town day).
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBHall.h"
#include "FirebirdCharacter.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

void FBMenPose(class AFirebirdCharacter* P, const FVector& Eye, const FRotator& Look, int32 Pose);   // FirebirdAutomationBrains.cpp

void UFirebirdAutomation::TickTown(AFirebirdCharacter* P, float Dt)
{
    struct FView { FString Name; FVector At; FRotator Look; };
    static TArray<FView> Views = {
        { TEXT("01-start"), {-2150,-250,108}, {5,6,0} }, { TEXT("02-target-view"), {-1900,-1250,108}, {7,26,0} },
        { TEXT("03-palace"), {900,-250,108}, {14,4,0} }, { TEXT("04-from-the-steps"), {2900,-600,345}, {-5,192,0} },
        { TEXT("05-arcade"), {-1700,-2150,108}, {2,2,0} }, { TEXT("06-back-street"), {-2000,-2750,108}, {4,4,0} },
        { TEXT("07-high-walk"), {-1900,2150,530}, {-6,-28,0} }, { TEXT("08-fountain"), {-700,-650,108}, {6,38,0} } };
    if (Stage == 0 && GetWorld()->GetMapName().EndsWith(TEXT("L_TownRoad")) && !FParse::Param(FCommandLine::Get(), TEXT("FBSquareViews")))
    {
        static bool bRoadViews = false;
        if (!bRoadViews)
        {
            bRoadViews = true;
            Views.Insert({ TEXT("00-gate"), {-11320,-190,102}, {1,7,0} }, 0);
            Views.Insert({ TEXT("00-shop"), {-10215,380,102}, {-4,114,0} }, 1);
            Views.Insert({ TEXT("00-stair"), {-9130,1560,102}, {9,179,0} }, 2);
            Views.Insert({ TEXT("00-gallery"), {-10260,400,505}, {-26,-48,0} }, 3);
        }
    }
    // -FBViews=x,y,z,yaw,pitch;... takes pictures from those places instead, and checks nothing
    static bool bOwnViews = false;
    if (FString Own; !bOwnViews && FParse::Value(FCommandLine::Get(), TEXT("FBViews="), Own, false))
    {
        bOwnViews = true;
        Views.Reset();
        TArray<FString> Each, N;
        Own.ParseIntoArray(Each, TEXT(";"));
        for (const FString& One : Each)
            if (One.ParseIntoArray(N, TEXT(",")) == 5)
                Views.Add({ FString::Printf(TEXT("v%02d"), Views.Num()), FVector(FCString::Atof(*N[0]), FCString::Atof(*N[1]), FCString::Atof(*N[2])), FRotator(FCString::Atof(*N[4]), FCString::Atof(*N[3]), 0) });
    }
    UWorld* W = GetWorld();
    P->GetCharacterMovement()->GravityScale = bOwnViews ? 0.f : 1.f;
    P->Input = FFirebirdInput();
    if (Stage < Views.Num())
    {
        if (StageT <= Dt * 1.5f)
        {
#if WITH_EDITOR
            if (Stage == 0 && GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            P->TeleportOwned(Views[Stage].At, Views[Stage].Look.Yaw);
            if (AController* C = P->GetController()) C->SetControlRotation(Views[Stage].Look);
            if (bOwnViews && FParse::Param(FCommandLine::Get(), TEXT("FBMen"))) FBMenPose(P, Views[Stage].At, Views[Stage].Look, Stage);
        }
        if (StageT > (Stage ? 2.5f : 9.f)) { Shot(Views[Stage].Name); Next(Stage + 1); }
        return;
    }
    if (bOwnViews && Stage != 200) { Finish(); Next(200); }
    if (Stage == 200 || StageT < .5f) return;
    const auto Clear = [&](const FVector& At, FString& Bad)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(TownClear), false, P);
        const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        FHitResult Floor;
        const bool bFloor = W->LineTraceSingleByObjectType(Floor, At, At - FVector(0, 0, 170), Solid, Q) && Floor.ImpactNormal.Z > .9f;
        if (!bFloor || W->OverlapAnyTestByObjectType(Floor.ImpactPoint + FVector(0, 0, 96), FQuat::Identity, Solid, FCollisionShape::MakeCapsule(42.f, 90.f), Q))
            Bad += FString::Printf(TEXT(" (%.0f, %.0f)"), At.X, At.Y);
    };
    FString Bad;
    const FFBPlace& Place = AFBHall::TownPlace(W);
    for (const FVector& At : Place.Sites) Clear(At, Bad);
    Proof(TEXT("enemy_places_clear"), Bad.IsEmpty(), Bad.IsEmpty() ? FString::Printf(TEXT("%d places"), Place.Sites.Num()) : Bad);
    Bad.Reset();
    int32 Starts = 0;
    for (TActorIterator<APlayerStart> It(W); It; ++It, ++Starts) Clear(It->GetActorLocation(), Bad);
    Proof(TEXT("player_starts_clear"), Starts == 4 && Bad.IsEmpty(), FString::Printf(TEXT("%d starts%s"), Starts, *Bad));
    const bool bRoad = FString(Place.Map) == TEXT("L_TownRoad");
    // Walk every floor a person could reach from the mission's start, one long step at a time.
    // Keyed by 3D (X, Y, height-layer) so two-story galleries (e.g. L_TownVault) explore both floors.
    const auto Explore = [&](bool bNoBridge, FString& Out) -> TMap<FIntVector, float>
    {
        constexpr float Cell = 80.f;
        auto Layer = [](float Z) { return FMath::RoundToInt(Z / 240.f); };
        TMap<FIntVector, float> Seen;
        TArray<FIntVector> Open;
        FVector From = AFBHall::Stops()[0].Back;
        if (!bRoad) for (TActorIterator<APlayerStart> It(W); It; ++It) From = It->GetActorLocation();
        FCollisionQueryParams Q(SCENE_QUERY_STAT(TownWalk), false, P);
        const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        const FIntVector First(FMath::RoundToInt(From.X / Cell), FMath::RoundToInt(From.Y / Cell), Layer(0.f));
        Seen.Add(First, 0.f);
        Open.Add(First);
        for (int32 i = 0; i < Open.Num() && Seen.Num() < 75000; ++i)
        {
            const float Z = Seen[Open[i]];
            for (const FIntPoint& D : { FIntPoint(1,0), FIntPoint(-1,0), FIntPoint(0,1), FIntPoint(0,-1) })
            {
                const FVector To((Open[i].X + D.X) * Cell, (Open[i].Y + D.Y) * Cell, Z);
                FHitResult Floor;
                if (!W->LineTraceSingleByObjectType(Floor, To + FVector(0, 0, 60), To - FVector(0, 0, 450), Solid, Q) || Floor.ImpactNormal.Z < .7f || Floor.bStartPenetrating) continue;
                const float NewZ = Floor.ImpactPoint.Z;
                const FIntVector N(Open[i].X + D.X, Open[i].Y + D.Y, Layer(NewZ));
                if (Seen.Contains(N)) continue;
                if (bNoBridge && NewZ > -200.f && To.X > -7350.f && To.X < -4450.f && FMath::Abs(To.Y) < 700.f) continue;
                const FVector A(Open[i].X * Cell, Open[i].Y * Cell, FMath::Max(Z, NewZ) + 105.f), B(To.X, To.Y, A.Z);
                FHitResult Wall;
                if (W->SweepSingleByObjectType(Wall, A, B, FQuat::Identity, Solid, FCollisionShape::MakeCapsule(34.f, 60.f), Q))
                {
                    if (bNoBridge && To.X > -4900 && To.X < -4300 && To.Y > 1000 && To.Y < 2100)
                        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT stairs stop (%.0f, %.0f, %.0f) by %s"), To.X, To.Y, NewZ, *GetNameSafe(Wall.GetActor()));
                    continue;
                }
                Seen.Add(N, NewZ);
                Open.Add(N);
                if (Out.Len() < 90 && !Place.Edge.IsInside(FVector2D(To.X, To.Y))) Out += FString::Printf(TEXT(" (%.0f, %.0f, %.0f)"), To.X, To.Y, NewZ);
            }
        }
        return Seen;
    };
    const auto Reached = [](const TMap<FIntVector, float>& Seen, const FVector& At)
    {
        for (int32 x = -2; x <= 2; ++x) for (int32 y = -2; y <= 2; ++y) for (int32 l = -2; l <= 4; ++l)
            if (const float* Z = Seen.Find(FIntVector(FMath::RoundToInt(At.X / 80.f) + x, FMath::RoundToInt(At.Y / 80.f) + y, l)))
                if (FMath::Abs(*Z - At.Z) < 260.f) return true;
        return false;
    };
    FString Out, Missed, Blocked;
    const TMap<FIntVector, float> All = Explore(false, Out);
    for (const FVector& At : Place.Sites) if (!Reached(All, At)) Missed += FString::Printf(TEXT(" (%.0f, %.0f)"), At.X, At.Y);
    Proof(TEXT("every_place_reached"), Missed.IsEmpty(), Missed.IsEmpty() ? FString::Printf(TEXT("%.0f square metres to walk"), All.Num() * .64f) : Missed);
    Proof(TEXT("no_way_out"), Out.IsEmpty(), Out.IsEmpty() ? FString(TEXT("every walk stays inside")) : Out);
    if (!bRoad) { Finish(); Next(200); return; }
    // A loose "near the shop" check can pass on the floor below it.
    // Require a connected upper floor AND a full standing sweep through
    // the arch. The lower pair tests the two halves of the carpet shortcut.
    const auto Passage = [&](const TCHAR* Key, FVector A, FVector B, float Half, bool bWantOpen = true)
    {
        FHitResult Hit;
        const bool bBlocked = W->SweepSingleByObjectType(Hit, A, B, FQuat::Identity,
            FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(42.f, Half),
            FCollisionQueryParams(SCENE_QUERY_STAT(MarketPassage), false, P));
        Proof(Key, bBlocked != bWantOpen, bBlocked
            ? FString::Printf(TEXT("blocked by %s at %s"), *GetNameSafe(Hit.GetActor()), *Hit.Location.ToCompactString())
            : FString(TEXT("clear")));
    };
    const float* Upper = All.Find(FIntVector(-128, 5, 2));
    Proof(TEXT("market_stair"), Upper && FMath::Abs(*Upper - 401.f) < 8.f,
        FString::Printf(TEXT("balcony floor %.0f cm"), Upper ? *Upper : -1.f));
    Passage(TEXT("gallery_arch"), {-10240,1480,499}, {-10240,400,499}, 94);
    Passage(TEXT("wheelwright_exit"), {-10115,1210,98}, {-10115,1730,98}, 94);
    Passage(TEXT("rear_lane"), {-10115,1730,98}, {-9330,1730,98}, 94);
    Passage(TEXT("market_charge"), {-11320,-185,98}, {-9650,-185,98}, 94);
    Passage(TEXT("market_dodge"), {-11100,-185,98}, {-11100,100,98}, 94);
    Passage(TEXT("blue_walk"), {-8735,410,98}, {-8735,705,98}, 94);
    Passage(TEXT("blue_low"), {-8910,410,59}, {-8910,705,59}, 55);
    Passage(TEXT("blue_requires_duck"), {-8910,410,98}, {-8910,705,98}, 94, false);
    Missed.Reset();
    const TMap<FIntVector, float> Low = Explore(true, Out);
    for (const FFBStop& Stop : AFBHall::Stops())
    {
        if (!Reached(All, Stop.At) || !Reached(All, Stop.Back)) Missed += FString::Printf(TEXT(" %s;"), Stop.Goal);
        for (const FVector& At : Stop.Sites) { if (!Reached(All, At)) Missed += FString::Printf(TEXT(" (%.0f, %.0f)"), At.X, At.Y); Clear(At, Blocked); }
        Clear(Stop.Back, Blocked);
    }
    Proof(TEXT("mission_reaches_everywhere"), Missed.IsEmpty(), Missed.IsEmpty() ? FString::Printf(TEXT("%.0f square metres to walk"), All.Num() * .64f) : Missed);
    FBox Reach(ForceInit);
    for (const auto& At : Low) if (At.Value < -200.f) Reach += FVector(At.Key.X * 80.f, At.Key.Y * 80.f, At.Value);
    FBox Bank(ForceInit);
    for (const auto& At : Low) if (At.Value > -200.f && At.Key.X * 80 > -4900) Bank += FVector(At.Key.X * 80.f, At.Key.Y * 80.f, At.Value);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT low_road %s up: %s"), *Reach.ToString(), *Bank.ToString());
    Proof(TEXT("low_road_works"), Reached(Low, FVector(-2700, 0, 20)), FString::Printf(TEXT("under the bridge and over the barges: %d steps"), Low.Num()));
    Proof(TEXT("mission_places_clear"), Blocked.IsEmpty(), Blocked.IsEmpty() ? FString(TEXT("all clear")) : Blocked);
    Finish();
    Next(200);
}
