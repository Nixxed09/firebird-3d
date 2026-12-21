// Play styles, read once from playstyles.ini. See FBPlayStyles.h.
#include "FBPlayStyles.h"
#include "Firebird.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace FBPlayStylesImpl
{
    const TCHAR* Starter =
        TEXT("# Firebird play styles. Each style is five lines: name.run, name.dash, name.look, name.aim.\r\n")
        TEXT("# 1.00 means the same as NIX. NIX is the game as Phoenix locked it and cannot be changed here.\r\n")
        TEXT("#   run   how fast you run            dash  how fast the Ember Dash goes\r\n")
        TEXT("#   look  how fast the view turns     aim   how fast it turns down the sights (a share of look)\r\n")
        TEXT("# Numbers from 0.40 to 1.50. Pick the style in the game: Settings, PLAY STYLE. Up to six styles.\r\n")
        TEXT("# To add your own, copy the four lines with a new name. Restart the game after changing this file.\r\n")
        TEXT("\r\n")
        TEXT("travis.run=0.80\r\n")
        TEXT("travis.dash=0.85\r\n")
        TEXT("travis.look=0.75\r\n")
        TEXT("travis.aim=0.60\r\n");

    TArray<FFBPlayStyle>& All()
    {
        static TArray<FFBPlayStyle> Styles;
        if (Styles.Num()) return Styles;
        Styles.Add(FFBPlayStyle());   // 0: NIX, never read from the file
        FString Text;
        const FString Path = FBPlayStyles::ConfigPath();
        if (!FFileHelper::LoadFileToString(Text, *Path))
        {
            Text = Starter;
            FFileHelper::SaveStringToFile(Text, *Path);
        }
        TArray<FString> Lines;
        Text.ParseIntoArrayLines(Lines);
        for (const FString& Raw : Lines)
        {
            const FString Line = Raw.TrimStartAndEnd();
            FString Left, Value, Name, Key;
            if (Line.StartsWith(TEXT("#")) || !Line.Split(TEXT("="), &Left, &Value) || !Left.TrimStartAndEnd().Split(TEXT("."), &Name, &Key)) continue;
            Name = Name.TrimStartAndEnd().ToUpper().Left(12);
            if (Name.IsEmpty() || Name == TEXT("NIX")) continue;
            FFBPlayStyle* S = Styles.FindByPredicate([&](const FFBPlayStyle& X) { return X.Name == Name; });
            if (!S)
            {
                if (Styles.Num() >= 6) continue;
                S = &Styles.AddDefaulted_GetRef();
                S->Name = Name;
            }
            const float V = FMath::Clamp(FCString::Atof(*Value), .4f, 1.5f);
            Key = Key.TrimStartAndEnd().ToLower();
            if (Key == TEXT("run")) S->Run = V;
            else if (Key == TEXT("dash")) S->Dash = V;
            else if (Key == TEXT("look")) S->Look = V;
            else if (Key == TEXT("aim")) S->AimLook = V;
        }
        for (const FFBPlayStyle& S : Styles)
            UE_LOG(LogFirebird, Display, TEXT("FB_STYLE %s run=%.2f dash=%.2f look=%.2f aim=%.2f"), *S.Name, S.Run, S.Dash, S.Look, S.AimLook);
        return Styles;
    }
}

int32 FBPlayStyles::Num() { return FBPlayStylesImpl::All().Num(); }

const FFBPlayStyle& FBPlayStyles::Get(int32 Id)
{
    const TArray<FFBPlayStyle>& All = FBPlayStylesImpl::All();
    return All.IsValidIndex(Id) ? All[Id] : All[0];
}

FString FBPlayStyles::ConfigPath()
{
    return FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("FirebirdCoop"), TEXT("playstyles.ini"));
}
