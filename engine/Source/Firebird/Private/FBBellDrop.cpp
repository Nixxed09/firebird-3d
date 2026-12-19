// The World Bell coming down at sunset, as the Titan arrives (docs/WORLD_BELL.md, "The bell comes down").
#include "FBBellDrop.h"
#include "FBHall.h"
#include "FBAudio.h"
#include "Firebird.h"
#include "EngineUtils.h"
#include "Engine/DirectionalLight.h"
#include "Components/LightComponent.h"

AFBBellDrop::AFBBellDrop()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFBBellDrop::BeginPlay()
{
    Super::BeginPlay();
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
    {
        AActor* A = *It;
        float Lift = 0.f;
        bool bChain = false, bEnd = false;
        FVector End = FVector::ZeroVector;
        for (const FName& Tag : A->Tags)
        {
            FString S = Tag.ToString();
            if (S.RemoveFromStart(TEXT("Lift:"))) Lift = FCString::Atof(*S);
            else if (S.RemoveFromStart(TEXT("End:"))) { TArray<FString> N; if (S.ParseIntoArray(N, TEXT(",")) == 3) { End = FVector(FCString::Atof(*N[0]), FCString::Atof(*N[1]), FCString::Atof(*N[2])); bEnd = true; } }
            else if (S == TEXT("Chain")) bChain = true;
            else if (S == TEXT("NightOnly")) Night.Add(A);
            else if (S == TEXT("DayOnly")) Day.Add(A);
            else if (S == TEXT("Sun")) Sun = Cast<ADirectionalLight>(A);
        }
        if (!Lift) continue;
        if (USceneComponent* Root = A->GetRootComponent()) Root->SetMobility(EComponentMobility::Movable);
        if (bChain && bEnd) Swings.Add({ A, End, Lift });
        else Moves.Add({ A, A->GetActorLocation(), Lift });
    }
    if (Sun.IsValid())
    {
        SunFrom = Sun->GetActorRotation();
        SunPower = Sun->GetLightComponent()->Intensity;
        SunColour = Sun->GetLightComponent()->GetLightColor();
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT bell_drop moves=%d chains=%d night=%d day=%d sun=%d"), Moves.Num(), Swings.Num(), Night.Num(), Day.Num(), Sun.IsValid());
    Show(0.f);
}

void AFBBellDrop::Tick(float Dt)
{
    Super::Tick(Dt);
    const AFBHall* Hall = AFBHall::Get(GetWorld());
    const bool bNow = Hall && Hall->bFinale && Hall->Winner < 0;
    if (bNow && !bDown)
    {
        FB::Sound2D(this, TEXT("release"), 1.f, .45f);          // the bell, struck once as it lets go
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT bell_down"));
    }
    if (bDown && !bNow && Hall && Hall->Winner < 0) Show(0.f);   // a new round: day again at once
    bDown = bNow;
    if (bDown && T < 1.f) Show(FMath::Min(1.f, T + Dt / Seconds));
}

void AFBBellDrop::Show(float To)
{
    if (To == T) return;
    T = To;
    const float E = FMath::SmoothStep(0.f, 1.f, T);
    for (const FMove& M : Moves)
        if (AActor* A = M.Who.Get()) A->SetActorLocation(M.From + FVector(0, 0, M.Lift * E));
    for (const FSwing& S : Swings)
        if (AActor* A = S.Who.Get())
        {
            const FVector Was = S.End - A->GetActorLocation(), Now = Was + FVector(0, 0, S.Lift * E);
            A->SetActorRotation(FQuat::FindBetweenVectors(Was, Now));
            A->SetActorScale3D(FVector(Now.Size() / FMath::Max(1.f, (float)Was.Size())));
        }
    for (const auto& A : Night) if (A.IsValid()) { A->SetActorHiddenInGame(T < .5f); A->SetActorEnableCollision(T >= .5f); }   // hidden things must not stop shots
    for (const auto& A : Day) if (A.IsValid()) { A->SetActorHiddenInGame(T >= .5f); A->SetActorEnableCollision(T < .5f); }
    if (ADirectionalLight* L = Sun.Get())                      // the sun goes down to the horizon, reddening
    {
        L->SetActorRotation(FRotator(FMath::Lerp(SunFrom.Pitch, -4.f, E), SunFrom.Yaw + 25.f * E, 0.f));
        L->GetLightComponent()->SetIntensity(FMath::Lerp(SunPower, SunPower * .55f, E));
        L->GetLightComponent()->SetLightColor(FMath::Lerp(SunColour, FLinearColor(1.f, .42f, .18f), E));
    }
}
