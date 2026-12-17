#include "FBAirship.h"
#include "Firebird.h"
#include "EngineUtils.h"
#include "Components/SceneComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Engine/World.h"

static const FName BelowTag(TEXT("Below")), PropTag(TEXT("Prop"));

AFBAirshipDrift::AFBAirshipDrift()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
    RootComponent->SetMobility(EComponentMobility::Movable);
}

static void MakeMovable(AActor* A)
{
    TInlineComponentArray<USceneComponent*> Parts(A);
    for (USceneComponent* C : Parts) C->SetMobility(EComponentMobility::Movable);
}

void AFBAirshipDrift::BeginPlay()
{
    Super::BeginPlay();
    int32 Below = 0;
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
    {
        AActor* A = *It;
        if (A == this) continue;
        if (A->Tags.Contains(BelowTag))
        {
            MakeMovable(A);
            A->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
            Below++;
        }
        else if (A->Tags.Contains(PropTag))
        {
            MakeMovable(A);
            Props.Add(A);
        }
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_AIRSHIP below=%d props=%d lap=%.0fs"), Below, Props.Num(), LapSeconds);
}

void AFBAirshipDrift::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    // everyone sees the town in the same place: the host's clock
    const AGameStateBase* GS = GetWorld()->GetGameState();
    const double T = GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    SetActorRotation(FRotator(0.f, FMath::Fmod(T * 360.0 / FMath::Max(10.f, LapSeconds), 360.0), 0.f));
    for (AActor* P : Props)
        if (IsValid(P)) P->AddActorLocalRotation(FRotator(0.f, 0.f, PropSpeed * DeltaSeconds));
}
