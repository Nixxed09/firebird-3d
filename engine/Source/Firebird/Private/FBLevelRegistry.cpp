#include "FBLevelRegistry.h"
#include "Firebird.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace FBLevelRegistry
{
    static TArray<TUniquePtr<FFBLevelDef>> GLevels;
    static bool GLoaded = false;

    static bool ParseVec3Array(const TSharedPtr<FJsonValue>& Val, FVector& Out)
    {
        const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
        if (!Val.IsValid() || !Val->TryGetArray(Arr) || !Arr || Arr->Num() < 3) return false;
        Out.X = static_cast<float>((*Arr)[0]->AsNumber());
        Out.Y = static_cast<float>((*Arr)[1]->AsNumber());
        Out.Z = static_cast<float>((*Arr)[2]->AsNumber());
        return true;
    }

    static bool ParseVec2Array(const TSharedPtr<FJsonValue>& Val, FVector2D& Out)
    {
        const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
        if (!Val.IsValid() || !Val->TryGetArray(Arr) || !Arr || Arr->Num() < 2) return false;
        Out.X = static_cast<float>((*Arr)[0]->AsNumber());
        Out.Y = static_cast<float>((*Arr)[1]->AsNumber());
        return true;
    }

    void EnsureLoaded()
    {
        if (GLoaded) return;
        GLoaded = true;

        const FString Dir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Levels"));
        TArray<FString> Files;
        IFileManager::Get().FindFiles(Files, *FPaths::Combine(Dir, TEXT("*.json")), true, false);
        Files.Sort();

        for (const FString& FileName : Files)
        {
            const FString FullPath = FPaths::Combine(Dir, FileName);
            FString Raw;
            if (!FFileHelper::LoadFileToString(Raw, *FullPath)) continue;

            TSharedPtr<FJsonObject> Root;
            TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
            if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
            {
                UE_LOG(LogFirebird, Warning, TEXT("FB_LEVEL_REGISTRY invalid JSON: %s"), *FullPath);
                continue;
            }

            TUniquePtr<FFBLevelDef> Def = MakeUnique<FFBLevelDef>();
            Root->TryGetStringField(TEXT("slug"), Def->Slug);
            Root->TryGetStringField(TEXT("map_path"), Def->MapPath);
            Root->TryGetStringField(TEXT("map_short"), Def->MapShort);
            if (Def->MapShort.IsEmpty() && !Def->MapPath.IsEmpty())
            {
                Def->MapShort = FPackageName::GetShortName(Def->MapPath);
            }
            if (Def->Slug.IsEmpty() || Def->MapPath.IsEmpty()) continue;

            Root->TryGetBoolField(TEXT("is_town"), Def->bIsTown);
            Root->TryGetBoolField(TEXT("default_duel"), Def->bDefaultDuel);

            // Optional tactical place definition (bounds, enemy sites, boss sites, pickups)
            const TSharedPtr<FJsonObject>* PlaceObj = nullptr;
            if (Root->TryGetObjectField(TEXT("place"), PlaceObj) && PlaceObj && PlaceObj->IsValid())
            {
                FVector2D BMin(-2000.f, -2000.f), BMax(2000.f, 2000.f);
                if (const TSharedPtr<FJsonValue> V = (*PlaceObj)->TryGetField(TEXT("bounds_min"))) ParseVec2Array(V, BMin);
                if (const TSharedPtr<FJsonValue> V = (*PlaceObj)->TryGetField(TEXT("bounds_max"))) ParseVec2Array(V, BMax);
                Def->Place.Map = *Def->MapShort;
                Def->Place.Edge = FBox2D(BMin, BMax);

                const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
                if ((*PlaceObj)->TryGetArrayField(TEXT("enemy_sites"), Arr) && Arr)
                {
                    for (const auto& Item : *Arr)
                    {
                        FVector P;
                        if (ParseVec3Array(Item, P)) Def->Place.Sites.Add(P);
                    }
                }
                if ((*PlaceObj)->TryGetArrayField(TEXT("boss_sites"), Arr) && Arr)
                {
                    for (const auto& Item : *Arr)
                    {
                        FVector P;
                        if (ParseVec3Array(Item, P)) Def->Place.Boss.Add(P);
                    }
                }
                if ((*PlaceObj)->TryGetArrayField(TEXT("pickups"), Arr) && Arr)
                {
                    for (const auto& Item : *Arr)
                    {
                        FVector2D P;
                        if (ParseVec2Array(Item, P)) Def->Place.Guns.Add(P);
                    }
                }
                Def->bHasPlace = true;
            }

            // Optional menu entries (appended into Co-op / Duel / Rivals without duplicating FBPlayCatalog.inl)
            const TArray<TSharedPtr<FJsonValue>>* MenusArr = nullptr;
            if (Root->TryGetArrayField(TEXT("menus"), MenusArr) && MenusArr)
            {
                for (const auto& MVal : *MenusArr)
                {
                    const TSharedPtr<FJsonObject>* MObj = nullptr;
                    if (!MVal.IsValid() || !MVal->TryGetObject(MObj) || !MObj || !MObj->IsValid()) continue;
                    FFBLevelMenuEntry Entry;
                    (*MObj)->TryGetStringField(TEXT("mode"), Entry.ModeName);
                    (*MObj)->TryGetStringField(TEXT("name"), Entry.Name);
                    (*MObj)->TryGetStringField(TEXT("tag"), Entry.Tag);
                    (*MObj)->TryGetStringField(TEXT("art"), Entry.Art);
                    (*MObj)->TryGetStringField(TEXT("tip"), Entry.Tip);
                    (*MObj)->TryGetStringField(TEXT("move"), Entry.Move);
                    (*MObj)->TryGetStringField(TEXT("local"), Entry.LocalAction);
                    (*MObj)->TryGetStringField(TEXT("host"), Entry.HostAction);
                    double RulesNum = 1.0;
                    if ((*MObj)->TryGetNumberField(TEXT("rules"), RulesNum)) Entry.Rules = static_cast<int32>(RulesNum);
                    if (Entry.LocalAction.IsEmpty()) Entry.LocalAction = TEXT("town_") + Def->Slug;
                    if (Entry.HostAction.IsEmpty()) Entry.HostAction = TEXT("host_town_") + Def->Slug;
                    if (!Entry.ModeName.IsEmpty() && !Entry.Name.IsEmpty())
                    {
                        Def->Menus.Add(MoveTemp(Entry));
                    }
                }
            }

            // Optional instant playtest moments (for ue-moment.ps1 & FBMoment)
            const TArray<TSharedPtr<FJsonValue>>* MomentsArr = nullptr;
            if (Root->TryGetArrayField(TEXT("moments"), MomentsArr) && MomentsArr)
            {
                for (const auto& MVal : *MomentsArr)
                {
                    const TSharedPtr<FJsonObject>* MObj = nullptr;
                    if (!MVal.IsValid() || !MVal->TryGetObject(MObj) || !MObj || !MObj->IsValid()) continue;
                    FFBLevelMoment Mom;
                    (*MObj)->TryGetStringField(TEXT("name"), Mom.Name);
                    Mom.MapPath = Def->MapPath;
                    if (const TSharedPtr<FJsonValue> PVal = (*MObj)->TryGetField(TEXT("pos"))) ParseVec3Array(PVal, Mom.Pos);
                    double Num = 0.0;
                    if ((*MObj)->TryGetNumberField(TEXT("yaw"), Num)) Mom.Yaw = static_cast<float>(Num);
                    if ((*MObj)->TryGetNumberField(TEXT("pitch"), Num)) Mom.Pitch = static_cast<float>(Num);
                    (*MObj)->TryGetStringField(TEXT("hour"), Mom.Hour);
                    (*MObj)->TryGetStringField(TEXT("label"), Mom.Label);
                    if ((*MObj)->TryGetNumberField(TEXT("weapon"), Num)) Mom.WeaponKind = static_cast<int32>(Num);
                    if (!Mom.Name.IsEmpty())
                    {
                        Def->Moments.Add(MoveTemp(Mom));
                    }
                }
            }

            UE_LOG(LogFirebird, Display, TEXT("FB_LEVEL_REGISTRY loaded [%s] -> %s (%d sites, %d menus, %d moments)"),
                *Def->Slug, *Def->MapPath, Def->Place.Sites.Num(), Def->Menus.Num(), Def->Moments.Num());
            GLevels.Add(MoveTemp(Def));
        }
    }

    const TArray<TUniquePtr<FFBLevelDef>>& All()
    {
        EnsureLoaded();
        return GLevels;
    }

    const FFBLevelDef* FindBySlug(const FString& Slug)
    {
        EnsureLoaded();
        for (const auto& D : GLevels)
            if (D->Slug.Equals(Slug, ESearchCase::IgnoreCase)) return D.Get();
        return nullptr;
    }

    const FFBLevelDef* FindByMapName(const FString& MapName)
    {
        EnsureLoaded();
        for (const auto& D : GLevels)
            if (!D->MapShort.IsEmpty() && (MapName.EndsWith(D->MapShort) || MapName.Contains(D->MapShort))) return D.Get();
        return nullptr;
    }

    bool IsTownMap(const FString& MapName)
    {
        if (const FFBLevelDef* D = FindByMapName(MapName)) return D->bIsTown;
        return false;
    }

    bool IsDefaultDuelMap(const FString& MapName)
    {
        if (const FFBLevelDef* D = FindByMapName(MapName)) return D->bDefaultDuel;
        return false;
    }

    const FFBPlace* FindPlace(const FString& MapName)
    {
        if (const FFBLevelDef* D = FindByMapName(MapName))
            if (D->bHasPlace) return &D->Place;
        return nullptr;
    }

    const TCHAR* ResolveActionMap(const FString& Action, const TCHAR* Prefix, bool* OutDefaultDuel)
    {
        EnsureLoaded();
        const FString Pfx(Prefix);
        if (!Action.StartsWith(Pfx)) return nullptr;
        const FString Slug = Action.Mid(Pfx.Len());
        if (const FFBLevelDef* D = FindBySlug(Slug))
        {
            if (OutDefaultDuel) *OutDefaultDuel = D->bDefaultDuel;
            return *D->MapPath;
        }
        return nullptr;
    }

    const FFBLevelMoment* FindMoment(const FString& MomentName)
    {
        EnsureLoaded();
        const FString Clean = MomentName.TrimStartAndEnd().ToLower();
        for (const auto& D : GLevels)
            for (const FFBLevelMoment& M : D->Moments)
                if (M.Name.Equals(Clean, ESearchCase::IgnoreCase)) return &M;
        return nullptr;
    }
}
