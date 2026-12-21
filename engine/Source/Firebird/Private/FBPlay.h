#pragma once

#include "CoreMinimal.h"

namespace FBPlay
{
    struct FCard { const TCHAR *Name, *Tag, *Art, *Tip, *Move; };
    struct FPlace
    {
        FCard Card;
        const TCHAR *Local, *Host;
        int32 Rules;
        bool HasRivals() const { return Rules == 3 || Rules == 4 || Rules == 5; }
    };
    struct FMode { FCard Card; TArray<FPlace> Places; };

    inline const TArray<FMode>& Modes()
    {
        static const TArray<FMode> Data = {
#include "FBPlayCatalog.inl"
        };
        return Data;
    }
}
