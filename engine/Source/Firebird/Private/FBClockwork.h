#pragma once

#include "CoreMinimal.h"

// Mechanical stops are sampled in time, so a long frame cannot add an
// extra tooth or leave a weapon between chambers.
namespace FBClockwork
{
    inline float Index(float T)
    {
        // Take up the slack, accelerate, stop against the pawl, settle.
        return FMath::SmoothStep(.18f, .80f, T) + .042f *
            (FMath::SmoothStep(.68f, .80f, T) - FMath::SmoothStep(.80f, 1.f, T));
    }

    inline float Skip(float Seconds)
    {
        return -.36f * FMath::SmoothStep(0.f, .045f, Seconds)
             + 1.36f * Index((Seconds - .045f) / .16f);
    }

    inline float ChargeScale(bool bDamaged, bool bHind)
    {
        // Rear legs supply thrust. A damaged foreleg compromises landing.
        return !bDamaged ? 1.f : bHind ? .76f : .88f;
    }
}
