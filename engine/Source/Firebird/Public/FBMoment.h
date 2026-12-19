#pragma once

#include "CoreMinimal.h"

class AFirebirdCharacter;

// Instant playtest Moment Spawner & Live Hot-Warp (tools/ue-moment.ps1).
// Lets the developer or agent drop a human playtester straight into any exact moment,
// coordinate, camera angle, Day/Night hour, and weapon — either on launch (-FBMoment=...)
// or LIVE inside an already-open game window via engine/Saved/live-moment.txt.
namespace FBMoment
{
    void Tick(AFirebirdCharacter* Player, float DeltaSeconds);
    bool ApplySpec(AFirebirdCharacter* Player, const FString& SpecText, bool bAllowOpenLevel = true);
    FString LiveFilePath();
    FString PendingFilePath();
}
