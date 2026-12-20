#include "FBFx.h"
#include "Firebird.h"
#include "FBArt.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"

AFBFx::AFBFx()
{
    PrimaryActorTick.bCanEverTick = true;
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetCastShadow(false);
    Mesh->SetMobility(EComponentMobility::Movable);
    RootComponent = Mesh;
}

AFBFx* AFBFx::Spawn(UWorld* World, const FVector& At, const FRotator& Rot, const FVector& Size, const FLinearColor& Color,
                    float Emissive, float InLife, float InLight, float LightRadius, const FVector& InVelocity, float InGravity, bool bSphere)
{
    if (!World || World->GetNetMode() == NM_DedicatedServer) return nullptr;
    FActorSpawnParameters P;
    P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    AFBFx* F = World->SpawnActor<AFBFx>(AFBFx::StaticClass(), At, Rot, P);
    if (!F) return nullptr;
    F->Mesh->SetStaticMesh(bSphere ? FB::Sphere() : FB::Cube());
    F->Mat = Emissive < .6f ? FBArt::Surface(F, TEXT("M_FB_AshShell"), FLinearColor(.7f, .65f, .6f)) : FB::MakeGlow(F, Color, Emissive);
    F->Mesh->SetMaterial(0, F->Mat);
    F->Scale0 = Size / 100.f;
    F->Mesh->SetWorldScale3D(F->Scale0);
    F->Life = FMath::Max(0.02f, InLife);
    F->Emissive0 = Emissive;
    F->Velocity = InVelocity;
    F->Gravity = InGravity;
    F->Light0 = InLight;
    if (InLight > 0.f)
    {
        F->Light = NewObject<UPointLightComponent>(F);
        F->Light->SetupAttachment(F->Mesh);
        F->Light->SetCastShadows(false);
        F->Light->SetIntensityUnits(ELightUnits::Candelas);
        F->Light->SetMobility(EComponentMobility::Movable);
        F->Light->SetLightColor(Color);
        F->Light->SetIntensity(InLight);
        F->Light->SetAttenuationRadius(LightRadius);
        // the light shouldn't inherit the mesh's (tiny or stretched) scale
        F->Light->SetUsingAbsoluteScale(true);
        F->Light->SetVolumetricScatteringIntensity(0.25f);
        F->Light->RegisterComponent();
    }
    return F;
}

void AFBFx::Burst(UWorld* World, const FVector& At, int32 N, const FLinearColor& Color, float Speed, float InLife, float Size, float InGravity, float Emissive)
{
    for (int32 i = 0; i < N; ++i)
    {
        FVector Dir = FMath::VRand();
        Dir.Z = FMath::Abs(Dir.Z) * 0.8f + 0.2f;
        const float S = Size * FMath::FRandRange(0.6f, 1.3f);
        const bool bMote = Emissive > .6f;
        const FVector Shape = bMote ? FVector(S * .65f, S * .65f, S * 1.4f) : FVector(S, S, S);
        AFBFx* Particle = Spawn(World, At + Dir * 10.f, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), 0.f), Shape, Color, FMath::Min(Emissive, 4.f),
              InLife * FMath::FRandRange(0.7f, 1.3f), 0.f, 0.f, Dir * Speed * FMath::FRandRange(0.5f, 1.f), InGravity, bMote);
        if (Particle)
        {
            Particle->Mesh->SetStaticMesh(FBArt::Mesh(bMote ? TEXT("SM_FB_LightMote") : TEXT("SM_FB_AshShard")));
            Particle->Spin = FRotator(FMath::FRandRange(-120.f, 120.f), FMath::FRandRange(-160.f, 160.f), FMath::FRandRange(-100.f, 100.f));
        }
    }
}

void AFBFx::Impact(UWorld* World, const FVector& At, const FVector& Normal, EFBImpactSurface Surface, float Scale)
{
    if (!World || World->GetNetMode() == NM_DedicatedServer) return;
    const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal.GetSafeNormal();
    const float S = FMath::Clamp(Scale, 0.4f, 2.5f);

    auto Spray = [&](int32 Count, const FLinearColor& Col, float Speed, float Life, float Sz, float Grav, float Emis, float Spread)
    {
        for (int32 i = 0; i < Count; ++i)
        {
            const FVector Dir = (N + FMath::VRand() * Spread).GetSafeNormal();
            const float P = Sz * S * FMath::FRandRange(0.65f, 1.35f);
            const bool bHot = Emis > .6f;
            // The light mote is a six-vertex seed, long along Z, half-width
            // on X/Y. Keep plate sparks wide enough to survive at range.
            const bool bBrass = Surface == EFBImpactSurface::Brass;
            const FVector Shape = bBrass ? FVector(P, P, P * 2.7f) :
                bHot ? FVector(P * .55f, P * .55f, P * 1.9f) : FVector(P, P, P);
            const FRotator Aim = bBrass ? FRotationMatrix::MakeFromZ(Dir).Rotator() : Dir.Rotation();
            if (AFBFx* F = Spawn(World, At + N * 4.f, Aim, Shape, Col, FMath::Min(Emis, 6.f),
                    Life * FMath::FRandRange(0.7f, 1.25f), 0.f, 0.f, Dir * Speed * FMath::FRandRange(0.55f, 1.15f), Grav, bHot))
            {
                F->Mesh->SetStaticMesh(FBArt::Mesh(bHot ? TEXT("SM_FB_LightMote") : TEXT("SM_FB_AshShard")));
                if (bBrass)
                {
                    F->Mesh->SetForcedLodModel(1);
                    F->SkipsLeft = 2;
                    // Half the shower spits down the plate, the rest fans out.
                    if (i % 2 == 0) F->Velocity.Z = -FMath::Abs(F->Velocity.Z) - 155.f;
                }
                F->Spin = FRotator(FMath::FRandRange(-240.f, 240.f), FMath::FRandRange(-240.f, 240.f), FMath::FRandRange(-200.f, 200.f));
            }
        }
    };

    switch (Surface)
    {
    case EFBImpactSurface::Brass:
        // Bright gold-white helmet/armor ricochet sparks + quick hot glint
        Spawn(World, At + N * 3.f, FRotator::ZeroRotator, FVector(8.f * S), FLinearColor(1.f, .88f, .52f), 5.f, .14f, 16.f * S, 260.f, FVector::ZeroVector, 0.f, true);
        Spray(FMath::RoundToInt(12 * S), FLinearColor(1.f, .59f, .12f), 560.f * S, .58f, 4.8f, 980.f, 6.f, .95f);
        break;
    case EFBImpactSurface::Glass:
        // Shattering amber/aether flask shards + bright flash
        Spawn(World, At + N * 4.f, FRotator::ZeroRotator, FVector(14.f * S), FLinearColor(.52f, .96f, .72f), 4.f, .14f, 18.f * S, 360.f, FVector::ZeroVector, 0.f, true);
        Spray(FMath::RoundToInt(11 * S), FLinearColor(.64f, .95f, .78f), 410.f * S, .46f, 3.2f, 920.f, 3.2f, 1.05f);
        Spray(FMath::RoundToInt(7 * S), FB::Amber, 280.f * S, .55f, 3.8f, 650.f, 4.f, 1.1f);
        break;
    case EFBImpactSurface::Cloth:
        // Weathered leather & wool dust + warm thread flecks (kid-safe, zero gore)
        Spray(FMath::RoundToInt(6 * S), FLinearColor(.18f, .12f, .07f), 210.f * S, .44f, 4.2f, 380.f, 0.f, .85f);
        Spray(FMath::RoundToInt(3 * S), FLinearColor(.42f, .34f, .24f), 140.f * S, .52f, 5.2f, 120.f, 0.f, 1.1f);
        break;
    case EFBImpactSurface::Fire:
        // Explosive ember splash + shockwave flash + lingering smoke shards
        Spawn(World, At + N * 6.f, FRotator::ZeroRotator, FVector(28.f * S), FB::Orange, 5.5f, .18f, 34.f * S, 640.f, FVector::ZeroVector, 0.f, true);
        Spray(FMath::RoundToInt(14 * S), FB::Orange, 480.f * S, .58f, 4.0f, 760.f, 5.f, 1.15f);
        Spray(FMath::RoundToInt(7 * S), FLinearColor(.24f, .19f, .15f), 260.f * S, .65f, 6.2f, 420.f, 0.f, 1.2f);
        break;
    case EFBImpactSurface::Stone:
    default:
        // Cobblestone dust puff + chipping debris + tiny flint spark
        Spray(FMath::RoundToInt(6 * S), FLinearColor(.34f, .28f, .22f), 260.f * S, .48f, 4.6f, 780.f, 0.f, .9f);
        Spray(FMath::RoundToInt(3 * S), FB::Amber, 380.f * S, .24f, 2.2f, 640.f, 4.f, .65f);
        break;
    }
}

AFBFx* AFBFx::Resonance(UWorld* World, const FVector& At, const FLinearColor& Color, float Diameter, float InLife, const FRotator& Rotation)
{
    AFBFx* F = Spawn(World, At, Rotation, FVector(Diameter), Color, 2.5f, InLife, 12.f, 600.f, FVector(0, 0, 24));
    if (F)
    {
        F->Mesh->SetStaticMesh(FBArt::Mesh(TEXT("SM_FB_ResonanceRing")));
        F->Mesh->SetForcedLodModel(1); // Preserve the narrow arc on this short-lived effect.
        F->Mat = FBArt::Surface(F, TEXT("M_FB_Amber"), Color);
        F->Mat->SetScalarParameterValue(TEXT("Emissive"), 2.5f);
        F->Mesh->SetMaterial(0, F->Mat);
        F->bExpanding = true;
        F->Spin = FRotator(0, 45, 0);
    }
    return F;
}

void AFBFx::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Age += DeltaSeconds;
    const float K = FMath::Clamp(1.f - Age / Life, 0.f, 1.f);
    Velocity.Z -= Gravity * DeltaSeconds;
    Velocity *= FMath::Exp(-DeltaSeconds * 1.5f);   // air drag
    if (SkipsLeft)
    {
        // Sweep against scenery only. No simulated bodies, pawn contact
        // or replicated debris, and never assume a flat floor at Z=0.
        FHitResult Hit;
        const FVector End = GetActorLocation() + Velocity * DeltaSeconds;
        if (GetWorld()->LineTraceSingleByObjectType(Hit, GetActorLocation(), End, FCollisionObjectQueryParams(ECC_WorldStatic)))
        {
            const FVector N = Hit.ImpactNormal;
            SetActorLocation(Hit.ImpactPoint + N * .8);
            const FVector Tangent = FVector::VectorPlaneProject(Velocity, N);
            Velocity = Tangent * .72 - N * (.32 * FVector::DotProduct(Velocity, N));
            Emissive0 *= .76f;
            if (--SkipsLeft == 0 || Hit.bStartPenetrating) { Destroy(); return; }
        }
        else SetActorLocation(End);
        SetActorRotation(FRotationMatrix::MakeFromZ(Velocity).Rotator());
    }
    else
    {
        if (!Velocity.IsNearlyZero()) AddActorWorldOffset(Velocity * DeltaSeconds);
        if (!Spin.IsNearlyZero()) AddActorLocalRotation(Spin * DeltaSeconds);
    }
    Mesh->SetWorldScale3D(Scale0 * (bExpanding ? .3f + 1.2f * (1.f - K) : .35f + .65f * K));
    if (Mat) Mat->SetScalarParameterValue(TEXT("Emissive"), Emissive0 * K);
    if (Light0 > 0.f) Light->SetIntensity(Light0 * K * K);
    if (Age >= Life) Destroy();
}
