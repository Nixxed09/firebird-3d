#include "FBLaunchVent.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FirebirdCharacter.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

AFBLaunchVent::AFBLaunchVent()
{
    PrimaryActorTick.bCanEverTick = false;

    Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
    Trigger->InitBoxExtent(FVector(95.f, 95.f, 45.f));
    Trigger->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
    Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
    Trigger->SetGenerateOverlapEvents(true);
    RootComponent = Trigger;

    RimMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rim"));
    RimMesh->SetupAttachment(RootComponent);
    RimMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    RimMesh->SetCanEverAffectNavigation(false);
}

void AFBLaunchVent::BeginPlay()
{
    Super::BeginPlay();
    if (Trigger)
    {
        Trigger->OnComponentBeginOverlap.AddDynamic(this, &AFBLaunchVent::OnVentOverlap);
    }
    if (RimMesh && !RimMesh->GetStaticMesh())
    {
        if (UStaticMesh* Cyl = FB::Cylinder())
        {
            RimMesh->SetStaticMesh(Cyl);
            RimMesh->SetRelativeLocation(FVector(0.f, 0.f, -35.f));
            RimMesh->SetRelativeScale3D(FVector(1.9f, 1.9f, 0.14f));
            RimMesh->SetMaterial(0, FB::MakeSurface(this, FB::Brass, 0.f, 0.38f, 0.82f));
        }
    }
}

void AFBLaunchVent::OnVentOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
    AFirebirdCharacter* Char = Cast<AFirebirdCharacter>(OtherActor);
    if (!Char || Char->bDead || !GetWorld()) return;

    const double Now = GetWorld()->GetTimeSeconds();
    if (const double* Prev = LastLaunchTime.Find(Char))
    {
        if (Now - *Prev < CooldownSec) return;
    }
    LastLaunchTime.Add(Char, Now);

    // Preserve horizontal dash/slide momentum cleanly (Titanfall/Quake air carry) + air-whoosh feedback
    FVector Carried = Char->GetVelocity();
    Carried.Z = 0.f;
    FVector FinalVel = LaunchVelocity;
    FinalVel.X += Carried.X * 0.55f;
    FinalVel.Y += Carried.Y * 0.55f;
    Char->LaunchCharacter(FinalVel, true, true);
    FB::Sound(this, TEXT("dash"), GetActorLocation(), 0.72f, 1.38f);
    AFBFx::Burst(GetWorld(), GetActorLocation(), 7, FB::Limestone, 340.f, 0.28f, 2.8f, 180.f, 0.f);
}
