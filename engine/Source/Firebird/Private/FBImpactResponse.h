#pragma once

#include "FBFx.h"

class USkeletalMeshComponent;

// Visual feedback never decides whether a hit counted. The host has already
// resolved the shot against FBHitZones and grouped pellets by victim.
namespace FBImpact
{
    enum class EBody : uint8 { Coat, Clockwork, Shell };
    struct FResponse
    {
        EFBImpactSurface Surface;
        FName Sound;
        float Pitch;
        float Scale;
    };

    FResponse Resolve(EBody Body, FName Part, bool bMelee);

    // Two unposed mesh-space centres, in cm. Keep the newest first. No
    // per-frame world-space updates, spawned decals or texture allocations.
    constexpr int32 Capacity = 2;
    using FMarks = TArray<FVector_NetQuantize10>;
    bool Record(FMarks& Marks, const USkeletalMeshComponent& Mesh, const FHitResult& Hit);
    void Apply(const FMarks& Marks, UMaterialInstanceDynamic& Material);
}
