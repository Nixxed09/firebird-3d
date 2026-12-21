#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Containers/Ticker.h"
#include "FBTogether.h"
#include "FirebirdSession.generated.h"

struct FFirebirdLanRoom;

UENUM()
enum class EFirebirdSessionMode : uint8 { Menu, Solo, Hosting, Joining, Joined };

enum class EFirebirdActivity : uint8 { Siege, Rush, Course, Duel, Furnace, Horde, Arena, March, Giants, Contract, Patrol, Party, Flags, Hide, Infection, Defense };

namespace FBTogether
{
    struct FEntry { int32 Rule; EFirebirdActivity Activity; EFBGame Game; const TCHAR* Key; };
    inline constexpr FEntry Entries[] = {
        {7, EFirebirdActivity::Party, EFBGame::Party, TEXT("party")},
        {8, EFirebirdActivity::Flags, EFBGame::Flags, TEXT("flags")},
        {9, EFirebirdActivity::Hide, EFBGame::Hide, TEXT("hide")},
        {10, EFirebirdActivity::Infection, EFBGame::Infection, TEXT("infection")},
        {11, EFirebirdActivity::Defense, EFBGame::Defense, TEXT("defense")}
    };
    inline EFBGame GameFor(EFirebirdActivity Activity)
    {
        for (const auto& Row : Entries) if (Row.Activity == Activity) return Row.Game;
        return EFBGame::None;
    }
}

// Which menu screen is up. Main, Multiplayer and Quit belong to the title menu; Pause and
// Leave to the pause menu (Esc or START in play); Settings and Controls are reached from both.
UENUM()
enum class EFirebirdScreen : uint8 { Main, Multiplayer, Settings, Controls, Quit, Pause, Leave, Rival, HostSetup, EnterCode, Duel, DuelAI, Foundry, Town, Contracts, Characters, PickMode, PickPlace, PickPlayers, QuickPlay, Count };

// How a game of Firebird starts and who is in it. Lives as long as the game
// runs (across the level reload that starts hosting or joining).
//   Menu    the title menu: PLAY / MULTIPLAYER / SETTINGS / CONTROLS / QUIT
//   Solo    one player, no network
//   Hosting a listen server on the co-op port, with a Family Arcade room
//           (arcade-lan/v1, host-join) so friends see it in "Playing now"
//   Joined  connected to a friend's game; the arcade did the build check
// Started from the arcade's "Playing now" strip (ARCADE_JOIN), it joins that
// room straight away. Automation and command-line URLs skip the menu.
UCLASS()
class FIREBIRD_API UFirebirdSession : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    static UFirebirdSession* Get(const UObject* WorldContext);
    static constexpr int32 GamePort = 27705;   // DefaultEngine.ini [URL] Port
    static constexpr int32 MaxPlayers = 4;
    static const TCHAR* GameId;                // the manifest id: firebird-coop

    EFirebirdSessionMode Mode = EFirebirdSessionMode::Menu;
    bool InMenu() const { return Mode == EFirebirdSessionMode::Menu || Mode == EFirebirdSessionMode::Joining; }

    void PlayAlone(int32 RivalLevel = 0);
    int32 RivalSkill = 0;
    int32 RivetPick = 0;       // selection survives a trip back to the menu
    int32 RivetOpponent = -1;  // active only in a standalone Twin Yards day duel
    int32 RivetWatch = -1;     // optional club driving the first-person seat
    EFirebirdActivity Activity = EFirebirdActivity::Siege;
    int32 ContractIndex = 0;          // 0..N-1: chosen Port Contract (FBContract.h)
    bool bSoloHall = false;
    bool bTownFriends = false;     // the town menu: start alone, or host for friends
    int32 TownMode = 0;            // 0=Auto, 1=Siege, 2=Free Patrol, 3=Duel, 4=FFA, 5=Spark Rush, 6=Zombies
    int32 TownAISkill = 2;         // 1=Rookie, 2=Runner, 3=Veteran, 4=Champion (for Duel/FFA/Rush vs AI)
    static const TCHAR* TownModeName(int32 ModeIdx);
    static const TCHAR* AISkillName(int32 SkillIdx);
    FString Place;                    // the golden-town map to play in; empty for each mode's usual map
    void Join(const FString& Room, bool bByCode = false);
    EFirebirdActivity PendingActivity = EFirebirdActivity::Siege;
    EFirebirdScreen RoomParent = EFirebirdScreen::Multiplayer;
    EFirebirdScreen BrowserParent = EFirebirdScreen::Main;
    EFirebirdScreen TownParent = EFirebirdScreen::Main;
    int32 PartyFormat = 0;
    int32 PartyOrder = 0x210;
    bool bFamilyShortcut = false;
    int32 PlayModeIndex = 0;
    int32 PlayPlaceIndex = 0;
    bool PickingCards() const { return Screen == EFirebirdScreen::PickMode || Screen == EFirebirdScreen::PickPlace; }
    EFirebirdScreen CharacterParent = EFirebirdScreen::Town;
    int32 HeroIndex = 0;               // 0..19: chosen playable character (0 = Nix), saved per player
    void SetHero(int32 To);
    int32 PlayStyle = 0;               // whose rules: 0 = NIX, the locked game; others from playstyles.ini (FBPlayStyles)
    void SetPlayStyle(int32 To);
    FString RoomName, InviteCode;
    bool bPrivate = false;
    bool IsRoomForm() const { return Screen == EFirebirdScreen::HostSetup || Screen == EFirebirdScreen::EnterCode; }
    bool EditingRoom() const { return IsRoomForm() && SelectedItem == 0 && Mode == EFirebirdSessionMode::Menu; }
    void TypeRoomChar(TCHAR Ch);
    int32 PadChar = 0;
    static constexpr const TCHAR* CodeChars = TEXT("0123456789ABCDEF");
    FString HostDetails() const;
    void BackToMenu(const FString& Why);
    TArray<FFirebirdLanRoom> Rooms() const;   // other computers' Firebird rooms, for the menu

    // ---- the menus ----
    // The title menu is up while Mode is Menu; the pause menu while bPaused (in play). The HUD draws
    // the current Screen and lists its items; the character reads the keys; every item's effect is
    // one Activate() call here, so a click, a key, a controller and a test all do the same thing.
    EFirebirdScreen Screen = EFirebirdScreen::Main;
    bool bPaused = false;
    bool MenuOpen() const { return InMenu() || bPaused; }
    void Go(EFirebirdScreen To);      // show a screen (remembers which item each screen was on)
    void Back();                      // Esc / B: up one screen; from Main it asks before quitting
    void OpenPause();                 // in play. Alone the world stops; in a network game it keeps running
    void ClosePause();
    // An item was chosen (Dir 0) or nudged left/right (Dir -1/+1). Actions: play, multiplayer, settings,
    // controls, quit, quit_yes, host, join (with Room), back, resume, leave, leave_yes, and the
    // settings sens, invert, volume, display.
    void Activate(FName Action, const FString& Room = FString(), int32 Dir = 0);
    float WorldSpeed() const;         // the time dilation the world should run at now (near 0 when paused alone)

    // The player's settings, saved per Windows user in %LOCALAPPDATA%/FirebirdCoop/settings.ini, so an
    // arcade update (which replaces the game folder) keeps them. Test runs (-FBAuto) never write the file.
    // Look sensitivity is a multiplier on the look speed (1.0 = the tuned default); also [ and ] in play.
    static constexpr float SensitivityMin = 0.2f;
    static constexpr float SensitivityMax = 3.0f;
    static constexpr float SensitivityStep = 0.1f;
    float MouseSensitivity = 1.f;
    void AdjustSensitivity(int32 Steps);
    FString SensitivityText() const { return FString::Printf(TEXT("%.1f"), MouseSensitivity); }
    bool bInvertLook = false;         // up on the mouse or stick looks down
    int32 Volume = 10;                // 0 to 10, the whole game's loudness
    bool bFullscreen = false;         // borderless full screen instead of a window
    int32 RenderScale = 100;
    void ApplyRenderScale() const;
    void SetVolume(int32 To);
    void SetFullscreen(bool bOn);

    // true while the player is using a game controller (the last input came from one): the menu and the
    // controls card then show the controller's buttons instead of the keyboard's
    bool bUsingPad = false;

    FString Status;         // a line for the menu: joining..., or a refusal exactly as the contract words it
    FString BuildId;
    int32 SelectedItem = 0;

private:
    void Host(EFirebirdActivity Choice);
    int32 SuggestedName = 0;
    bool Tick(float DeltaTime);
    void OnJoined(const FString& Room, const FString& Address, int32 Port);
    void OnRefused(const FString& Room, const FString& Message);
    void OnClosed(const FString& Room, const FString& Message);
    class UFirebirdArcadeLan* Lan() const;
    void SaveSettings() const;
    void ApplyVolume();
    void ApplyWorldSpeed();

    int32 Remembered[(int32)EFirebirdScreen::Count + 1] = {};   // each screen's chosen item
    bool bPersist = true;             // false in test runs
    bool bDisplayApplied = false;     // the saved full-screen choice is applied once the window exists
    FTSTicker::FDelegateHandle TickHandle;
    FString HostedRoom;
    FString JoiningRoom;
    int32 LastPlayers = -1;
    bool bArcadeJoinTried = false;
};
