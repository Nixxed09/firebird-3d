#include "FBDuelRules.h"
#include "Firebird.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
    struct FTable
    {
        TMap<FString, FFBDuelRules> Presets;
        TArray<FString> FamilyTest;
        int32 Pick = 0;          // index into FamilyTest
        bool bOverridden = false;
        FFBDuelRules Current;
    };

    FString Env(const TCHAR* Name) { return FPlatformMisc::GetEnvironmentVariable(Name); }

    void Resolve(FTable& T)
    {
        const FString* Name = T.FamilyTest.IsValidIndex(T.Pick) ? &T.FamilyTest[T.Pick] : nullptr;
        const FString Forced = Env(TEXT("FB_DUEL_RULES"));
        if (!Forced.IsEmpty()) Name = &Forced;
        const FFBDuelRules* P = Name ? T.Presets.Find(*Name) : nullptr;
        T.Current = P ? *P : FFBDuelRules();
        // Single-value dials for tools/experiment.py, clamped so a typo can't break a match.
        const FString Tags = Env(TEXT("FB_DUEL_TAGS")), Heal = Env(TEXT("FB_DUEL_HEAL")), Dmg = Env(TEXT("FB_DUEL_DAMAGE"));
        if (!Tags.IsEmpty()) T.Current.Tags = FMath::Clamp(FCString::Atoi(*Tags), 1, 15);
        if (!Heal.IsEmpty()) T.Current.bHealOnTag = FCString::Atoi(*Heal) != 0;
        if (!Dmg.IsEmpty()) T.Current.Damage = FMath::Clamp(FCString::Atof(*Dmg), 0.25f, 2.f);
        T.bOverridden = !Forced.IsEmpty() || !Tags.IsEmpty() || !Heal.IsEmpty() || !Dmg.IsEmpty();
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT duel_rules name=%s tags=%d heal_on_tag=%d damage=%.2f letter=%c"),
            *T.Current.Name, T.Current.Tags, T.Current.bHealOnTag ? 1 : 0, T.Current.Damage,
            T.bOverridden || T.FamilyTest.IsEmpty() ? TEXT('-') : TCHAR('A' + T.Pick));
    }

    FTable& Table()
    {
        static FTable T = []
        {
            FTable Out;
            FString Raw;
            const FString Path = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Duel/duel-rules.v1.json"));
            TSharedPtr<FJsonObject> Root;
            if (FFileHelper::LoadFileToString(Raw, *Path) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) && Root)
            {
                const TSharedPtr<FJsonObject>* Presets = nullptr;
                if (Root->TryGetObjectField(TEXT("presets"), Presets))
                    for (const auto& It : (*Presets)->Values)
                    {
                        const TSharedPtr<FJsonObject>* O = nullptr;
                        if (!It.Value->TryGetObject(O)) continue;
                        FFBDuelRules R;
                        R.Name = FString(It.Key);
                        double N = 0;
                        if ((*O)->TryGetNumberField(TEXT("tags"), N)) R.Tags = FMath::Clamp(int32(N), 1, 15);
                        (*O)->TryGetBoolField(TEXT("heal_on_tag"), R.bHealOnTag);
                        if ((*O)->TryGetNumberField(TEXT("damage"), N)) R.Damage = FMath::Clamp(float(N), 0.25f, 2.f);
                        Out.Presets.Add(R.Name, R);
                    }
                const TArray<TSharedPtr<FJsonValue>>* Test = nullptr;
                if (Root->TryGetArrayField(TEXT("family_test"), Test))
                    for (const auto& V : *Test)
                        if (Out.Presets.Contains(V->AsString())) Out.FamilyTest.Add(V->AsString());
            }
            else UE_LOG(LogFirebird, Warning, TEXT("FB duel rules: %s missing or unreadable, using classic"), *Path);
            Resolve(Out);
            return Out;
        }();
        return T;
    }
}

const FFBDuelRules& FFBDuelRules::Get() { return Table().Current; }

TCHAR FFBDuelRules::Flip()
{
    FTable& T = Table();
    if (T.FamilyTest.IsEmpty()) return 0;
    T.Pick = (T.Pick + 1) % T.FamilyTest.Num();
    Resolve(T);
    return Letter();
}

TCHAR FFBDuelRules::Letter()
{
    const FTable& T = Table();
    return T.bOverridden || T.FamilyTest.IsEmpty() ? 0 : TCHAR('A' + T.Pick);
}
