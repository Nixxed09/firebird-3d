#pragma once

#include "CoreMinimal.h"

// Which kind of Hollow the hall spawns next (docs/REPLAY_DEPTH.md, "The roster").
// Siege: wave 1 is plain Hollows; wave 2 opens with a Hound and alternates;
// wave 3 opens with a Bellkeeper, then Hounds and Hollows for it to ward.
// Spark Rush mixes all three from the start.
namespace FBRoster
{
    // Pending: Hollows still to spawn in this wave, counting this one.
    UClass* Pick(int32 Wave, bool bRush, int32 Pending, int32 Players);
}
