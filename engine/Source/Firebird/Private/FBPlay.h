#pragma once

#include "CoreMinimal.h"
#include "FBLevelRegistry.h"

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
        static TArray<FMode> Data = []()
        {
            TArray<FMode> List = {
#include "FBPlayCatalog.inl"
            };
            // Dynamically merge any data-driven level manifests (`Content/Firebird/Data/Levels/*.json`)
            // without duplicating entries already present in FBPlayCatalog.inl.
            for (const auto& Def : FBLevelRegistry::All())
            {
                for (const FFBLevelMenuEntry& Entry : Def->Menus)
                {
                    for (FMode& M : List)
                    {
                        if (!Entry.ModeName.Equals(M.Card.Name, ESearchCase::IgnoreCase)) continue;
                        bool bExists = false;
                        for (const FPlace& Existing : M.Places)
                        {
                            if (Entry.LocalAction.Equals(Existing.Local, ESearchCase::IgnoreCase))
                            {
                                bExists = true;
                                break;
                            }
                        }
                        if (!bExists)
                        {
                            FPlace P;
                            P.Card = { *Entry.Name, *Entry.Tag, *Entry.Art, *Entry.Tip, *Entry.Move };
                            P.Local = *Entry.LocalAction;
                            P.Host = *Entry.HostAction;
                            P.Rules = Entry.Rules;
                            M.Places.Add(P);
                        }
                    }
                }
            }
            return List;
        }();
        return Data;
    }
}
