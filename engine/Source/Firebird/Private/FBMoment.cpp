#include "FBMoment.h"
#include "FBLevelRegistry.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "FBAshgateWorld.h"
#include "FBBuriedStalker.h"
#include "FBHound.h"
#include "FBHudStyle.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformFileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace FBMoment
{
    struct FBookmark
    {
        const TCHAR* Name;
        const TCHAR* Map;
        FVector Pos;
        float Yaw;
        float Pitch;
        const TCHAR* Hour;   // "day", "night", or ""
        const TCHAR* Label;
        int32 WeaponKind;    // -1 = keep current
    };

    static const FBookmark Bookmarks[] = {
        { TEXT("market_hound"), TEXT("/Game/Firebird/Maps/L_TownDawn"), FVector(-11250, -180, 100), -12.f, -9.f, TEXT("dawn"), TEXT("FIRST TORCHES"), 0 },
        { TEXT("subway_dawn"),    TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(-880.f,   620.f, -1032.f), -32.f,  -4.f, TEXT("dawn"),  TEXT("CENTRAL STATION  •  DAWN SKYLIGHTS"),          -1 },
        { TEXT("subway_day"),     TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(-880.f,   620.f, -1032.f), -32.f,  -4.f, TEXT("day"),   TEXT("CENTRAL STATION  •  CHISELED MARBLE DAY"),     -1 },
        { TEXT("subway_dusk"),    TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(-880.f,   620.f, -1032.f), -32.f,  -4.f, TEXT("dusk"),  TEXT("CENTRAL STATION  •  DUSK CHANDELIERS"),        -1 },
        { TEXT("subway_night"),   TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(-880.f,   620.f, -1032.f), -32.f,  -4.f, TEXT("night"), TEXT("CENTRAL STATION  •  NIGHT CHANDELIERS"),       -1 },
        { TEXT("sunken_stairs"),  TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(   0.f, -1480.f, -1140.f), -90.f, -20.f, TEXT("night"), TEXT("STRATUM -2  •  THE SUNKEN VAULT STAIRS"),      -1 },
        { TEXT("sunken_gallery"), TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(   0.f, -2420.f, -1612.f), -90.f,  -5.f, TEXT("night"), TEXT("THE BURIED GALLERY  •  LISTEN CLOSELY"),        -1 },
        { TEXT("sunken_vault"),   TEXT("/Game/Firebird/Maps/L_TownSubwayDay"), FVector(   0.f, -3660.f, -1932.f), -90.f,  -3.f, TEXT("night"), TEXT("THE DEEP VAULT  •  RUN FOR THE STAIRS"),        -1 },
        { TEXT("twin_dawn"),      TEXT("/Game/Firebird/Maps/L_TownTwinDay"),   FVector(-520.f,  -560.f,   108.f),  34.f,  -2.f, TEXT("dawn"),  TEXT("TWIN YARDS  •  EAST DAWN & MIST"),              -1 },
        { TEXT("twin_day"),       TEXT("/Game/Firebird/Maps/L_TownTwinDay"),   FVector(-520.f,  -560.f,   108.f),  34.f,  -2.f, TEXT("day"),   TEXT("TWIN YARDS  •  CHISELED MARBLE COURTYARD"),    -1 },
        { TEXT("twin_dusk"),      TEXT("/Game/Firebird/Maps/L_TownTwinDay"),   FVector(-520.f,  -560.f,   108.f),  34.f,  -2.f, TEXT("dusk"),  TEXT("TWIN YARDS  •  WEST DUSK & RISING MOON"),       -1 },
        { TEXT("twin_night"),     TEXT("/Game/Firebird/Maps/L_TownTwinDay"),   FVector(-520.f,  -560.f,   108.f),  34.f,  -2.f, TEXT("night"), TEXT("TWIN YARDS  •  MOONLIT NIGHT & BARRICADE"),    -1 },
        { TEXT("canton_day"),     TEXT("/Game/Firebird/Maps/L_TownCantonDay"), FVector(-1180.f, -120.f,   108.f),   8.f,   0.f, TEXT("day"),   TEXT("CANTON LANTERN QUARTER  •  DAY"),               -1 },
        { TEXT("canton_night"),   TEXT("/Game/Firebird/Maps/L_TownCantonDay"), FVector(-1180.f, -120.f,   108.f),   8.f,   0.f, TEXT("night"), TEXT("CANTON LANTERN QUARTER  •  NIGHT"),             -1 },
        { TEXT("harbor_day"),     TEXT("/Game/Firebird/Maps/L_TownHarborDay"), FVector(-1240.f, -620.f,   108.f),  20.f,   5.f, TEXT("day"),   TEXT("HARBOR WHARF & DIRIGIBLE SPIRE  •  DAY"),       -1 },
        { TEXT("harbor_night"),   TEXT("/Game/Firebird/Maps/L_TownHarborDay"), FVector(-1240.f, -620.f,   108.f),  20.f,   5.f, TEXT("night"), TEXT("HARBOR WHARF & DIRIGIBLE SPIRE  •  NIGHT"),     -1 },
        { TEXT("barcelona_dawn"), TEXT("/Game/Firebird/Maps/L_BarcelonaPlaca"),FVector(-1460.f, -760.f,   118.f),  26.f,  -2.f, TEXT("dawn"),  TEXT("BARCELONA  •  PLAÇA REIAL DAWN"),               -1 },
        { TEXT("barcelona_day"),  TEXT("/Game/Firebird/Maps/L_BarcelonaPlaca"),FVector(-1460.f, -760.f,   118.f),  26.f,  -2.f, TEXT("day"),   TEXT("BARCELONA  •  PLAÇA REIAL 1888"),               -1 },
        { TEXT("barcelona_dusk"), TEXT("/Game/Firebird/Maps/L_BarcelonaPlaca"),FVector(-1460.f, -760.f,   118.f),  26.f,  -2.f, TEXT("dusk"),  TEXT("BARCELONA  •  PLAÇA REIAL DUSK"),               -1 },
        { TEXT("barcelona_night"),TEXT("/Game/Firebird/Maps/L_BarcelonaPlaca"),FVector(-1460.f, -760.f,   118.f),  26.f,  -2.f, TEXT("night"), TEXT("BARCELONA  •  PLAÇA REIAL NIGHT"),              -1 },
    };

    static const FBookmark* FindBookmark(const FString& Key)
    {
        const FString Clean = Key.TrimStartAndEnd().ToLower();
        for (const FBookmark& B : Bookmarks)
            if (Clean == B.Name) return &B;
        return nullptr;
    }

    FString LiveFilePath()
    {
        return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("live-moment.txt"));
    }

    FString PendingFilePath()
    {
        return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("pending-moment.txt"));
    }

    static bool ParseVec3(const FString& S, FVector& Out)
    {
        TArray<FString> Parts;
        S.ParseIntoArray(Parts, TEXT(","), true);
        if (Parts.Num() < 3) return false;
        Out.X = FCString::Atof(*Parts[0]);
        Out.Y = FCString::Atof(*Parts[1]);
        Out.Z = FCString::Atof(*Parts[2]);
        return true;
    }

    bool ApplySpec(AFirebirdCharacter* P, const FString& SpecText, bool bAllowOpenLevel)
    {
        if (!IsValid(P)) return false;
        UWorld* W = P->GetWorld();
        if (!W) return false;

        FString Raw = SpecText.TrimStartAndEnd();
        if (Raw.IsEmpty()) return false;

        FString MapPath;
        FVector Pos = P->GetActorLocation();
        bool bHasPos = false;
        float Yaw = P->GetControlRotation().Yaw;
        float Pitch = 0.f;
        FString Hour;
        FString Label;
        int32 WeaponKind = -1;

        // First check if the spec is a single bookmark name or starts with moment=<name>
        FString MomentName;
        if (!Raw.Contains(TEXT("=")))
        {
            MomentName = Raw;
        }
        else
        {
            FParse::Value(*Raw, TEXT("moment="), MomentName);
        }
        if (const FFBLevelMoment* LM = FBLevelRegistry::FindMoment(MomentName))
        {
            MapPath = LM->MapPath;
            Pos = LM->Pos;
            bHasPos = true;
            Yaw = LM->Yaw;
            Pitch = LM->Pitch;
            Hour = LM->Hour;
            Label = LM->Label;
            WeaponKind = LM->WeaponKind;
        }
        else if (const FBookmark* B = FindBookmark(MomentName))
        {
            MapPath = B->Map;
            Pos = B->Pos;
            bHasPos = true;
            Yaw = B->Yaw;
            Pitch = B->Pitch;
            Hour = B->Hour;
            Label = B->Label;
            WeaponKind = B->WeaponKind;
        }

        // Allow explicit field overrides (spot=x,y,z,yaw[,pitch] or pos=x,y,z yaw=... pitch=... map=... hour=... weapon=... label=...)
        FString Val;
        if (FParse::Value(*Raw, TEXT("map="), Val) && !Val.IsEmpty()) MapPath = Val;
        if (FParse::Value(*Raw, TEXT("spot="), Val) && !Val.IsEmpty())
        {
            TArray<FString> Parts;
            Val.ParseIntoArray(Parts, TEXT(","), true);
            if (Parts.Num() >= 3)
            {
                Pos = FVector(FCString::Atof(*Parts[0]), FCString::Atof(*Parts[1]), FCString::Atof(*Parts[2]));
                bHasPos = true;
                if (Parts.Num() >= 4) Yaw = FCString::Atof(*Parts[3]);
                if (Parts.Num() >= 5) Pitch = FCString::Atof(*Parts[4]);
            }
        }
        if (FParse::Value(*Raw, TEXT("pos="), Val) && ParseVec3(Val, Pos)) bHasPos = true;
        if (FParse::Value(*Raw, TEXT("yaw="), Val)) Yaw = FCString::Atof(*Val);
        if (FParse::Value(*Raw, TEXT("pitch="), Val)) Pitch = FCString::Atof(*Val);
        if (FParse::Value(*Raw, TEXT("hour="), Val) && !Val.IsEmpty()) Hour = Val.ToLower();
        if (FParse::Value(*Raw, TEXT("weapon="), Val)) WeaponKind = FCString::Atoi(*Val);
        if (FParse::Value(*Raw, TEXT("label="), Val) && !Val.IsEmpty()) Label = Val;

        // If a different map is requested, stage pending-moment.txt and travel seamlessly inside the same open window!
        if (bAllowOpenLevel && !MapPath.IsEmpty())
        {
            const FString ShortWant = FPackageName::GetShortName(MapPath);
            if (!W->GetMapName().Contains(ShortWant))
            {
                FFileHelper::SaveStringToFile(Raw, *PendingFilePath());
                UE_LOG(LogFirebird, Display, TEXT("FB_MOMENT traveling to %s for [%s]"), *MapPath, *Raw);
                UGameplayStatics::OpenLevel(W, FName(*MapPath));
                return true;
            }
        }

        // Apply exact Sky-Clock hour (dawn | day | dusk | night) live if requested
        if (!Hour.IsEmpty())
        {
            if (AFBAshgateWorld* Ash = AFBAshgateWorld::Get(W))
            {
                const FName WantHour(*Hour.ToLower());
                if (Ash->ActiveHour != WantHour)
                {
                    Ash->SetHour(WantHour, true);
                }
            }
        }

        // Reset any active Taken drag & restore full health/ammo so the playtest moment starts crisp
        P->VaultTakenT = 0.f;
        P->VaultRescueRemaining = 0.f;
        P->Health = P->MaxHealth;
        P->Sparks = FMath::Max(P->Sparks, 60);
        if (WeaponKind >= 0 && P->HasAuthority())
        {
            FFBHeld Dropped;
            P->GiveWeapon(uint8(WeaponKind), MomentName.Equals(TEXT("market_hound"), ESearchCase::IgnoreCase) ? 0 : 2, true, Dropped);
        }

        // Teleport to exact spot + look angle & pin Checkpoint right here for instant retries!
        if (bHasPos)
        {
            P->TeleportOwned(Pos, Yaw);
            P->Checkpoint = Pos;
            P->CheckpointYaw = Yaw;
            if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
            {
                PC->SetControlRotation(FRotator(FMath::Clamp(Pitch, -85.f, 85.f), Yaw, 0.f));
            }
        }

        if (MomentName.Equals(TEXT("market_hound"), ESearchCase::IgnoreCase) &&
            W->GetNetMode() == NM_Standalone && W->GetMapName().EndsWith(TEXT("L_TownDawn")))
        {
            // A replay replaces only the previous bookmark's hound.
            const FName Tag(TEXT("FBMarketHound"));
            for (TActorIterator<AFBHound> It(W); It; ++It)
                if (It->ActorHasTag(Tag)) It->Destroy();
            auto* Dog = W->SpawnActor<AFBHound>(FVector(-10850, -110, 67), FRotator(0, 105, 0));
            if (!Dog) return false;
            Dog->Tags.Add(Tag);
            Dog->WakeRange = 330.f;
        }

        // If warping to the Sunken Stairs, ensure the Stalker is waiting cleanly down in the deep shadows
        if (MomentName.ToLower() == TEXT("sunken_stairs"))
        {
            for (TActorIterator<AFBBuriedStalker> It(W); It; ++It)
            {
                It->Alertness = 0.f;
                It->StalkerPhase = EFBStalkerPhase::Lurking;
                It->SetActorLocation(It->HomeAnchor, false, nullptr, ETeleportType::TeleportPhysics);
            }
        }

        if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
        {
            if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
            {
                const FString Banner = Label.IsEmpty() ? FString::Printf(TEXT("MOMENT  •  %s"), *Raw.ToUpper()) : Label;
                Hud->Say(Banner, 4.2f, FBUI::Gold);
            }
        }
        UE_LOG(LogFirebird, Display, TEXT("FB_MOMENT applied [%s] at (%.0f,%.0f,%.0f) yaw=%.0f pitch=%.0f hour=%s"),
            *Raw, Pos.X, Pos.Y, Pos.Z, Yaw, Pitch, *Hour);
        return true;
    }

    static TWeakObjectPtr<UWorld> GInitWorld;
    static float GStartupDelay = 0.f;
    static bool GStartupDone = false;
    static float GPollTimer = 0.f;

    void Tick(AFirebirdCharacter* P, float Dt)
    {
        if (!IsValid(P) || !P->IsLocallyControlled()) return;
        if (FParse::Param(FCommandLine::Get(), TEXT("FBAuto"))) return;

        UWorld* W = P->GetWorld();
        if (!W) return;
        if (GInitWorld.Get() != W)
        {
            GInitWorld = W;
            GStartupDelay = 0.35f;
            GStartupDone = false;
            GPollTimer = 0.f;
        }

        // 1. One-shot startup moment from pending-moment.txt (cross-map handoff) or command-line -FBMoment= / -FBSpot=
        if (!GStartupDone)
        {
            GStartupDelay -= Dt;
            if (GStartupDelay <= 0.f)
            {
                GStartupDone = true;
                const FString PendPath = PendingFilePath();
                FString Spec;
                if (FPaths::FileExists(PendPath) && FFileHelper::LoadFileToString(Spec, *PendPath))
                {
                    IFileManager::Get().Delete(*PendPath);
                    ApplySpec(P, Spec, false);
                    return;
                }
                const TCHAR* Cmd = FCommandLine::Get();
                FString CliMoment, CliSpot, CliHour, CliLabel;
                const bool bHasM = FParse::Value(Cmd, TEXT("FBMoment="), CliMoment) && !CliMoment.IsEmpty();
                const bool bHasS = FParse::Value(Cmd, TEXT("FBSpot="), CliSpot) && !CliSpot.IsEmpty();
                if (bHasM || bHasS)
                {
                    FString Combined;
                    if (bHasM) Combined += FString::Printf(TEXT("moment=%s "), *CliMoment);
                    if (bHasS) Combined += FString::Printf(TEXT("spot=%s "), *CliSpot);
                    if (FParse::Value(Cmd, TEXT("FBHour="), CliHour) && !CliHour.IsEmpty())
                        Combined += FString::Printf(TEXT("hour=%s "), *CliHour);
                    if (FParse::Value(Cmd, TEXT("FBLabel="), CliLabel) && !CliLabel.IsEmpty())
                        Combined += FString::Printf(TEXT("label=\"%s\" "), *CliLabel);
                    ApplySpec(P, Combined, false);
                }
            }
            return;
        }

        // 2. Live Hot-Warp poller: checks engine/Saved/live-moment.txt every 0.30 s while the game stays open!
        GPollTimer += Dt;
        if (GPollTimer < 0.30f) return;
        GPollTimer = 0.f;
        const FString LivePath = LiveFilePath();
        if (!FPaths::FileExists(LivePath)) return;
        FString LiveSpec;
        if (FFileHelper::LoadFileToString(LiveSpec, *LivePath))
        {
            IFileManager::Get().Delete(*LivePath);
            ApplySpec(P, LiveSpec, true);
        }
    }

    // In-game console shortcut: `fb.moment sunken_stairs` / `fb.moment twin_night`
    static FAutoConsoleCommandWithWorldAndArgs CmdMoment(
        TEXT("fb.moment"),
        TEXT("Warp instantly to a named playtest moment (subway_day, subway_night, sunken_stairs, sunken_gallery, sunken_vault, twin_day, twin_night, canton_day, canton_night, harbor_day, harbor_night)."),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
        {
            if (!W || Args.IsEmpty()) return;
            if (APlayerController* PC = W->GetFirstPlayerController())
                if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(PC->GetPawn()))
                    ApplySpec(P, FString::Join(Args, TEXT(" ")), true);
        }));
}
