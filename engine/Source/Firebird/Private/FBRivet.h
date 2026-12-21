#pragma once

#include "CoreMinimal.h"
#include "FBRivetPolicy.h"

class AFirebirdCharacter;
class AFBHall;

namespace FBRivet
{
    const TCHAR* Name(int32 Id);
    const TCHAR* Tip(int32 Id);
    int32 Find(const FString& Text);
    void Drive(AFirebirdCharacter* Me, float Seconds);
    void Finish(AFBHall* Hall);
    void Walk(class UWorld* World);
}
