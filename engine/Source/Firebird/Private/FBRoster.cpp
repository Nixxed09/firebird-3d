#include "FBRoster.h"
#include "Hollow.h"
#include "FBHound.h"
#include "FBBellkeeper.h"
#include "FBGiant.h"

UClass* FBRoster::Pick(int32 Wave, bool bRush, int32 Pending, int32 Players)
{
    UClass* Hollow = AHollow::StaticClass();
    UClass* Hound = AFBHound::StaticClass();
    UClass* Keeper = AFBBellkeeper::StaticClass();
    UClass* Giant = AFBGiant::StaticClass();
    if (bRush)
    {
        static int32 RushSerial = 0;
        const int32 S = RushSerial++;
        return S % 10 == 9 ? Giant : S % 8 == 7 ? Keeper : S % 3 == 2 ? Hound : Hollow;
    }
    // the wave's size, as AFBHall::Tick sets it
    const int32 Total = 1 + Wave * 2 + (FMath::Max(1, Players) - 1) * 2;
    const int32 Nth = FMath::Max(0, Total - Pending);   // 0 = the wave's first spawn
    if (Wave <= 1) return Hollow;
    // Wave 2 introduces a towering Giant Brute mid-wave (scales with co-op players)
    if (Wave == 2)
    {
        if (Nth == 3 || (Players >= 3 && Nth == 6)) return Giant;
        return Nth % 2 == 0 ? Hound : Hollow;
    }
    // Wave 3 mixes Bellkeepers, towering Giants, Hounds, and Rebuilders
    if (Nth == 0 || (Players >= 3 && Nth == 5)) return Keeper;
    if (Nth == 2 || (Players >= 2 && Nth == 6)) return Giant;
    return Nth % 3 == 1 ? Hound : Hollow;
}
