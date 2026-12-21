// The two leaves are authored flat. Rotate from the original transforms every frame
// so a replay, a second round and a late join all land on the same walkable deck.
#include "FBHall.h"
#include "FBAudio.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "TimerManager.h"

namespace
{
    constexpr float QuaySeconds = 1.65f;
    float QuayTime(UWorld* World)
    {
        const AGameStateBase* State = World->GetGameState();
        return State ? State->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
    }
}

void AFBHall::InitQuay()
{
    if (!GetWorld()->GetMapName().EndsWith(TEXT("L_TownRoad")) || QuayParts.Num()) return;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("QuayWestAxle"))) WestPivot = It->GetActorLocation();
        else if (It->ActorHasTag(TEXT("QuayEastAxle"))) EastPivot = It->GetActorLocation();
        else if (It->ActorHasTag(TEXT("QuayPin")) || It->ActorHasTag(TEXT("QuayEye"))) QuayPins.Add(*It);
        else if (It->ActorHasTag(TEXT("QuayReady"))) QuayLights.Add(*It);
        else if (It->ActorHasTag(TEXT("QuayWest")) || It->ActorHasTag(TEXT("QuayEast")))
            QuayParts.Add({*It, It->GetActorTransform(), It->ActorHasTag(TEXT("QuayWest"))});
    }
    if (WestPivot.IsZero() || EastPivot.IsZero() || QuayPins.IsEmpty())
    {
        QuayParts.Reset();
        return;
    }
    SyncQuay();
}

bool AFBHall::TripQuay(AActor* Pin)
{
    if (!HasAuthority() || !bMarch || !Pin || !Pin->ActorHasTag(TEXT("QuayPin"))
        || !QuayPins.Contains(Pin) || QuayParts.IsEmpty() || QuayRelease >= 0.f) return false;
    QuayRelease = QuayTime(GetWorld());
    SyncQuay();
    ForceNetUpdate();
    return true;
}

void AFBHall::SyncQuay()
{
    if (QuayParts.IsEmpty()) return;
    const bool Released = QuayRelease >= 0.f;
    for (auto Pin : QuayPins)
        if (Pin.IsValid())
        {
            Pin->SetActorHiddenInGame(Released);
            Pin->SetActorEnableCollision(!Released && Pin->ActorHasTag(TEXT("QuayPin")));
        }
    for (auto Light : QuayLights) if (Light.IsValid()) Light->SetActorHiddenInGame(true);
    GetWorldTimerManager().ClearTimer(QuayTimer);
    const bool InMotion = Released && QuayTime(GetWorld()) - QuayRelease < QuaySeconds;
    if (InMotion)
    {
        FB::Sound(this, TEXT("caster_open"), WestPivot, .9f, .57f);
        GetWorldTimerManager().SetTimer(QuayTimer, this, &AFBHall::MoveQuay, 1.f / 60.f, true);
    }
    MoveQuay();
}

void AFBHall::MoveQuay()
{
    const float Elapsed = QuayRelease < 0.f ? 0.f : QuayTime(GetWorld()) - QuayRelease;
    const float Alpha = FMath::Clamp(Elapsed / QuaySeconds, 0.f, 1.f);
    const float Angle = 64.f * (1.f - Alpha * Alpha * (3.f - 2.f * Alpha));
    const FQuat West = FRotator(Angle, 0, 0).Quaternion();
    for (const auto& Part : QuayParts)
    {
        if (!Part.Actor.IsValid()) continue;
        const FVector Pivot = Part.West ? WestPivot : EastPivot;
        const FQuat Turn = Part.West ? West : West.Inverse();
        Part.Actor->SetActorLocationAndRotation(Pivot + Turn.RotateVector(Part.Rest.GetLocation() - Pivot),
            Turn * Part.Rest.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
    }
    bQuayDown = Alpha >= 1.f;
    if (!bQuayDown) return;
    for (auto Light : QuayLights) if (Light.IsValid()) Light->SetActorHiddenInGame(false);
    if (GetWorldTimerManager().IsTimerActive(QuayTimer))
        FB::Sound(this, TEXT("caster_close"), (WestPivot + EastPivot) * .5, 1.f, .48f);
    GetWorldTimerManager().ClearTimer(QuayTimer);
}
