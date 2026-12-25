#pragma once

#include "CoreMinimal.h"
#include "FBHall.h"

struct FFBLevelMenuEntry
{
    FString ModeName;
    FString Name;
    FString Tag;
    FString Art;
    FString Tip;
    FString Move;
    FString LocalAction;
    FString HostAction;
    int32 Rules = 1;
};

struct FFBLevelMoment
{
    FString Name;
    FString MapPath;
    FVector Pos = FVector::ZeroVector;
    float Yaw = 0.f;
    float Pitch = 0.f;
    FString Hour;
    FString Label;
    int32 WeaponKind = -1;
};

struct FFBLevelDef
{
    FString Slug;
    FString MapPath;
    FString MapShort;
    bool bIsTown = true;
    bool bDefaultDuel = false;
    bool bHasPlace = false;
    FFBPlace Place;
    TArray<FFBLevelMenuEntry> Menus;
    TArray<FFBLevelMoment> Moments;
};

/**
 * Data-driven level manifest registry (`Content/Firebird/Data/Levels/*.json`).
 * Adding a new 1880s city plaza or district takes ONE JSON file and zero C++ edits.
 */
namespace FBLevelRegistry
{
    void EnsureLoaded();
    const TArray<TUniquePtr<FFBLevelDef>>& All();
    const FFBLevelDef* FindBySlug(const FString& Slug);
    const FFBLevelDef* FindByMapName(const FString& MapName);
    bool IsTownMap(const FString& MapName);
    bool IsDefaultDuelMap(const FString& MapName);
    const FFBPlace* FindPlace(const FString& MapName);
    const TCHAR* ResolveActionMap(const FString& Action, const TCHAR* Prefix, bool* OutDefaultDuel = nullptr);
    const FFBLevelMoment* FindMoment(const FString& MomentName);
}
