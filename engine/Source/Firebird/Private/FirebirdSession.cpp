#include "FirebirdSession.h"
#include "FBPlayStyles.h"
#include "EngineUtils.h"
#include "FBParty.h"
#include "FBPlay.h"
#include "FBRivet.h"
#include "FBHeroes.h"
#include "FBContract.h"
#include "FBWorldDrama.h"
#include "FirebirdCharacter.h"
#include "IPAddress.h"
#include "Engine/NetDriver.h"
#include "FBHall.h"
#include "FBLevelRegistry.h"
#include "FBDeckRules.h"
#include "Firebird.h"
#include "FirebirdArcadeLan.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "GameFramework/GameUserSettings.h"
#include "AudioDevice.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"
#include "Misc/Guid.h"

const TCHAR* UFirebirdSession::GameId = TEXT("firebird-coop");

UFirebirdSession* UFirebirdSession::Get(const UObject* WorldContext)
{
    const UWorld* W = WorldContext ? WorldContext->GetWorld() : nullptr;
    const UGameInstance* GI = W ? W->GetGameInstance() : nullptr;
    return GI ? GI->GetSubsystem<UFirebirdSession>() : nullptr;
}

UFirebirdArcadeLan* UFirebirdSession::Lan() const
{
    return GetGameInstance() ? GetGameInstance()->GetSubsystem<UFirebirdArcadeLan>() : nullptr;
}

static FString SettingsPath()
{
    return FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("FirebirdCoop"), TEXT("settings.ini"));
}

void UFirebirdSession::SaveSettings() const
{
    if (!bPersist) return;
    FFileHelper::SaveStringToFile(FString::Printf(TEXT("mouse_sensitivity=%.1f\r\ninvert_look=%d\r\nvolume=%d\r\nfullscreen=%d\r\nrender_scale=%d\r\nhero=%d\r\nplay_style=%d\r\n"),
        MouseSensitivity, bInvertLook ? 1 : 0, Volume, bFullscreen ? 1 : 0, RenderScale, HeroIndex, PlayStyle), *SettingsPath());
}

void UFirebirdSession::SetHero(int32 To)
{
    HeroIndex = FBHeroes::ClampIndex(To);
    SaveSettings();
    if (UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr)
        if (APlayerController* PC = W->GetFirstPlayerController())
            if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(PC->GetPawn()))
            {
                P->HeroIndex = uint8(HeroIndex);
                P->ApplyHeroTraits(false);
                if (!P->HasAuthority()) P->Server_SetHero(uint8(HeroIndex));
            }
}

void UFirebirdSession::SetPlayStyle(int32 To)
{
    PlayStyle = (To % FBPlayStyles::Num() + FBPlayStyles::Num()) % FBPlayStyles::Num();
    SaveSettings();
    // the host's style is the match's: give it to everyone now. A guest's choice changes only their own aim.
    if (UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr)
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
            if (It->HasAuthority()) It->SetPlayStyle(PlayStyle);
}

void UFirebirdSession::ApplyRenderScale() const
{
    if (IConsoleVariable* Scale = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
        Scale->Set(float(RenderScale), ECVF_SetByGameOverride);
}

void UFirebirdSession::AdjustSensitivity(int32 Steps)
{
    const float Next = FMath::Clamp(FMath::RoundToFloat((MouseSensitivity + Steps * SensitivityStep) * 10.f) / 10.f, SensitivityMin, SensitivityMax);
    if (FMath::IsNearlyEqual(Next, MouseSensitivity)) return;
    MouseSensitivity = Next;
    SaveSettings();
}

void UFirebirdSession::SetVolume(int32 To)
{
    Volume = FMath::Clamp(To, 0, 10);
    ApplyVolume();
    SaveSettings();
}

void UFirebirdSession::ApplyVolume()
{
    // the audio device's own level (the app's focus multiplier is the engine's to set every frame)
    if (UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr)
        if (FAudioDeviceHandle Device = W->GetAudioDevice())
            Device->SetTransientPrimaryVolume(Volume / 10.f);
}

void UFirebirdSession::SetFullscreen(bool bOn)
{
    bFullscreen = bOn;
    bDisplayApplied = true;
    if (UGameUserSettings* GS = GEngine ? GEngine->GetGameUserSettings() : nullptr)
    {
        GS->SetFullscreenMode(bOn ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
        GS->SetScreenResolution(bOn ? GS->GetDesktopResolution() : FIntPoint(1600, 900));
        GS->ApplyResolutionSettings(false);
    }
    SaveSettings();
}

// ---- the menus ------------------------------------------------------------------------------

void UFirebirdSession::Go(EFirebirdScreen To)
{
    if (To == Screen) return;
    Remembered[(int32)Screen] = SelectedItem;
    Screen = To;
    // a question always starts on the safe answer; the other screens come back to where you were
    SelectedItem = (To == EFirebirdScreen::Quit || To == EFirebirdScreen::Leave) ? 0 : Remembered[(int32)To];
}

void UFirebirdSession::Back()
{
    switch (Screen)
    {
    case EFirebirdScreen::Main: Go(EFirebirdScreen::Quit); break;   // Esc never quits without asking
    case EFirebirdScreen::PickPlace: Go(bFamilyShortcut ? EFirebirdScreen::Main : EFirebirdScreen::PickMode); break;
    case EFirebirdScreen::PickPlayers: Go(EFirebirdScreen::PickPlace); break;
    case EFirebirdScreen::Multiplayer: Go(BrowserParent); break;
    case EFirebirdScreen::Town: Go(TownParent); break;
    case EFirebirdScreen::Duel:
    case EFirebirdScreen::Foundry:
    case EFirebirdScreen::Rival: Go(EFirebirdScreen::QuickPlay); break;
    case EFirebirdScreen::Pause: ClosePause(); break;
    case EFirebirdScreen::Leave: Go(EFirebirdScreen::Pause); break;
    case EFirebirdScreen::DuelAI: Go(EFirebirdScreen::Duel); break;
    case EFirebirdScreen::Contracts: Go(EFirebirdScreen::Town); break;
    case EFirebirdScreen::Characters: Go(CharacterParent); break;
    case EFirebirdScreen::HostSetup:
    case EFirebirdScreen::EnterCode:
        Status.Reset();
        InviteCode.Reset();
        bPrivate = false;
        Go(RoomParent);
        break;
    default: Go(bPaused ? EFirebirdScreen::Pause : EFirebirdScreen::Main); break;
    }
}

float UFirebirdSession::WorldSpeed() const
{
    const UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
    // alone, pausing stops the world; in a network game the others keep playing, so it keeps running
    return (bPaused && W && W->GetNetMode() == NM_Standalone) ? 0.0001f : 1.f;
}

void UFirebirdSession::ApplyWorldSpeed()
{
    if (UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr)
        UGameplayStatics::SetGlobalTimeDilation(W, WorldSpeed());
}

void UFirebirdSession::OpenPause()
{
    if (InMenu() || bPaused) return;
    bPaused = true;
    Remembered[(int32)EFirebirdScreen::Pause] = 0;
    Screen = EFirebirdScreen::Count;   // so Go() sees a change
    Go(EFirebirdScreen::Pause);
    ApplyWorldSpeed();
}

void UFirebirdSession::ClosePause()
{
    if (!bPaused) return;
    bPaused = false;
    Screen = EFirebirdScreen::Main;
    SelectedItem = 0;
    ApplyWorldSpeed();
}

void UFirebirdSession::TypeRoomChar(TCHAR Ch)
{
    if (!EditingRoom()) return;
    const bool Code = Screen == EFirebirdScreen::EnterCode;
    FString& Text = Code ? InviteCode : RoomName;
    Status.Reset();
    if (Ch == 8)
    {
        if (!Text.IsEmpty()) Text.LeftChopInline(1);
        return;
    }
    if (Code)
    {
        if (Text.Len() < 8 && FChar::IsHexDigit(Ch)) Text.AppendChar(FChar::ToUpper(Ch));
    }
    else if (Text.Len() < 16 && (FChar::IsAlnum(Ch) || Ch == '-' || Ch == '_' ||
        (Ch == ' ' && !Text.IsEmpty() && !Text.EndsWith(TEXT(" "))))) Text.AppendChar(Ch);
}

FString UFirebirdSession::HostDetails() const
{
    if (Mode != EFirebirdSessionMode::Hosting || RoomName.IsEmpty()) return FString();
    return RoomName + (bPrivate ? TEXT("    /    PRIVATE    /    CODE  ") + InviteCode : FString(TEXT("    /    PUBLIC")));
}

// The golden town is one town at different hours: which map an action such as "town_day" means.
static const TCHAR* FBTownMap(const FString& Action, const TCHAR* Prefix)
{
    static const TCHAR* Maps[][2] = {
        { TEXT("march"), TEXT("/Game/Firebird/Maps/L_TownRoad") },  { TEXT("dawn"), TEXT("/Game/Firebird/Maps/L_TownDawn") },
        { TEXT("day"), TEXT("/Game/Firebird/Maps/L_Town") },        { TEXT("dusk"), TEXT("/Game/Firebird/Maps/L_TownDusk") },
        { TEXT("fire"), TEXT("/Game/Firebird/Maps/L_TownFire") },   { TEXT("ash"), TEXT("/Game/Firebird/Maps/L_TownAsh") },
        { TEXT("vault"), TEXT("/Game/Firebird/Maps/L_TownVault") }, { TEXT("giants"), TEXT("/Game/Firebird/Maps/L_Town") },
        { TEXT("twin_day"), TEXT("/Game/Firebird/Maps/L_TownTwinDay") },
        { TEXT("twin_night"), TEXT("/Game/Firebird/Maps/L_TownTwinNight") },
        { TEXT("subway_day"), TEXT("/Game/Firebird/Maps/L_TownSubwayDay") },
        { TEXT("subway_night"), TEXT("/Game/Firebird/Maps/L_TownSubwayNight") },
        { TEXT("canton_day"), TEXT("/Game/Firebird/Maps/L_TownCantonDay") },
        { TEXT("canton_night"), TEXT("/Game/Firebird/Maps/L_TownCantonNight") },
        { TEXT("harbor_day"), TEXT("/Game/Firebird/Maps/L_TownHarborDay") },
        { TEXT("harbor_night"), TEXT("/Game/Firebird/Maps/L_TownHarborNight") },
        { TEXT("barcelona"), TEXT("/Game/Firebird/Maps/L_BarcelonaPlaca") },
        { TEXT("skylark"), TEXT("/Game/Firebird/Maps/L_Skylark") } };
    for (const auto& M : Maps) if (Action == FString(Prefix) + M[0]) return M[1];
    return FBLevelRegistry::ResolveActionMap(Action, Prefix);
}

const TCHAR* UFirebirdSession::TownModeName(int32 ModeIdx)
{
    static const TCHAR* Names[] = {
        TEXT("AUTO (MAP DEFAULT)"),
        TEXT("SIEGE CO-OP"),
        TEXT("FREE PATROL (WORLD SIM)"),
        TEXT("DUEL (1V1)"),
        TEXT("FREE FOR ALL (4P)"),
        TEXT("SPARK RUSH"),
        TEXT("ZOMBIES (5 SWARMS)")
    };
    return Names[FMath::Clamp(ModeIdx, 0, (int32)UE_ARRAY_COUNT(Names) - 1)];
}

const TCHAR* UFirebirdSession::AISkillName(int32 SkillIdx)
{
    static const TCHAR* Names[] = { TEXT("OFF"), TEXT("ROOKIE"), TEXT("RUNNER"), TEXT("VETERAN"), TEXT("CHAMPION") };
    return Names[FMath::Clamp(SkillIdx, 0, (int32)UE_ARRAY_COUNT(Names) - 1)];
}

static EFirebirdActivity FBResolveTownActivity(int32 TownMode, const FString& Action, bool bDefaultDuel)
{
    if (Action == TEXT("town_march") || Action == TEXT("host_town_march")) return EFirebirdActivity::March;
    if (Action == TEXT("town_giants") || Action == TEXT("host_town_giants")) return EFirebirdActivity::Giants;
    for (const auto& Row : FBTogether::Entries) if (TownMode == Row.Rule) return Row.Activity;
    switch (TownMode)
    {
    case 1: return EFirebirdActivity::Siege;
    case 2: return EFirebirdActivity::Patrol;
    case 3: return EFirebirdActivity::Duel;
    case 4: return EFirebirdActivity::Arena;
    case 5: return EFirebirdActivity::Rush;
    case 6: return EFirebirdActivity::Horde;
    default: return bDefaultDuel ? EFirebirdActivity::Duel : EFirebirdActivity::Siege;
    }
}

void UFirebirdSession::Activate(FName Action, const FString& Room, int32 Dir)
{
    static const FName Play("play"), Multiplayer("multiplayer"), Settings("settings"), Controls("controls"), Quit("quit"), QuitYes("quit_yes"),
        HostIt("host"), JoinIt("join"), BackIt("back"), Resume("resume"), Leave("leave"), LeaveYes("leave_yes"),
        Sens("sens"), Invert("invert"), Vol("volume"), Display("display");
    if (Action == Sens) { if (Dir != 0) AdjustSensitivity(Dir); }
    else if (Action == Vol) { if (Dir != 0) SetVolume(Volume + Dir); }
    else if (Action == Invert) { bInvertLook = !bInvertLook; SaveSettings(); }
    else if (Action == Display) SetFullscreen(!bFullscreen);
    else if (Action == "quality")
    {
        RenderScale = Dir < 0 ? (RenderScale == 67 ? 100 : RenderScale == 83 ? 67 : 83)
                              : (RenderScale == 100 ? 67 : RenderScale == 83 ? 100 : 83);
        ApplyRenderScale();
        SaveSettings();
    }
    else if (Action == "privacy") bPrivate = !bPrivate;
    else if (Action == "room_name")
    {
        if (Dir || bUsingPad)
        {
            static const TCHAR* Names[] = { TEXT("Ashgate Crew"), TEXT("Sky Riders"), TEXT("Ember Squad"), TEXT("Night Owls") };
            const int32 Count = UE_ARRAY_COUNT(Names);
            SuggestedName = (SuggestedName + Count + (Dir < 0 ? -1 : 1)) % Count;
            RoomName = Names[SuggestedName];
            Status.Reset();
        }
        else if (!RoomName.TrimStartAndEnd().IsEmpty()) SelectedItem = 1;
    }
    else if (Action == "invite")
    {
        if (Dir) PadChar = (PadChar + 16 + Dir) % 16;
        else if (bUsingPad && InviteCode.Len() < 8) TypeRoomChar(CodeChars[PadChar]);
        if (InviteCode.Len() == 8) SelectedItem = 1;
    }
    else if (Action == "characters")
    {
        CharacterParent = Screen;
        Go(EFirebirdScreen::Characters);
        SelectedItem = FBHeroes::ClampIndex(HeroIndex);
    }
    else if (Action == "play_style")
    {
        SetPlayStyle(PlayStyle + (Dir < 0 ? -1 : 1));
    }
    else if (Action == "hero_cycle")
    {
        SetHero((HeroIndex + FBHeroes::Count + (Dir < 0 ? -1 : 1)) % FBHeroes::Count);
    }
    else if (Action == "party_format")
    {
        PartyFormat = (PartyFormat + FBParty::Formats + (Dir < 0 ? -1 : 1)) % FBParty::Formats;
    }
    else if (Action == "party_first" || Action == "party_second" || Action == "party_third")
    {
        const int32 Shift = Action == "party_first" ? 0 : Action == "party_second" ? 4 : 8;
        const int32 Key = ((PartyOrder >> Shift) + (Dir < 0 ? 15 : 1)) & 15;
        PartyOrder = (PartyOrder & ~(15 << Shift)) | (Key << Shift);
    }
    else if (Action == "town_mode")
    {
        TownMode = (TownMode + 7 + (Dir < 0 ? -1 : 1)) % 7;
    }
    else if (Action == "rivet")
    {
        if (Dir)
            RivetPick = (RivetPick + FBRivet::Count + (Dir < 0 ? -1 : 1)) % FBRivet::Count;
        else
        {
            RivetOpponent = RivetPick;
            TGuardValue<int32> Duel(TownMode, 3);
            TGuardValue<int32> Champion(TownAISkill, 4);
            Activate(TEXT("town_twin_day"));
        }
    }
    else if (Action == "town_ai")
    {
        TownAISkill = 1 + ((TownAISkill - 1 + 4 + (Dir < 0 ? -1 : 1)) % 4);
    }
    else if (Action == "town_who")
    {
        bTownFriends = !bTownFriends;
    }
    else if (Action.ToString().StartsWith(TEXT("hero_")))
    {
        SetHero(FCString::Atoi(*Action.ToString().Mid(5)));
    }
    else if (Dir != 0) return;
    else if (Action == "family")
    {
        bFamilyShortcut = true;
        Go(EFirebirdScreen::PickPlace);
        PlayModeIndex = PlayPlaceIndex = SelectedItem = 0;
    }
    else if (Action == "pick_game")
    {
        bFamilyShortcut = false;
        Go(EFirebirdScreen::PickMode);
        if (!FBPlay::Modes().IsValidIndex(SelectedItem)) SelectedItem = PlayModeIndex;
    }
    else if (Action == "pick_mode" && FBPlay::Modes().IsValidIndex(SelectedItem))
    {
        const bool Changed = PlayModeIndex != SelectedItem;
        PlayModeIndex = SelectedItem;
        Go(EFirebirdScreen::PickPlace);
        if (Changed) SelectedItem = PlayPlaceIndex = 0;
        else if (!FBPlay::Modes()[PlayModeIndex].Places.IsValidIndex(SelectedItem)) SelectedItem = PlayPlaceIndex;
    }
    else if (Action == "pick_place" && FBPlay::Modes()[PlayModeIndex].Places.IsValidIndex(SelectedItem))
    {
        PlayPlaceIndex = SelectedItem;
        Go(EFirebirdScreen::PickPlayers);
        SelectedItem = 0;
    }
    else if (Action == "pick_local" || Action == "pick_host")
    {
        const FBPlay::FPlace& Pick = FBPlay::Modes()[PlayModeIndex].Places[PlayPlaceIndex];
        if (Action == "pick_local" && !Pick.Local[0]) return;
        // Resolve through the normal host / solo path without changing Custom Game's rules.
        TGuardValue<int32> Rules(TownMode, Pick.Rules);
        Activate(FName(Action == "pick_local" ? Pick.Local : Pick.Host));
    }
    else if (Action == Play) PlayAlone();
    else if (Action == "foundry") Go(EFirebirdScreen::Foundry);
    else if (Action == "solo_row")
    {
        Activity = EFirebirdActivity::Patrol;
        Mode = EFirebirdSessionMode::Solo;
        bSoloHall = false;
        RivalSkill = 0;
        Status.Reset();
        UGameplayStatics::OpenLevel(GetGameInstance(), TEXT("/Game/Firebird/Maps/L_TownRow"));
    }
    else if (Action == "solo_furnace" || Action == "solo_horde" || Action == "solo_defense")
    {
        Activity = Action == "solo_defense" ? EFirebirdActivity::Defense :
            Action == "solo_furnace" ? EFirebirdActivity::Furnace : EFirebirdActivity::Horde;
        Mode = EFirebirdSessionMode::Solo;
        bSoloHall = true;
        RivalSkill = 0;
        Status.Reset();
        UGameplayStatics::OpenLevel(GetGameInstance(), TEXT("/Game/Firebird/Maps/L_Furnace"));
    }
    else if (Action == "quick_play") Go(EFirebirdScreen::QuickPlay);
    else if (Action == "town") { TownParent = Screen; Go(EFirebirdScreen::Town); }
    else if (Action == "contracts") { FBWorldDrama::EnsureLoaded(); Go(EFirebirdScreen::Contracts); }
    else if (Action == "roll_shift") { ++FBWorldDrama::State().ShiftNumber; FBWorldDrama::RollNextShift(0); }
    else if (Action == "town_lan") { TownParent = Screen; bTownFriends = true; Go(EFirebirdScreen::Town); }
    else if (Action.ToString().StartsWith(TEXT("contract_")))
    {
        const int32 Idx = FBContracts::FindById(Action.ToString().Mid(9));
        if (Idx != INDEX_NONE)
        {
            ContractIndex = Idx;
            Activity = EFirebirdActivity::Contract;
            Mode = EFirebirdSessionMode::Solo;
            bSoloHall = true;
            RivalSkill = 0;
            Status.Reset();
            UGameplayStatics::OpenLevel(GetGameInstance(), FBContracts::Get(Idx).Map);
        }
    }
    else if (Action.ToString().StartsWith(TEXT("host_contract_")))
    {
        const int32 Idx = FBContracts::FindById(Action.ToString().Mid(14));
        if (Idx != INDEX_NONE)
        {
            ContractIndex = Idx;
            Place = FBContracts::Get(Idx).Map;
            PendingActivity = EFirebirdActivity::Contract;
            RoomParent = Screen;
            Go(EFirebirdScreen::HostSetup);
            SelectedItem = 0;
            SuggestedName = -1;
            RoomName.Reset();
            InviteCode.Reset();
            Status.Reset();
            bPrivate = false;
        }
    }
    else if (const TCHAR* Map = FBTownMap(Action.ToString(), TEXT("town_")))
    {
        bool bManifestDuel = false;
        FBLevelRegistry::ResolveActionMap(Action.ToString(), TEXT("town_"), &bManifestDuel);
        const bool bDuelMap = bManifestDuel || Action == "town_twin_day" || Action == "town_twin_night" || Action == "town_subway_day" || Action == "town_subway_night" || Action == "town_canton_day" || Action == "town_canton_night" || Action == "town_harbor_day" || Action == "town_harbor_night" || Action == "town_barcelona" || Action == "town_skylark";
        Activity = FBResolveTownActivity(TownMode, Action.ToString(), bDuelMap);
        Mode = EFirebirdSessionMode::Solo;
        bSoloHall = true;
        const bool bNeedsAI = Activity == EFirebirdActivity::Flags || Activity == EFirebirdActivity::Duel || Activity == EFirebirdActivity::Arena || Activity == EFirebirdActivity::Rush;
        RivalSkill = bNeedsAI ? FMath::Clamp(TownAISkill, 1, 4) : 0;
        Status.Reset();
        UGameplayStatics::OpenLevel(GetGameInstance(), Map);
    }
    else if (Action == "duel") Go(EFirebirdScreen::Duel);
    else if (Action == "duel_ai") Go(EFirebirdScreen::DuelAI);
    else if (Action == "rival") Go(EFirebirdScreen::Rival);
    else if (Action == "rookie") PlayAlone(1);
    else if (Action == "runner") PlayAlone(2);
    else if (Action == "veteran") PlayAlone(3);
    else if (Action == "champion") PlayAlone(4);
    else if (Action == Multiplayer)
    {
        BrowserParent = Screen;
        RoomParent = EFirebirdScreen::Multiplayer;
        Go(EFirebirdScreen::Multiplayer);
        SelectedItem = 0;
        Status.Empty();
    }
    else if (Action == Settings) Go(EFirebirdScreen::Settings);
    else if (Action == Controls) Go(EFirebirdScreen::Controls);
    else if (Action == Quit) Go(EFirebirdScreen::Quit);
    else if (Action == QuitYes)
    {
        UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
        if (W) UKismetSystemLibrary::QuitGame(W, GetGameInstance()->GetFirstLocalPlayerController(), EQuitPreference::Quit, false);
    }
    else if (Action == HostIt || Action == "rush" || Action == "host_course" || Action == "host_duel" || Action == "furnace" || Action == "horde" || Action == "defense" || Action == "arena" || Action == "giants" || FBTownMap(Action.ToString(), TEXT("host_town_")))
    {
        const TCHAR* Hosted = FBTownMap(Action.ToString(), TEXT("host_town_"));
        bool bManifestHostDuel = false;
        FBLevelRegistry::ResolveActionMap(Action.ToString(), TEXT("host_town_"), &bManifestHostDuel);
        Place = Hosted ? Hosted : Action == "giants" ? TEXT("/Game/Firebird/Maps/L_Town") : TEXT("");
        const bool bDefaultHostDuel = bManifestHostDuel || Action == "host_duel" || Action == "host_town_twin_day" || Action == "host_town_twin_night" || Action == "host_town_subway_day" || Action == "host_town_subway_night" || Action == "host_town_canton_day" || Action == "host_town_canton_night" || Action == "host_town_harbor_day" || Action == "host_town_harbor_night" || Action == "host_town_barcelona" || Action == "host_town_skylark";
        PendingActivity = Hosted ? FBResolveTownActivity(TownMode, Action.ToString(), bDefaultHostDuel)
            : (Action == "giants") ? EFirebirdActivity::Giants
            : Action == "furnace" ? EFirebirdActivity::Furnace
            : Action == "defense" ? EFirebirdActivity::Defense
            : Action == "horde" ? EFirebirdActivity::Horde
            : Action == "arena" ? EFirebirdActivity::Arena
            : Action == "host_duel" ? EFirebirdActivity::Duel
            : Action == HostIt ? EFirebirdActivity::Siege
            : Action == "rush" ? EFirebirdActivity::Rush
            : EFirebirdActivity::Course;
        RoomParent = Screen;
        Go(EFirebirdScreen::HostSetup);
        SelectedItem = 0;
        SuggestedName = -1;
        RoomName.Reset();
        InviteCode.Reset();
        Status.Reset();
        bPrivate = false;
    }
    else if (Action == "start_room" && Screen == EFirebirdScreen::HostSetup)
    {
        RoomName.TrimStartAndEndInline();
        if (RoomName.IsEmpty()) { SelectedItem = 0; Status = TEXT("Give your game a name first."); return; }
        if (bPrivate) InviteCode = FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8).ToUpper();
        Host(PendingActivity);
    }
    else if (Action == "enter_code")
    {
        Go(EFirebirdScreen::EnterCode);
        SelectedItem = PadChar = 0;
        InviteCode.Reset();
        Status.Reset();
    }
    else if (Action == "join_code" && Screen == EFirebirdScreen::EnterCode)
    {
        if (InviteCode.Len() != 8) { SelectedItem = 0; Status = TEXT("Enter all eight characters."); return; }
        Join(UFirebirdArcadeLan::InviteKey(InviteCode, false), true);
    }
    else if (Action == "course")
    {
        Mode = EFirebirdSessionMode::Solo;
        Activity = EFirebirdActivity::Course;
        UGameplayStatics::OpenLevel(GetGameInstance(), TEXT("/Engine/Maps/Entry"));
    }
    else if (Action == JoinIt)
    {
        for (const auto& Candidate : Rooms())
            if (Candidate.Room == Room)
            {
                if (!Candidate.bSameBuild) Status = Candidate.BuildMessage;
                else if (Candidate.Players >= Candidate.MaxPlayers) Status = UFirebirdArcadeLan::MSG_FULL;
                else Join(Room);
                return;
            }
        Status = TEXT("THAT ROOM CLOSED. PICK AN OPEN GAME.");
    }
    else if (Action == BackIt) Back();
    else if (Action == Resume) ClosePause();
    else if (Action == "deck_invite" || Action == "deck_accept" || Action == "deck_stop" || Action == "deck_bot")
    {
        auto* Hall = AFBHall::Get(GetWorld());
        auto* PC = GetWorld()->GetFirstPlayerController();
        auto* Player = PC ? Cast<AFirebirdCharacter>(PC->GetPawn()) : nullptr;
        if (Hall && Player && bPaused && Screen == EFirebirdScreen::Pause)
        {
            const uint8 Request = Action == "deck_invite" ? FBDeck::Invite : Action == "deck_accept" ? FBDeck::Accept :
                                  Action == "deck_bot" ? FBDeck::Practice : FBDeck::Stop;
            Player->Server_DeckAction(Request, Hall->DeckSerial);
            ClosePause();
        }
    }
    else if (Action == Leave) Go(EFirebirdScreen::Leave);
    else if (Action == LeaveYes) BackToMenu(FString());
}

// fb.MouseSensitivity <0.2..3.0>: set it from the console or -ExecCmds (the same path as the menu and [ ])
static FAutoConsoleCommandWithWorldAndArgs GSensitivityCmd(TEXT("fb.MouseSensitivity"), TEXT("Set the mouse sensitivity (0.2 to 3.0) and save it."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        UFirebirdSession* Session = UFirebirdSession::Get(World);
        if (!Session) return;
        if (Args.Num() > 0)
            Session->AdjustSensitivity(FMath::RoundToInt((FCString::Atof(*Args[0]) - Session->MouseSensitivity) / UFirebirdSession::SensitivityStep));
        UE_LOG(LogTemp, Display, TEXT("FB_SENSITIVITY %s"), *Session->SensitivityText());
    }));

// fb.ControllerHints <0|1>: show the controller's buttons (or the keyboard's) on the menu and controls card
static FAutoConsoleCommandWithWorldAndArgs GPadHintsCmd(TEXT("fb.ControllerHints"), TEXT("Show controller (1) or keyboard (0) hints."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        if (UFirebirdSession* Session = UFirebirdSession::Get(World)) Session->bUsingPad = Args.Num() == 0 || FCString::Atoi(*Args[0]) != 0;
    }));

void UFirebirdSession::Initialize(FSubsystemCollectionBase& Collection)
{
    Collection.InitializeDependency(UFirebirdArcadeLan::StaticClass());
    Super::Initialize(Collection);

    // the player's own settings, kept outside the game folder; a test run reads them but never writes
    bPersist = !FParse::Param(FCommandLine::Get(), TEXT("FBAuto"));
    FString Saved;
    if (FFileHelper::LoadFileToString(Saved, *SettingsPath()))
    {
        FString Value;
        int32 Number = 0;
        if (FParse::Value(*Saved, TEXT("mouse_sensitivity="), Value))
            MouseSensitivity = FMath::Clamp(FCString::Atof(*Value), SensitivityMin, SensitivityMax);
        if (FParse::Value(*Saved, TEXT("invert_look="), Number)) bInvertLook = Number != 0;
        if (FParse::Value(*Saved, TEXT("volume="), Number)) Volume = FMath::Clamp(Number, 0, 10);
        if (FParse::Value(*Saved, TEXT("fullscreen="), Number)) bFullscreen = Number != 0;
        if (FParse::Value(*Saved, TEXT("render_scale="), Number) && (Number == 67 || Number == 83)) RenderScale = Number;
        if (FParse::Value(*Saved, TEXT("hero="), Number)) HeroIndex = FBHeroes::ClampIndex(Number);
        // tests always play the locked game unless they ask for a style, so a saved preference cannot fail them
        if (bPersist && FParse::Value(*Saved, TEXT("play_style="), Number)) PlayStyle = FMath::Clamp(Number, 0, FBPlayStyles::Num() - 1);
    }
    { int32 Forced = 0; if (FParse::Value(FCommandLine::Get(), TEXT("FBStyle="), Forced)) PlayStyle = FMath::Clamp(Forced, 0, FBPlayStyles::Num() - 1); }
    // tests: -FBHero=N plays hero N this run only (never saved), e.g. the movement-lock feel run per hero
    { int32 Forced = 0; if (FParse::Value(FCommandLine::Get(), TEXT("FBHero="), Forced)) HeroIndex = FBHeroes::ClampIndex(Forced); }

    // which copy this is: the same string on two computers exactly when the copy is the same
    int64 Order = 0;
    BuildId = UFirebirdArcadeLan::ComputeBuildId(&Order);
    if (UFirebirdArcadeLan* L = Lan()) L->Configure(GameId, BuildId, Order, FPlatformProcess::ComputerName());

    // started for a test, or straight into a hosted or joined game from the command line: no menu
    const FString Cmd = FCommandLine::Get();
    FString ContractOpt;
    if (FParse::Value(*Cmd, TEXT("FBContract="), ContractOpt))
    {
        const int32 Idx = FBContracts::FindById(ContractOpt);
        if (Idx != INDEX_NONE)
        {
            ContractIndex = Idx;
            Activity = EFirebirdActivity::Contract;
            bSoloHall = true;
        }
    }
#if WITH_EDITOR
    FString AgentMode;
    if (FParse::Param(*Cmd, TEXT("FBAgent")) && FParse::Value(*Cmd, TEXT("FBMatch="), AgentMode))
    {
        bPersist = false;
        Mode = EFirebirdSessionMode::Solo;
        bSoloHall = true;
        Activity = AgentMode == TEXT("duel") ? EFirebirdActivity::Duel :
            AgentMode == TEXT("rush") ? EFirebirdActivity::Rush : EFirebirdActivity::Siege;
        int32 Skill = 2;
        FParse::Value(*Cmd, TEXT("FBSkill="), Skill);
        RivalSkill = Activity == EFirebirdActivity::Siege ? 0 : FMath::Clamp(Skill, 1, 4);
    }
    else
#endif
    if (Cmd.Contains(TEXT("?listen")))
    {
        Mode = EFirebirdSessionMode::Hosting;
        if (Cmd.Contains(TEXT("/Engine/Maps/Entry"))) Activity = EFirebirdActivity::Course;
        else if (Cmd.Contains(TEXT("?horde"))) Activity = EFirebirdActivity::Horde;
        else if (Cmd.Contains(TEXT("L_Furnace"))) Activity = EFirebirdActivity::Furnace;
        else if (Cmd.Contains(TEXT("L_CinderYard"))) Activity = EFirebirdActivity::Arena;
        else if (Cmd.Contains(TEXT("L_TownTwin")) || Cmd.Contains(TEXT("L_TownSubway")) || Cmd.Contains(TEXT("L_Barcelona")) || Cmd.Contains(TEXT("L_Skylark")) || FBLevelRegistry::IsDefaultDuelMap(Cmd)) Activity = EFirebirdActivity::Duel;
        else if (Cmd.Contains(TEXT("?rush"))) Activity = EFirebirdActivity::Rush;
        for (const auto& Row : FBTogether::Entries)
            if (Cmd.Contains(FString(TEXT("?friends=")) + Row.Key)) Activity = Row.Activity;
    }
    else if (FParse::Param(*Cmd, TEXT("FBStory")) && Cmd.Contains(TEXT("/Game/Firebird/Maps/L_TownRoad")))
    {
        Mode = EFirebirdSessionMode::Solo;
        Activity = EFirebirdActivity::March;
        bSoloHall = true;
        RivalSkill = 0;
    }
    else if ((Cmd.Contains(TEXT("FBMoment=")) || Cmd.Contains(TEXT("FBSpot="))) && !FParse::Param(*Cmd, TEXT("FBAuto")))
    {
        // Playtest Moment Spawner: skip menus and spawn solo directly into the exact moment without duel bots interfering!
        Mode = EFirebirdSessionMode::Solo;
        Activity = EFirebirdActivity::Siege;
        bSoloHall = false;
        RivalSkill = 0;
    }
    else if (Cmd.Contains(TEXT("L_TownRow")))
    {
        Mode = EFirebirdSessionMode::Solo;
        Activity = EFirebirdActivity::Patrol;
        bSoloHall = false;
    }
    else if ((Cmd.Contains(TEXT("L_TownTwin")) || Cmd.Contains(TEXT("L_TownSubway")) || Cmd.Contains(TEXT("L_Barcelona")) || Cmd.Contains(TEXT("L_Skylark")) || FBLevelRegistry::IsDefaultDuelMap(Cmd)) && !FParse::Param(*Cmd, TEXT("FBAuto")))
    {
        Mode = EFirebirdSessionMode::Solo;
        Activity = EFirebirdActivity::Duel;
        bSoloHall = true;
        RivalSkill = 2;
        FString Club;
        if (Cmd.Contains(TEXT("L_TownTwinDay")) && FParse::Value(*Cmd, TEXT("FBRivet="), Club))
        {
            RivetOpponent = FBRivet::Find(Club);
            if (RivetOpponent != FBRivet::None)
            {
                RivalSkill = 4;
                FString Watch;
                if (FParse::Value(*Cmd, TEXT("FBRivetWatch="), Watch) && FBRivet::Find(Watch) > FBRivet::Crown)
                    RivetWatch = FBRivet::Find(Watch);
            }
        }
    }
    else if (!FPlatformMisc::GetEnvironmentVariable(TEXT("ARCADE_JOIN")).IsEmpty()) Mode = EFirebirdSessionMode::Menu;   // joins at once (Tick)
    else if (FParse::Param(*Cmd, TEXT("FBAuto")) && !Cmd.Contains(TEXT("FBScenario=menu")) && !Cmd.Contains(TEXT("FBScenario=frontend")) && !Cmd.Contains(TEXT("FBScenario=hall")) && !Cmd.Contains(TEXT("FBScenario=rival")) && !Cmd.Contains(TEXT("FBScenario=contract")) && !Cmd.Contains(TEXT("FBScenario=friends")) && !Cmd.Contains(TEXT("FBScenario=row"))) Mode = EFirebirdSessionMode::Solo;
    else
    {
        // a bare address to join (e.g. 192.168.1.20:27705) as the first word
        FString First;
        const TCHAR* Stream = *Cmd;
        while (FParse::Token(Stream, First, false))
        {
            if (First.EndsWith(TEXT(".uproject")) || First.StartsWith(TEXT("-"))) continue;
            if (First.Contains(TEXT(":")) && !First.StartsWith(TEXT("/"))) Mode = EFirebirdSessionMode::Joined;
            break;
        }
    }
    if (UFirebirdArcadeLan* L = Lan())
    {
        L->OnJoined.AddUObject(this, &UFirebirdSession::OnJoined);
        L->OnJoinRefused.AddUObject(this, &UFirebirdSession::OnRefused);
        L->OnRoomClosed.AddUObject(this, &UFirebirdSession::OnClosed);
    }
    if (GEngine)
        GEngine->OnNetworkFailure().AddWeakLambda(this, [this](UWorld*, UNetDriver*, ENetworkFailure::Type, const FString&)
        {
            if (Mode == EFirebirdSessionMode::Joined) BackToMenu(UFirebirdArcadeLan::MSG_CLOSED);
        });
    TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UFirebirdSession::Tick), 0.25f);
    UE_LOG(LogFirebird, Display, TEXT("FB_SESSION start mode=%d build=%s"), (int32)Mode, *BuildId);
}

void UFirebirdSession::Deinitialize()
{
    FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
    if (!HostedRoom.IsEmpty()) if (UFirebirdArcadeLan* L = Lan()) L->CloseRoom(HostedRoom);
    HostedRoom.Empty();
    Super::Deinitialize();
}

TArray<FFirebirdLanRoom> UFirebirdSession::Rooms() const
{
    TArray<FFirebirdLanRoom> Out;
    if (const UFirebirdArcadeLan* L = Lan())
        for (const FFirebirdLanRoom& R : L->ListRooms(GameId)) if (!R.bMine) Out.Add(R);
    // Keep selection stable when the next broadcast arrives.
    Out.Sort([](const auto& A, const auto& B) { return A.Room < B.Room; });
    return Out;
}

void UFirebirdSession::PlayAlone(int32 RivalLevel)
{
    Mode = EFirebirdSessionMode::Solo;
    RivalSkill = RivalLevel;
    Activity = RivalSkill && Screen == EFirebirdScreen::DuelAI ? EFirebirdActivity::Duel : RivalSkill ? EFirebirdActivity::Rush : EFirebirdActivity::Siege;
    bSoloHall = true;
    Status.Empty();
    if (UWorld* W = GetGameInstance()->GetWorld())
        if (W->GetMapName().EndsWith(TEXT("L_LookRoom")) && !AFBHall::Get(W))
            W->SpawnActor<AFBHall>();
}

void UFirebirdSession::Host(EFirebirdActivity Choice)
{
    Activity = Choice;
    Mode = EFirebirdSessionMode::Hosting;
    Status = TEXT("STARTING YOUR GAME...");
    UGameplayStatics::OpenLevel(GetGameInstance(), !Place.IsEmpty() ? *Place :
        Choice == EFirebirdActivity::Arena ? TEXT("/Game/Firebird/Maps/L_CinderYard") :
        Choice == EFirebirdActivity::Furnace || Choice == EFirebirdActivity::Horde || Choice == EFirebirdActivity::Defense ? TEXT("/Game/Firebird/Maps/L_Furnace") :
        Choice == EFirebirdActivity::Course
        ? TEXT("/Engine/Maps/Entry") : TEXT("/Game/Firebird/Maps/L_LookRoom"), true, TEXT("listen"));
}

void UFirebirdSession::Join(const FString& Room, bool bByCode)
{
    UFirebirdArcadeLan* L = Lan();
    if (!L) { Status = TEXT("HOME NETWORK PLAY IS NOT AVAILABLE ON THIS COMPUTER."); return; }
    Mode = EFirebirdSessionMode::Joining;
    bPrivate = bByCode;
    JoiningRoom = Room;
    Status = TEXT("JOINING...");
    L->JoinRoom(Room, bByCode);
}

void UFirebirdSession::OnJoined(const FString& Room, const FString& Address, int32 Port)
{
    if (Room != JoiningRoom) return;
    Mode = EFirebirdSessionMode::Joined;
    Status.Empty();
    UE_LOG(LogFirebird, Display, TEXT("FB_SESSION joined room=%s address=%s:%d"), *Room, *Address, Port);
    if (APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController())
    {
        FString URL = FString::Printf(TEXT("%s:%d"), *Address, Port > 0 ? Port : GamePort);
        if (bPrivate) URL += TEXT("?FBInvite=") + UFirebirdArcadeLan::InviteKey(InviteCode, true);
        PC->ClientTravel(URL, TRAVEL_Absolute);
    }
}

void UFirebirdSession::OnRefused(const FString& Room, const FString& Message)
{
    if (Room != JoiningRoom) return;
    Mode = EFirebirdSessionMode::Menu;
    Status = Message;   // the contract's words, exactly (LAN-CONTRACT.md)
    if (bPrivate && Message == UFirebirdArcadeLan::MSG_NO_ANSWER)
    {
        Status = TEXT("No game found. Check the code and your Wi-Fi.");
        SelectedItem = 0;
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_SESSION refused room=%s: %s"), *Room, *Message);
}

void UFirebirdSession::OnClosed(const FString& Room, const FString& Message)
{
    if (Mode == EFirebirdSessionMode::Joined && Room == JoiningRoom) BackToMenu(Message);
}

void UFirebirdSession::BackToMenu(const FString& Why)
{
    if (!JoiningRoom.IsEmpty()) if (UFirebirdArcadeLan* L = Lan()) L->LeaveRoom(JoiningRoom);
    JoiningRoom.Reset();
    InviteCode.Reset();
    RoomName.Reset();
    bPrivate = false;
    if (!HostedRoom.IsEmpty()) if (UFirebirdArcadeLan* L = Lan()) L->CloseRoom(HostedRoom);
    HostedRoom.Empty();
    LastPlayers = -1;
    const bool bWasNetworked = Mode == EFirebirdSessionMode::Hosting || Mode == EFirebirdSessionMode::Joined;
    Mode = EFirebirdSessionMode::Menu;
    bSoloHall = false;
    RivalSkill = 0;
    RivetOpponent = RivetWatch = FBRivet::None;
    Status = Why;
    // the title menu, from the top; a pause ends with the game it paused
    bPaused = false;
    ApplyWorldSpeed();
    Screen = EFirebirdScreen::Count;
    Remembered[(int32)EFirebirdScreen::Main] = 0;
    Go(EFirebirdScreen::Main);
    UE_LOG(LogFirebird, Display, TEXT("FB_SESSION menu: %s"), *Why);
    if (bWasNetworked || Activity == EFirebirdActivity::Course || GetGameInstance()->GetWorld()->GetMapName().EndsWith(TEXT("L_TownRow")) || AFBHall::Get(GetGameInstance()->GetWorld()))
        UGameplayStatics::OpenLevel(GetGameInstance(), TEXT("/Game/Firebird/Maps/L_LookRoom"), true);
    Activity = EFirebirdActivity::Siege;
}

bool UFirebirdSession::Tick(float DeltaTime)
{
    UWorld* W = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
    UFirebirdArcadeLan* L = Lan();
    // the saved full-screen choice, once there is a window to change (never in a test run)
    if (W) ApplyVolume();   // cheap, and right again after the audio device changes
    if (!bDisplayApplied && W && GEngine && GEngine->GameViewport)
    {
        bDisplayApplied = true;
        if (RenderScale != 100) ApplyRenderScale();
        if (bPersist && bFullscreen) SetFullscreen(true);
    }
    if (!W || !L) return true;
    if (FParse::Param(FCommandLine::Get(), TEXT("FBRivetWalk"))) FBRivet::Walk(W);

    // hosting: keep a Family Arcade room open while this computer is the listen server
    if (Mode == EFirebirdSessionMode::Hosting && W->GetNetMode() == NM_ListenServer)
    {
        const int32 Players = W->GetGameState() ? W->GetGameState()->PlayerArray.Num() : 1;
        if (HostedRoom.IsEmpty())
        {
            const TCHAR* Label = Activity == EFirebirdActivity::Patrol ? TEXT("patrol") : Activity == EFirebirdActivity::Contract ? TEXT("contract") : Activity == EFirebirdActivity::March ? TEXT("march") : Activity == EFirebirdActivity::Giants ? TEXT("giants") : Activity == EFirebirdActivity::Furnace ? TEXT("furnace") :
                Activity == EFirebirdActivity::Horde ? TEXT("horde") : Activity == EFirebirdActivity::Arena ? TEXT("arena") :
                Activity == EFirebirdActivity::Duel ? TEXT("duel") : Activity == EFirebirdActivity::Rush ? TEXT("rush") : Activity == EFirebirdActivity::Course ? TEXT("course") : TEXT("siege");
            for (const auto& Row : FBTogether::Entries) if (Activity == Row.Activity) Label = Row.Key;
            // Another Firebird on this computer may hold the usual port, and the engine then takes the next one: say the real one.
            UNetDriver* Net = W->GetNetDriver();
            const TSharedPtr<const FInternetAddr> Here = Net ? Net->GetLocalAddr() : nullptr;
            HostedRoom = L->AnnounceRoom(Here.IsValid() && Here->GetPort() > 0 ? Here->GetPort() : GamePort, FMath::Max(1, Players), Activity == EFirebirdActivity::Duel ? 2 : MaxPlayers, Label, RoomName,
                bPrivate ? UFirebirdArcadeLan::InviteKey(InviteCode, false) : FString());
            if (HostedRoom.IsEmpty()) { BackToMenu(L->LastError); return true; }
            Status.Empty();
            UE_LOG(LogFirebird, Display, TEXT("FB_SESSION hosting room=%s %s"), *HostedRoom, *L->LastError);
            LastPlayers = Players;
        }
        else if (Players != LastPlayers)
        {
            L->UpdatePlayers(HostedRoom, Players);
            LastPlayers = Players;
        }
    }

    // started from the arcade's "Playing now" strip: join that room as soon as it's heard
    if (!bArcadeJoinTried && Mode == EFirebirdSessionMode::Menu)
    {
        const FString Pending = L->PendingJoin();
        if (Pending.IsEmpty()) bArcadeJoinTried = true;
        else
        {
            for (const FFirebirdLanRoom& R : L->ListRooms(GameId))
                if (R.Room == Pending) { bArcadeJoinTried = true; Join(Pending); break; }
            if (!bArcadeJoinTried && W->GetTimeSeconds() > 8.f)
            {
                bArcadeJoinTried = true;
                Status = UFirebirdArcadeLan::MSG_GONE;
            }
        }
    }
    return true;
}
