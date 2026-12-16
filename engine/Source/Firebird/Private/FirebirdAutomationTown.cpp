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
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

void UFirebirdAutomation::TickTown(AFirebirdCharacter* P, float Dt)
{
    struct FView { const TCHAR* Name; FVector At; FRotator Look; };
    static const FView Views[] = {
        { TEXT("01-start"), {-2150,-250,108}, {5,6,0} }, { TEXT("02-target-view"), {-1900,-1250,108}, {7,26,0} },
        { TEXT("03-palace"), {900,-250,108}, {14,4,0} }, { TEXT("04-from-the-steps"), {2900,-600,345}, {-5,192,0} },
        { TEXT("05-arcade"), {-1700,-2150,108}, {2,2,0} }, { TEXT("06-back-street"), {-2000,-2750,108}, {4,4,0} },
        { TEXT("07-high-walk"), {-1900,2150,530}, {-6,-28,0} }, { TEXT("08-fountain"), {-700,-650,108}, {6,38,0} } };
    UWorld* W = GetWorld();
    P->Input = FFirebirdInput();
    if (Stage < UE_ARRAY_COUNT(Views))
    {
        if (StageT <= Dt * 1.5f)
        {
#if WITH_EDITOR
            if (Stage == 0 && GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            P->TeleportOwned(Views[Stage].At, Views[Stage].Look.Yaw);
            if (AController* C = P->GetController()) C->SetControlRotation(Views[Stage].Look);
        }
        if (StageT > (Stage ? 2.5f : 9.f)) { Shot(Views[Stage].Name); Next(Stage + 1); }
        return;
    }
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
    for (const FVector& At : AFBHall::TownSites()) Clear(At, Bad);
    Proof(TEXT("enemy_places_clear"), Bad.IsEmpty(), Bad.IsEmpty() ? FString::Printf(TEXT("%d places"), AFBHall::TownSites().Num()) : Bad);
    Bad.Reset();
    int32 Starts = 0;
    for (TActorIterator<APlayerStart> It(W); It; ++It, ++Starts) Clear(It->GetActorLocation(), Bad);
    Proof(TEXT("player_starts_clear"), Starts == 4 && Bad.IsEmpty(), FString::Printf(TEXT("%d starts%s"), Starts, *Bad));
    // nobody walks out of the town: from the middle of each side, something stops a person
    Bad.Reset();
    for (const FVector& Way : { FVector(1,0,0), FVector(-1,0,0), FVector(0,1,0), FVector(0,-1,0) })
        for (float Side = -2900.f; Side <= 2300.f; Side += 260.f)
        {
            const FVector From(Way.X ? (Way.X > 0 ? 3300.f : -2500.f) : Side, Way.X ? Side : (Way.Y > 0 ? 1980.f : -2500.f), 700.f);
            FHitResult Hit;
            if (!W->LineTraceSingleByObjectType(Hit, From, From + Way * 1500.f, FCollisionObjectQueryParams(ECC_WorldStatic)))
                Bad += FString::Printf(TEXT(" (%.0f, %.0f)"), From.X, From.Y);
        }
    Proof(TEXT("no_way_out"), Bad.IsEmpty(), Bad.IsEmpty() ? FString(TEXT("every side is closed")) : Bad);
    Finish();
    Next(200);
}
