#include "FirebirdAutomation.h"
#include "FBBellRow.h"
#include "FBParty.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "Firebird.h"
#include "FBRange.h"
#include "FBHall.h"
#include "FBHound.h"
#include "FBFx.h"
#include "ForgeTitan.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "FirebirdHUD.h"
#include "FirebirdSession.h"
#include "FirebirdArcadeLan.h"
#include "FBPlayerAnimInstance.h"
#include "AIController.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "Engine/GameViewportClient.h"
#include "Slate/SceneViewport.h"
#include "Input/Events.h"
#include "Misc/App.h"
#include "GameFramework/WorldSettings.h"

static bool GRanThisProcess = false;
// The recorder survives level travel. The gameplay assertions and named
// shots in the summary still belong to the world that finished the run.
int32 UFirebirdAutomation::Frame = 0;
TArray<FString> UFirebirdAutomation::VideoKeys;

// Inject device-space stick events through the actual viewport (including its
// right-Y inversion), then let normal ReadInput and character ticks respond.
void UFirebirdAutomation::TickController(AFirebirdCharacter* P)
{
    if (TotalT < 1.f) return;
    APlayerController* PC = Cast<APlayerController>(P->GetController());
    UGameViewportClient* Client = GetWorld()->GetGameViewport();
    FSceneViewport* Viewport = Client ? Client->GetGameViewport() : nullptr;
    if (!PC || !Viewport)
    {
        Proof(TEXT("controller_viewport"), false, TEXT("No local player viewport"));
        Finish();
        return;
    }
    struct FStickCase { FKey Key; float Value; const TCHAR* Name; bool bMove; };
    const FStickCase Cases[] = {
        { EKeys::Gamepad_RightY,  0.8f, TEXT("right_stick_up_looks_up"), false },
        { EKeys::Gamepad_RightY, -0.8f, TEXT("right_stick_down_looks_down"), false },
        { EKeys::Gamepad_RightX,  0.8f, TEXT("right_stick_right_looks_right"), false },
        { EKeys::Gamepad_RightX, -0.8f, TEXT("right_stick_left_looks_left"), false },
        { EKeys::Gamepad_LeftY,   0.8f, TEXT("left_stick_up_moves_forward"), true },
        { EKeys::Gamepad_LeftY,  -0.8f, TEXT("left_stick_down_moves_backward"), true }
    };
    // Exercise the left trigger through the same viewport as a real controller.
    if (Stage >= UE_ARRAY_COUNT(Cases))
    {
        P->bAutoDriven = false;
        const bool bHoldAim = Stage == UE_ARRAY_COUNT(Cases);
        const bool bMenu = Stage == UE_ARRAY_COUNT(Cases) + 2;
        if (!bControllerCaseStarted)
        {
            P->GetCharacterMovement()->StopMovementImmediately();
            if (bMenu)
            {
                if (UFirebirdSession* Session = UFirebirdSession::Get(this)) Session->BackToMenu(FString());
            }
            else
            {
                Viewport->OnAnalogValueChanged(FGeometry(), FAnalogInputEvent(EKeys::Gamepad_LeftTriggerAxis, FModifierKeysState(), 0u, false, 0, 0, bHoldAim ? 0.8f : 0.f));
            }
            StageT = 0.f;
            bControllerCaseStarted = true;
        }
        if (StageT < 0.6f) return;
        if (bMenu)
        {
            Shot(TEXT("09-controller-menu"));
            P->bAutoDriven = true;
            P->Input = FFirebirdInput();
            Finish();
            return;
        }
        const float ExpectedFov = P->Fov * (bHoldAim ? P->AimZoom : 1.f);
        Proof(bHoldAim ? TEXT("left_trigger_aims") : TEXT("release_aim_restores_view"),
            FMath::IsNearlyEqual(P->Camera->FieldOfView, ExpectedFov, 1.f),
            FString::Printf(TEXT("FOV %.2f, expected %.2f"), P->Camera->FieldOfView, ExpectedFov));
        if (bHoldAim) Proof(TEXT("left_trigger_does_not_dash"), P->Dashes == 0, FString::Printf(TEXT("dashes %d"), P->Dashes));
        Shot(bHoldAim ? TEXT("07-aim-held") : TEXT("08-aim-released"));
        bControllerCaseStarted = false;
        ++Stage;
        return;
    }
    if (!bControllerCaseStarted)
    {
        ControllerStart = P->GetActorLocation();
        PC->SetControlRotation(FRotator::ZeroRotator);
        P->GetCharacterMovement()->StopMovementImmediately();
        StageT = 0.f;
        bControllerCaseStarted = true;
    }
    P->bAutoDriven = false;
    const FStickCase& Test = Cases[Stage];
    for (const FKey& Key : { EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY, EKeys::Gamepad_RightX, EKeys::Gamepad_RightY })
    {
        const float Value = StageT < 0.4f && Key == Test.Key ? Test.Value : 0.f;
        Viewport->OnAnalogValueChanged(FGeometry(), FAnalogInputEvent(Key, FModifierKeysState(), 0u, false, 0, 0, Value));
    }
    if (StageT < 0.4f) return;
    const FRotator Rotation = PC->GetControlRotation();
    const float Actual = Test.bMove ? (P->GetActorLocation() - ControllerStart).X
        : FRotator::NormalizeAxis(Test.Key == EKeys::Gamepad_RightY ? Rotation.Pitch : Rotation.Yaw);
    Proof(Test.Name, Actual * FMath::Sign(Test.Value) > (Test.bMove ? 10.f : 1.f), FString::Printf(TEXT("observed %.2f"), Actual));
    bControllerCaseStarted = false;
    ++Stage;
}

// The menus, end to end (-FBScenario=frontend): every title screen, a setting changed and put
// back, Esc asking before it quits, then into play and the pause menu. Keys go through the real
// viewport where a key is the thing under test; a picture of every screen is kept.
void UFirebirdAutomation::TickFrontend(AFirebirdCharacter* P)
{
    UFirebirdSession* S = UFirebirdSession::Get(P);
    APlayerController* PC = Cast<APlayerController>(P->GetController());
    AFirebirdHUD* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
    UGameViewportClient* Client = GetWorld()->GetGameViewport();
    FSceneViewport* Viewport = Client ? Client->GetGameViewport() : nullptr;
    if (!S || !Hud || !Viewport) return;
    P->bAutoDriven = false;   // the character reads the keys itself, as it does for a player
    FrontT += FApp::GetDeltaTime();   // real time: the world is stopped for part of this run
    // a key goes down on one frame and comes up two frames later, as a finger does (down and up
    // inside one frame is sometimes not seen as a press)
    if (FrontKeyFrames > 0 && --FrontKeyFrames == 0)
        Viewport->OnKeyUp(FGeometry(), FKeyEvent(FrontKey, FModifierKeysState(), 0u, false, 0, 0));
    auto Tap = [this, Viewport](const FKey& K)
    {
        FrontKey = K;
        FrontKeyFrames = 2;
        Viewport->OnKeyDown(FGeometry(), FKeyEvent(K, FModifierKeysState(), 0u, false, 0, 0));
    };
    auto Step = [this](float After) { if (FrontT < After) return false; FrontT = 0.f; ++Stage; return true; };
    auto Labels = [Hud]() { FString All; for (const AFirebirdHUD::FMenuItem& It : Hud->MenuItems) All += (All.IsEmpty() ? TEXT("") : TEXT(", ")) + It.Label; return All; };
    const float Speed = GetWorld()->GetWorldSettings()->GetEffectiveTimeDilation();
    switch (Stage)
    {
    case 0:   // the title screen
        if (S->Mode != EFirebirdSessionMode::Menu || Hud->MenuItems.Num() == 0 || !Step(3.f)) break;
        Proof(TEXT("title_items"), Labels() == TEXT("PLAY, PLAY LAN, PLAY WITH FAMILY, QUICK PLAY, CHARACTER, SETTINGS, CONTROLS, QUIT"), Labels());
        Proof(TEXT("party_rules"), FBParty::CheckRounds(), TEXT("16-game schedule, voting, all 13 new games won and timed out"));
        Proof(TEXT("title_fits_without_scrolling"), Hud->MenuVisible >= Hud->MenuItems.Num() && Hud->MenuItems.Last().Max.Y > 0,
            FString::Printf(TEXT("%d rows shown of %d"), Hud->MenuVisible, Hud->MenuItems.Num()));
        Shot(TEXT("01-title"));
        Stage = 300;
        break;
    // The mouse on the menus: pointing at any row chooses that row and the list stays where it is.
    // 300-302 the title, 303-306 the long Golden Town list, with the wheel and a click.
    case 300:
    case 304:
    {
        // the title is walked from its last row up, the long list from the top of its window down
        const bool bTitle = Stage == 300;
        if (!Step(.2f)) break;
        HoverRow = bTitle ? FMath::Min(Hud->MenuVisible, Hud->MenuItems.Num()) - 1 : 0;
        HoverBad = HoverWait = 0;
        HoverAsked = -1;
        HoverFirst = Hud->MenuFirst;
        P->MenuTestMouse = FVector2D(1, 1);   // the pointer arrives; pointing starts on the next move
        break;
    }
    case 301:
    case 305:
    {
        // one row per frame: check the row pointed at last frame, then point at the next
        const bool bTitle = Stage == 301;
        const int32 Shown = FMath::Min(Hud->MenuVisible, Hud->MenuItems.Num());
        if (HoverAsked >= 0)
        {
            if (++HoverWait < 3) break;   // the character reads the pointer, then the menu is drawn
            HoverWait = 0;
            if (S->SelectedItem != HoverAsked || Hud->MenuFirst != HoverFirst) ++HoverBad;
            HoverAsked = -1;
            HoverRow += bTitle ? -1 : 1;
        }
        const int32 Row = Hud->MenuFirst + HoverRow;
        if (HoverRow < 0 || HoverRow >= Shown)
        {
            Proof(bTitle ? TEXT("mouse_title_rows_hold_still") : TEXT("mouse_long_list_holds_still"), HoverBad == 0,
                FString::Printf(TEXT("%d of %d rows moved or chose another row; list starts at row %d"), HoverBad, Shown, Hud->MenuFirst));
            P->MenuTestMouse = FVector2D(-1, -1);
            FrontT = 0.f;
            ++Stage;
            break;
        }
        const AFirebirdHUD::FMenuItem& It = Hud->MenuItems[Row];
        P->MenuTestMouse = (It.Min + It.Max) * 0.5f + FVector2D(HoverRow % 2 ? 3.f : -3.f, 0.f);
        HoverAsked = Row;
        break;
    }
    case 302: if (Step(.2f)) { S->Activate("quick_play"); S->SelectedItem = 0; S->Activate("town"); } break;
    case 303:
        if (!Step(.5f)) break;
        Proof(TEXT("long_list_is_long"), S->Screen == EFirebirdScreen::Town && Hud->MenuItems.Num() > Hud->MenuVisible + 6,
            FString::Printf(TEXT("%d rows, %d shown"), Hud->MenuItems.Num(), Hud->MenuVisible));
        Hud->ScrollMenu(6, S->SelectedItem);   // six clicks of the wheel
        break;
    case 306:
    {
        if (!Step(.2f)) break;
        Proof(TEXT("wheel_scrolls_and_stays"), Hud->MenuFirst == 6 && HoverFirst == 6, FString::Printf(TEXT("list starts at row %d"), Hud->MenuFirst));
        Shot(TEXT("15-town-scrolled"));
        // click BACK: scroll to the end, point at the last row, press
        Hud->ScrollMenu(100, S->SelectedItem);
        break;
    }
    case 307:
    {
        if (!Step(.2f)) break;
        const AFirebirdHUD::FMenuItem& Last = Hud->MenuItems.Last();
        P->MenuTestMouse = (Last.Min + Last.Max) * 0.5f;
        P->bMenuTestClick = true;
        break;
    }
    case 308:
        if (!Step(.3f)) break;
        Proof(TEXT("click_on_last_row_goes_back"), S->Screen == EFirebirdScreen::QuickPlay, FString::Printf(TEXT("screen %d"), (int32)S->Screen));
        P->MenuTestMouse = FVector2D(-1, -1);
        S->Back();
        S->SelectedItem = 0;
        Stage = 1;
        break;
    case 1: if (Step(.3f)) { Tap(EKeys::Enter); Stage = 40; } break;
    case 40:
    {
        if (!Step(.7f)) break;
        int32 Loaded = 0;
        for (const auto& Pair : Hud->PlayArt) if (Pair.Value) ++Loaded;
        Proof(TEXT("picture_modes"), Labels() == TEXT("Play Together, Story, Co-op, Duel, Rivals, Training, Back") && Loaded == 6,
            FString::Printf(TEXT("%s (%d pictures)"), *Labels(), Loaded));
        Shot(TEXT("08-modes"));
        break;
    }
    case 41: if (Step(.25f)) { Tap(EKeys::Enter); Stage=70; } break;
    case 70:
        if (!Step(.6f)) break;
        Proof(TEXT("five_games"), Labels() == TEXT("Nix Games, Capture the Flag, Hide and Seek, Infection, Base Defense, Back"), Labels());
        Shot(TEXT("11-together"));
        Stage = 188;
        break;
    case 188:
        if (!Step(.35f)) break;
        S->SelectedItem = 0;
        S->Activate("pick_place");
        Stage = 81;
        break;
    case 81:
        if (!Step(.4f)) break;
        S->Activate("party_format", FString(), 1);
        S->Activate("party_format", FString(), 1);
        S->Activate("party_format", FString(), 1);
        S->Activate("party_first",FString(),-1);
        break;
    case 82:
        if (!Step(.5f)) break;
        Proof(TEXT("custom_playlist"), S->PartyFormat==FBParty::Custom && S->PartyOrder==0x21f && Labels().Contains(TEXT("Third")),Labels());
        Shot(TEXT("14-playlist"));
        break;
    case 83:
        if (!Step(.3f)) break;
        S->PartyFormat = FBParty::Quick;
        S->PartyOrder = 0x210;
        S->Back();
        Stage = 78;
        break;
    case 78:
        if (!Step(.15f)) break;
        Stage = 71;
        {
            bool Routes = true;
            for (int32 I=0; I<5; ++I)
            {
                S->SelectedItem = I;
                S->Activate("pick_place");
                S->Activate("pick_host");
                const TCHAR* Map = I == 4 ? TEXT("") : I == 2 ? TEXT("/Game/Firebird/Maps/L_TownTwinNight") : TEXT("/Game/Firebird/Maps/L_TownTwinDay");
                Routes &= S->Screen == EFirebirdScreen::HostSetup && S->PendingActivity == FBTogether::Entries[I].Activity && S->Place == Map;
                S->Back();
                S->Back();
                Routes &= S->Screen == EFirebirdScreen::PickPlace && S->SelectedItem == I;
            }
            Proof(TEXT("group_routes"),Routes,TEXT("each room opens the matching rules and map, back restores the selection"));
            S->SelectedItem = 0;
        }
        Tap(EKeys::Down);
        break;
    case 71: if (Step(.4f)) { Shot(TEXT("12-flags")); Stage = 79; } break;
    case 79: if (Step(.15f)) { Tap(EKeys::Enter); Stage = 72; } break;
    case 72:
        if (!Step(.5f)) break;
        Proof(TEXT("flags_practice"), Labels() == TEXT("Host for friends, Join a friend, Practice with a bot, Bot skill, Back"), Labels());
        Shot(TEXT("13-friends"));
        Stage = 80;
        break;
    case 80:
        if (!Step(.15f)) break;
        Stage = 73;
        Tap(EKeys::Enter);
        break;
    case 73:
        if (!Step(.4f)) break;
        Proof(TEXT("flag_payload"), S->PendingActivity == EFirebirdActivity::Flags && S->Place.EndsWith(TEXT("L_TownTwinDay")), S->Place);
        Tap(EKeys::Escape);
        break;
    case 74: if (Step(.3f)) Tap(EKeys::Escape); break;
    case 75: if (Step(.3f)) Tap(EKeys::Escape); break;
    case 76: if (Step(.3f)) Tap(EKeys::Right); break;
    case 77: if (Step(.25f)) { Tap(EKeys::Right); Stage = 42; } break;
    case 42: if (Step(.25f)) Tap(EKeys::D); break;
    case 43: if (Step(.35f)) Tap(EKeys::Enter); break;
    case 44:
        if (!Step(.65f)) break;
        Proof(TEXT("duel_places"), S->PlayModeIndex==3 && Labels().Contains(TEXT("Twin Yards, Twin Yards, The Skylark")), Labels());
        Shot(TEXT("09-places"));
        break;
    case 45: if (Step(.3f)) Tap(EKeys::Right); break;
    case 46: if (Step(.3f)) Tap(EKeys::Enter); break;
    case 47: if (Step(.35f)) Tap(EKeys::Down); break;
    case 48: if (Step(.3f)) Tap(EKeys::Right); break;
    case 49:
        if (!Step(.5f)) break;
        Proof(TEXT("duel_players"), S->Screen==EFirebirdScreen::PickPlayers && S->TownAISkill==3 && S->PlayPlaceIndex==1, Labels());
        Shot(TEXT("10-players"));
        break;
    case 50: if (Step(.3f)) Tap(EKeys::Down); break;
    case 51: if (Step(.3f)) Tap(EKeys::Enter); break;
    case 52:
        if (!Step(.4f)) break;
        Proof(TEXT("duel_host_payload"), S->Screen==EFirebirdScreen::HostSetup && S->PendingActivity==EFirebirdActivity::Duel &&
            S->Place.EndsWith(TEXT("L_TownTwinNight")), S->Place);
        Tap(EKeys::Escape);
        break;
    case 53:
        if (!Step(.3f)) break;
        Tap(EKeys::Down);
        Stage = 61;
        break;
    case 61: if (Step(.3f)) Tap(EKeys::Enter); break;
    case 62:
        if (!Step(.35f)) break;
        Proof(TEXT("pick_join_browses_rooms"), S->Screen==EFirebirdScreen::Multiplayer && Labels().Contains(TEXT("JOIN BY CODE")), Labels());
        Tap(EKeys::Escape);
        break;
    case 63:
        if (!Step(.35f)) break;
        Proof(TEXT("browser_returns_to_players"), S->Screen==EFirebirdScreen::PickPlayers && S->SelectedItem==3, Labels());
        Tap(EKeys::Escape);
        Stage = 54;
        break;
    case 54:
        if (!Step(.35f)) break;
        Proof(TEXT("night_still_selected"), S->Screen==EFirebirdScreen::PickPlace && S->SelectedItem==1, Labels());
        Tap(EKeys::Escape);
        break;
    case 55: if (Step(.3f)) Tap(EKeys::Escape); break;
    case 56: if (Step(.3f)) S->Activate("quick_play"); break;
    case 57:
        if (!Step(.35f)) break;
        Proof(TEXT("quick_play_shortcuts"), Labels() == TEXT("THE GOLDEN TOWN, THE OLD HALL, NEW MISSIONS, DUEL, SPARK RUSH VS AI, TRAINING COURSE, BACK"), Labels());
        Tap(EKeys::Enter);
        break;
    case 58: if (Step(.3f)) Tap(EKeys::Escape); break;
    case 59:
        if (!Step(.3f)) break;
        Proof(TEXT("town_returns_to_quick_play"), S->Screen == EFirebirdScreen::QuickPlay, Labels());
        Tap(EKeys::Escape);
        break;
    case 60:
        if (!Step(.3f)) break;
        S->Activate("family");
        Proof(TEXT("family_shortcut"), S->Screen==EFirebirdScreen::PickPlace && S->PlayModeIndex==0, TEXT("direct to group games"));
        S->Back();
        Tap(EKeys::Down);
        Stage=2;
        break;
    case 2:
        if (!Step(0.4f)) break;
        Proof(TEXT("down_key_moves_the_choice"), S->SelectedItem == 1, FString::Printf(TEXT("chosen item %d"), S->SelectedItem));
        if (S->SelectedItem != 1) { Finish(); break; }
        Tap(EKeys::Enter);
        break;
    case 3:
        if (!Step(0.6f)) break;
        Proof(TEXT("enter_opens_multiplayer"), S->Screen == EFirebirdScreen::Multiplayer && Labels().Contains(TEXT("HOST SIEGE, HOST SPARK RUSH, HOST COURSE")), Labels());
        Shot(TEXT("02-multiplayer"));
        break;
    case 4: if (Step(0.3f)) Tap(EKeys::Escape); break;
    case 5:
        if (!Step(0.4f)) break;
        Proof(TEXT("esc_goes_back_one_screen"), S->Screen == EFirebirdScreen::Main && S->SelectedItem == 1, FString::Printf(TEXT("screen %d item %d"), (int32)S->Screen, S->SelectedItem));
        S->Activate(FName("settings"));
        break;
    case 6:
    {
        if (!Step(0.4f)) break;
        const float Before = S->MouseSensitivity;
        const int32 Step1 = Before < UFirebirdSession::SensitivityMax - 0.05f ? 1 : -1;
        Tap(Step1 > 0 ? EKeys::Right : EKeys::Left);
        FrontValue = Before;
        break;
    }
    case 7:
    {
        if (!Step(0.3f)) break;
        Proof(TEXT("arrow_key_changes_sensitivity"), !FMath::IsNearlyEqual(S->MouseSensitivity, FrontValue, 0.01f), FString::Printf(TEXT("%.1f -> %.1f"), FrontValue, S->MouseSensitivity));
        S->AdjustSensitivity(FMath::RoundToInt((FrontValue - S->MouseSensitivity) / UFirebirdSession::SensitivityStep));
        const bool bWas = S->bInvertLook;
        S->Activate(FName("invert"));
        const bool bFlipped = S->bInvertLook != bWas;
        S->Activate(FName("invert"));
        Proof(TEXT("invert_look_toggles"), bFlipped && S->bInvertLook == bWas, bFlipped ? TEXT("on and back") : TEXT("did not change"));
        const int32 Vol = S->Volume;
        S->Activate(FName("volume"), FString(), Vol > 0 ? -1 : 1);
        const bool bVolChanged = S->Volume != Vol;
        S->SetVolume(Vol);
        Proof(TEXT("volume_changes"), bVolChanged && S->Volume == Vol, FString::Printf(TEXT("back at %d"), S->Volume));
        const int32 Scale = S->RenderScale;
        S->Activate("quality", FString(), -1);
        const auto* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
        const bool Changed = CVar && S->RenderScale != Scale && CVar->GetInt() == S->RenderScale;
        S->Activate("quality", FString(), 1);
        Proof(TEXT("render_scale"), Changed && CVar->GetInt() == Scale, FString::Printf(TEXT("back at %d"), Scale));
        break;
    }
    case 8: if (Step(0.4f)) Shot(TEXT("03-settings")); break;
    case 9: if (Step(0.3f)) { S->Back(); S->Activate(FName("controls")); } break;
    case 10: if (Step(0.6f)) Shot(TEXT("04-controls")); break;
    case 11: if (Step(0.3f)) { S->Back(); Tap(EKeys::Escape); } break;
    case 12:
        if (!Step(0.6f)) break;
        Proof(TEXT("esc_on_title_asks_before_quitting"), S->Screen == EFirebirdScreen::Quit && S->SelectedItem == 0 && Hud->MenuItems.Num() == 2, Labels());
        Shot(TEXT("05-quit"));
        break;
    case 13: if (Step(0.3f)) { Tap(EKeys::Enter); } break;   // KEEP PLAYING
    case 14:
        if (!Step(0.4f)) break;
        Proof(TEXT("keep_playing_returns_to_title"), S->Screen == EFirebirdScreen::Main && S->Mode == EFirebirdSessionMode::Menu, FString::Printf(TEXT("screen %d"), (int32)S->Screen));
        S->Activate(FName("play"));
        break;
    case 15:
        if (!Step(1.5f)) break;
        Proof(TEXT("play_starts_the_game"), S->Mode == EFirebirdSessionMode::Solo && !S->MenuOpen(), FString::Printf(TEXT("mode %d"), (int32)S->Mode));
        Tap(EKeys::Escape);
        break;
    case 16:
        if (!Step(0.8f)) break;
        Proof(TEXT("esc_in_play_opens_pause"), S->bPaused && S->Screen == EFirebirdScreen::Pause && S->Mode == EFirebirdSessionMode::Solo, Labels());
        Proof(TEXT("pause_stops_the_world_alone"), Speed < 0.01f, FString::Printf(TEXT("world speed %.4f"), Speed));
        Proof(TEXT("pause_releases_mouse"), PC->bShowMouseCursor && Client->GetMouseCaptureMode() == EMouseCaptureMode::CaptureDuringMouseDown, TEXT("menu cursor and capture mode"));
        Shot(TEXT("06-pause"));
        break;
    case 17: if (Step(0.3f)) Tap(EKeys::Escape); break;
    case 18:
        if (!Step(0.4f)) break;
        Proof(TEXT("esc_resumes"), !S->bPaused && FMath::IsNearlyEqual(Speed, 1.f, 0.01f), FString::Printf(TEXT("world speed %.4f"), Speed));
        Proof(TEXT("resume_recaptures_mouse"), !PC->bShowMouseCursor && Client->GetMouseCaptureMode() == EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown, TEXT("game cursor and capture mode"));
        ControllerStart = P->GetActorLocation();
        Tap(EKeys::W);
        break;
    case 19:
        Proof(TEXT("first_frame_movement"), FVector::Dist2D(P->GetActorLocation(), ControllerStart) > 0.001,
            FString::Printf(TEXT("%.3f cm after first W frame"), FVector::Dist2D(P->GetActorLocation(), ControllerStart)));
        FrontValue = PC->GetControlRotation().Yaw;
        ++Stage;
        break;
    case 20:
    {
        // Relative mouse counts through the same viewport a player uses. Cross the wrap
        // boundary twice each way, then try a vertical flick large enough to wrap pitch.
        const float Gain = AFirebirdCharacter::MouseDegPerCount * S->MouseSensitivity;
        auto Mouse = [&](const FKey& Key, float Degrees)
        {
            Client->InputAxis(FInputKeyEventArgs(Viewport, FInputDeviceId::CreateFromInternalId(0), Key,
                Degrees / Gain, GetWorld()->GetDeltaSeconds(), 1, FPlatformTime::Cycles64()));
        };
        if (MouseFrames > 0)
        {
            const float Expected = FrontValue + 100.f * FMath::Min(MouseFrames, 16 - MouseFrames);
            MaxTurnError = FMath::Max(MaxTurnError, FMath::Abs(FRotator::NormalizeAxis(PC->GetControlRotation().Yaw - Expected)));
        }
        if (MouseFrames < 16)
        {
            Mouse(EKeys::MouseX, MouseFrames < 8 ? 100.f : -100.f);
            ++MouseFrames;
            break;
        }
        Proof(TEXT("continuous_turns"), MaxTurnError < 0.1, FString::Printf(TEXT("800 degrees each way, max error %.3f"), MaxTurnError));
        Mouse(EKeys::MouseY, 240.f);
        ++Stage;
        break;
    }
    case 21:
    {
        const double Pitch = FRotator::NormalizeAxis(PC->GetControlRotation().Pitch);
        Proof(TEXT("fast_pitch_stops_at_limit"), (S->bInvertLook ? -Pitch : Pitch) > 88.0, FString::Printf(TEXT("pitch %.2f"), Pitch));
        FrontT = 0.f;
        ++Stage;
        S->OpenPause();
        S->Activate(FName("leave"));
        break;
    }
    case 22:
        if (!Step(0.6f)) break;
        Proof(TEXT("leave_asks_first"), S->Screen == EFirebirdScreen::Leave && S->SelectedItem == 0 && S->Mode == EFirebirdSessionMode::Solo, Labels());
        Shot(TEXT("07-leave"));
        break;
    case 23:
        if (!Step(0.3f)) break;
        S->Activate(FName("leave_yes"));
        Proof(TEXT("leaving_returns_to_title"), S->Mode == EFirebirdSessionMode::Menu && S->Screen == EFirebirdScreen::Main && !S->bPaused && FMath::IsNearlyEqual(GetWorld()->GetWorldSettings()->GetEffectiveTimeDilation(), 1.f, 0.01f),
            FString::Printf(TEXT("mode %d screen %d speed %.4f"), (int32)S->Mode, (int32)S->Screen, GetWorld()->GetWorldSettings()->GetEffectiveTimeDilation()));
        Finish();
        FPlatformMisc::RequestExit(false, TEXT("FBAuto frontend"));
        Stage = 200;
        break;
    default: break;
    }
}

void UFirebirdAutomation::OnWorldBeginPlay(UWorld& InWorld)
{
    Super::OnWorldBeginPlay(InWorld);
    const TCHAR* Cmd = FCommandLine::Get();
    bActive = FParse::Param(Cmd, TEXT("FBAuto"));
    // one finished run per process: a client that loses its host falls back to an empty world,
    // and a second run there would overwrite the real summary. (A joiner that travels into the
    // host's world before finishing starts over there, which is what it should do.)
    if (!bActive || GRanThisProcess) { bActive = false; return; }
    FParse::Value(Cmd, TEXT("FBScenario="), Scenario);
    if (!FParse::Value(Cmd, TEXT("FBOut="), OutDir) || OutDir.IsEmpty()) OutDir = FPaths::ProjectSavedDir() / TEXT("fb-auto");
    bFrames = FParse::Param(Cmd, TEXT("FBFrames"));
    FParse::Value(Cmd, TEXT("FBPlayers="), WantPlayers);
    IFileManager::Get().MakeDirectory(*(OutDir / TEXT("frames")), true);
    UE_LOG(LogFirebird, Display, TEXT("FB_AUTO start scenario=%s out=%s frames=%d"), *Scenario, *OutDir, bFrames ? 1 : 0);
}

TStatId UFirebirdAutomation::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UFirebirdAutomation, STATGROUP_Tickables); }

bool UFirebirdAutomation::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
    return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UFirebirdAutomation::Shot(const FString& Name)
{
    const FString Path = OutDir / (Name + TEXT(".png"));
    // a key shot and a video frame can't both be requested in one frame; the key shot wins
    FScreenshotRequest::RequestScreenshot(Path, true, false);
    bShotTaken = true;
    if (bFrames)
        VideoKeys.Add(FString::Printf(TEXT("[%d, \"%s\"]"), Frame, *Name));
    Shots.Add(Name);
    UE_LOG(LogFirebird, Display, TEXT("FB_SHOT %s"), *Path);
}

void UFirebirdAutomation::Proof(const FString& Key, bool bOk, const FString& Detail)
{
    bAllOk &= bOk;
    Proofs.Add(FString::Printf(TEXT("    \"%s\": { \"ok\": %s, \"detail\": \"%s\" }"), *Key, bOk ? TEXT("true") : TEXT("false"), *Detail.Replace(TEXT("\""), TEXT("'"))));
    UE_LOG(LogFirebird, Display, TEXT("FB_PROOF %s %s %s"), *Key, bOk ? TEXT("PASS") : TEXT("FAIL"), *Detail);
}

void UFirebirdAutomation::Next(int32 To)
{
    if (const AFirebirdCharacter* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0)))
        UE_LOG(LogFirebird, Display, TEXT("FB_AUTO stage %d -> %d at t=%.2f x=%.0f z=%.0f"), Stage, To, TotalT, P->GetActorLocation().X, P->GetActorLocation().Z);
    Stage = To;
    StageT = 0.f;
}

AHollow* UFirebirdAutomation::HollowAt(int32 Index) const
{
    for (TActorIterator<AFBRange> It(GetWorld()); It; ++It)
        if (It->Hollows.IsValidIndex(Index) && IsValid(It->Hollows[Index]) && It->Hollows[Index]->IsAlive()) return It->Hollows[Index];
    return nullptr;
}

void UFirebirdAutomation::AimAt(AFirebirdCharacter* P, const FVector& Target)
{
    if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
    {
        FRotator R = (Target - P->Camera->GetComponentLocation()).Rotation();
        R.Roll = 0.f;
        PC->SetControlRotation(R);
    }
}

void UFirebirdAutomation::Finish()
{
    GRanThisProcess = true;
    FString Json = TEXT("{\n");
    Json += FString::Printf(TEXT("  \"scenario\": \"%s\",\n  \"all_ok\": %s,\n  \"seconds\": %.2f,\n  \"frames\": %d,\n"), *Scenario, bAllOk ? TEXT("true") : TEXT("false"), TotalT, Frame);
    if (bFrames)
        Json += TEXT("  \"video_keys\": [") + FString::Join(VideoKeys, TEXT(", ")) + TEXT("],\n");
    Json += TEXT("  \"proofs\": {\n") + FString::Join(Proofs, TEXT(",\n")) + TEXT("\n  },\n");
    Json += Shots.IsEmpty() ? TEXT("  \"shots\": []\n}\n") :
        TEXT("  \"shots\": [\"") + FString::Join(Shots, TEXT("\", \"")) + TEXT("\"]\n}\n");
    FFileHelper::SaveStringToFile(Json, *(OutDir / TEXT("summary.json")));
    UE_LOG(LogFirebird, Display, TEXT("FB_AUTO done all_ok=%d"), bAllOk ? 1 : 0);
    // let the last shot write, then quit; a co-op host lingers so every player hears ARENA CLEAR first
    FinishT = (GetWorld()->GetNetMode() == NM_ListenServer) ? 8.f : 1.f;
}

// The sidearm, held still in front of a Hollow so a person can judge it: at the hip, down the
// sights, the frame it fires (from the sights and from the hip), the reload (tipped over, then
// spinning), reloaded, and a punch. It checks that the cylinder counts down and refills and that
// aiming zooms. How it looks and feels is a person's call (R2); these pictures are for that.
void UFirebirdAutomation::TickGun(AFirebirdCharacter* P, float Dt)
{
    FFirebirdInput& I = P->Input;
    const bool bFirstFrame = StageT <= Dt * 1.5f;
    auto At = [&](float T) { return StageT >= T && StageT < T + Dt; };   // true on exactly one frame
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        It->bHoldFire = true;
        It->GetCharacterMovement()->DisableMovement();
    }
    I.Move = FVector2D::ZeroVector;
    I.bFirePressed = I.bReload = I.bFist = I.bAimHeld = false;
    I.bFireHeld = false;
    switch (Stage)
    {
    case 0:
        if (bFirstFrame)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            P->TeleportOwned(FVector(6450, 0, 100), 0);
        }
        if (AHollow* H = HollowAt(0)) AimAt(P, H->GetActorLocation() + FVector(0, 0, 30));
        if (StageT > 4.f) { Shot(TEXT("01-hip")); Next(1); }
        break;
    case 1:
        I.bAimHeld = true;
        if (StageT > 0.8f)
        {
            Shot(TEXT("02-aim"));
            Proof(TEXT("aim_zooms"), P->AimBlend > 0.9f, FString::Printf(TEXT("aim blend %.2f"), P->AimBlend));
            Next(2);
        }
        break;
    case 2:
        I.bAimHeld = true;
        if (At(0.1f)) I.bFirePressed = true;
        if (At(0.1f + 2.f * Dt)) Shot(TEXT("03-fire-aimed"));
        if (StageT > 0.8f) Next(3);
        break;
    case 3:
        if (At(0.4f)) I.bFirePressed = true;
        if (At(0.8f)) I.bFirePressed = true;
        if (At(0.8f + 2.f * Dt)) Shot(TEXT("04-fire-hip"));
        if (StageT > 1.4f)
        {
            Proof(TEXT("cylinder_counts_down"), P->Drum == P->DrumSize - 3, FString::Printf(TEXT("%d of %d left after 3 shots"), P->Drum, P->DrumSize));
            Next(4);
        }
        break;
    case 4:
        if (bFirstFrame) I.bReload = true;
        if (At(0.3f)) Shot(TEXT("05-reload-gate"));
        if (At(0.52f)) Shot(TEXT("06-reload-cases"));
        if (At(0.95f)) Shot(TEXT("06-reload-rounds"));
        if (At(1.25f)) Shot(TEXT("06-reload-shut"));
        if (StageT > 1.9f)
        {
            Shot(TEXT("07-reloaded"));
            Proof(TEXT("reload_refills"), P->Drum == P->DrumSize && !P->IsReloading(), FString::Printf(TEXT("%d of %d after reloading"), P->Drum, P->DrumSize));
            Next(5);
        }
        break;
    case 5:
        if (At(0.1f)) I.bFist = true;
        if (At(0.2f)) Shot(TEXT("08-fist"));
        if (StageT > 0.6f) Next(6);
        break;
    case 6:     // all six, then the whole reload in pictures: every case out, every cartridge in
        if (P->Drum > 0 && !P->IsReloading() && bEmptying) { if (FMath::Fmod(StageT, .3f) < Dt) I.bFirePressed = true; }
        else if (bEmptying) { bEmptying = false; StageT = 0.f; if (!P->IsReloading()) I.bReload = true; }
        else
        {
            const int32 N = FMath::FloorToInt(StageT / .15f);
            if (N > LoadShots && N <= 16) { LoadShots = N; Shot(*FString::Printf(TEXT("09-load-%02d"), N)); }
            if (StageT > 2.6f)
            {
                Proof(TEXT("loads_six"), P->Drum == P->DrumSize && !P->IsReloading(), FString::Printf(TEXT("%d of %d after a full reload"), P->Drum, P->DrumSize));
                Finish(); Next(200);
            }
        }
        break;
    default:
        break;
    }
}

void UFirebirdAutomation::Tick(float DeltaSeconds)
{
    if (!bActive) return;
    AFirebirdCharacter* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
    if (!P) return;
    bShotTaken = false;
    TotalT += DeltaSeconds;
    StageT += DeltaSeconds;
    if (FinishT >= 0.f)
    {
        FinishT -= DeltaSeconds;
        if (FinishT < 0.f) FPlatformMisc::RequestExit(false, TEXT("FBAuto"));
        return;
    }
    P->bAutoDriven = true;
    // Every scenario returns from a different branch. Request one frame
    // on the way out, leaving named stills in their own files. The video
    // encoder puts those back in order using the summary's video_keys.
    ON_SCOPE_EXIT
    {
        if (bFrames && !bShotTaken && FinishT < 0.f && !FScreenshotRequest::IsScreenshotRequested())
            FScreenshotRequest::RequestScreenshot(OutDir / FString::Printf(TEXT("frames/f_%05d.png"), Frame++), true, false);
    };
    const bool DeckLAN = Scenario == TEXT("hall") && FParse::Param(FCommandLine::Get(), TEXT("FBDeck"));
    if (Scenario == TEXT("deck") || (DeckLAN && GetWorld()->GetMapName().EndsWith(TEXT("L_Skylark"))))
    {
        // Use the actual menu actions. No artificial hits, scores or teleports.
        auto* S = UFirebirdSession::Get(P);
        auto* Hall = AFBHall::Get(GetWorld());
        auto* PC = Cast<APlayerController>(P->GetController());
        auto* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
        const bool Solo = GetWorld()->GetNetMode() == NM_Standalone;
        const bool Guest = GetWorld()->GetNetMode() == NM_Client;
        P->Input = FFirebirdInput();
        if (TotalT > 180.f)
        {
            Proof(TEXT("deck_timeout"), false, FString::Printf(TEXT("stage %d"), Stage));
            Finish();
            return;
        }
        if (!S || !Hud || TotalT < .8f) return;
        if (!DeckLAN && !GetWorld()->GetMapName().EndsWith(TEXT("L_Skylark")))
        {
            if (!Stage)
            {
                S->TownMode = 2;
                S->Activate("town_skylark");
                Next(90);
            }
            return;
        }
        if (!Hall || !Hall->OnSkylark()) return;
        AFirebirdCharacter* Other = nullptr;
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            if (*It != P) { Other = *It; break; }
        auto Choose = [&](FName Action, int32 To)
        {
            S->OpenPause();
            Hud->BuildMenuItems(S);
            const bool Offered = Hud->MenuItems.ContainsByPredicate([&](const auto& Row)
                { return Row.bEnabled && Row.Action == Action; });
            Proof(FString::Printf(TEXT("menu_%d"), Stage), Offered, Action.ToString());
            if (!Offered) { S->ClosePause(); Finish(); return; }
            S->Activate(Action);
            Next(To);
        };
        if (Stage == 0 && Hall->bPatrol && (Solo || Other))
        {
            Proof(TEXT("patrol"), !Hall->DuelLive(), TEXT("started on the Skylark"));
            Shot(TEXT("01-patrol"));
            Next(1);
        }
        else if (Stage == 1)
        {
            if (Solo) Choose("deck_bot", 5);
            else if (Guest)
            {
                if (Hall->DeckOffer) Choose("deck_stop", 2);
            }
            else if (Other)
            {
                if (P->AllyHintAt < 0.)
                {
                    static AFBHall::FDuelMind Approach;
                    bool Visible = false;
                    AimAt(P, AFBHall::SteerDuelist(P, Other, DeltaSeconds, 2, Approach, Visible));
                    P->Input.bFist = false;
                    P->Input.bFireHeld = Visible;
                }
                else
                {
                    Proof(TEXT("ally_hint"), P->ConfirmedHits == 0 && Other->Health == Other->MaxHealth,
                        TEXT("patrol shot, no friendly damage"));
                    Shot(TEXT("02-ally"));
                    Choose("deck_invite", 2);
                }
            }
        }
        else if (Stage == 2 && !Hall->DeckOffer && Hall->DeckSerial >= 2)
        {
            Proof(TEXT("declined"), Hall->bPatrol && !Hall->bDuel, TEXT("still allies"));
            Next(3);
        }
        else if (Stage == 3)
        {
            if (Guest && Hall->DeckOffer) Choose("deck_accept", 5);
            else if (!Guest && StageT > 1.f) Choose("deck_invite", 5);
        }
        else if (Stage == 5 && Hall->DuelLive() && Other)
        {
            Proof(TEXT("live"), Hall->bDeckDuel && !Hall->bPatrol && (!Solo || Other == Hall->Rival),
                  TEXT("duel after countdown"));
            Shot(TEXT("03-live"));
            Next(6);
        }
        else if (Stage == 6)
        {
            if (Hall->Winner > 0)
            {
                Proof(TEXT("won"), Hall->Winner <= 2, FString::Printf(TEXT("P%d won"), Hall->Winner));
                Shot(TEXT("04-winner"));
                Next(7);
            }
            else if (Hall->DuelLive() && Other && !Other->bDead && !P->bDead)
            {
                static AFBHall::FDuelMind Mind;
                bool Visible = false;
                FVector Look = AFBHall::SteerDuelist(P, Other, DeltaSeconds, Guest ? 2 : 3, Mind, Visible);
                // Give the guest a different approach. Two identical strafes can
                // leave both players circling opposite faces of the same cover.
                if (Guest && Visible)
                {
                    P->Input.Move.X *= -.45f;
                    P->Input.Move.Y = P->GetDistanceTo(Other) > 550.f ? .85f : 0.f;
                    P->Input.bAimHeld = true;
                }
                if (!Visible && DeckLAN)
                {
                    // Break off a fruitless chase and cross the open centre lane.
                    // Use movement inputs only, preserving cover and collisions.
                    const float Phase = FMath::Fmod(StageT + (Guest ? 4.f : 0.f), 10.f);
                    // On different decks the way is the stairs, so leave the route alone.
                    const bool SameDeck = FMath::Abs(P->GetActorLocation().Z - Other->GetActorLocation().Z) < 200.f;
                    if (SameDeck && Phase > 6.f && P->GetActorLocation().Size2D() > 240.f)
                    {
                        Look = FVector(0, Guest ? -120.f : 120.f, P->GetPawnViewLocation().Z);
                        P->Input.Move.Y = 1.f;
                        P->Input.Move.X = Guest ? -.35f : .35f;
                        P->Input.bJump = FMath::Fmod(Phase, 1.4f) < DeltaSeconds;
                    }
                }
                AimAt(P, Look);
                if (FMath::Fmod(StageT, 5.f) < DeltaSeconds)
                    UE_LOG(LogFirebird, Display, TEXT("FB_DECK t=%.0f me=%s other=%s sees=%d score=%d-%d ammo=%d sparks=%d"),
                        StageT, *P->GetActorLocation().ToCompactString(), *Other->GetActorLocation().ToCompactString(),
                        Visible ? 1 : 0, P->HallScore, Other->HallScore, P->Drum, P->Sparks);
            }
        }
        else if (Stage == 7 && Hall->bPatrol && StageT > 1.f && Hall->Winner < 0 && P->HallScore == 0)
        {
            Proof(TEXT("returned"), !Hall->bDuel && !Hall->bDeckDuel && !Hall->DeckOffer &&
                (Solo ? !Other : Other && Other->HallScore == 0), TEXT("free patrol on same map"));
            Shot(TEXT("05-return"));
            Next(8);
        }
        else if (Stage == 8 && StageT > (Guest ? .2f : 1.f)) Finish();
        return;
    }
    if (Scenario == TEXT("friends")) { TickFriends(P); return; }
    if (Scenario == TEXT("hall") || Scenario == TEXT("solo") || Scenario == TEXT("rival"))
    {
        auto* S = UFirebirdSession::Get(P);
        auto* Hall = AFBHall::Get(GetWorld());
        const bool Mission = FParse::Param(FCommandLine::Get(), TEXT("FBFurnace"));
        const bool Horde = FParse::Param(FCommandLine::Get(), TEXT("FBHorde"));
        const bool Arena = FParse::Param(FCommandLine::Get(), TEXT("FBArena"));
        const bool Duel = Arena || FParse::Param(FCommandLine::Get(), TEXT("FBDuel"));
        const bool Rival = Scenario == TEXT("rival");
        const bool Rush = Rival || FParse::Param(FCommandLine::Get(), TEXT("FBRush"));
        const bool Guest = FParse::Param(FCommandLine::Get(), TEXT("FBGuest"));
        const bool Solo = Rival || Scenario == TEXT("solo");
        FString Town;   // -FBTown=day, fire or ash: the same round, played in the golden town
        FParse::Value(FCommandLine::Get(), TEXT("FBTown="), Town);
        if (DeckLAN && S && S->Mode == EFirebirdSessionMode::Menu) S->TownMode = 2;
        if (Solo && S && TotalT > 1.f && !Hall && !S->bSoloHall)
        {
            if (Mission || Horde) S->Activate(Mission ? "solo_furnace" : "solo_horde");
            else if (!Town.IsEmpty()) S->Activate(FName(TEXT("town_") + Town));
            else if (!Rival) S->Activate("play");
            else if (Duel && S->Screen == EFirebirdScreen::Main) { S->Activate("duel"); Next(9); }
            else if (Duel && S->Screen == EFirebirdScreen::Duel)
            {
                if (StageT > .7f) { Shot(TEXT("00-duel")); S->Activate("duel_ai"); Next(10); }
            }
            else if (!Duel && S->Screen != EFirebirdScreen::Rival) { S->Activate("rival"); Next(10); }
            else if (StageT > .7f) { Shot(TEXT("01-rival")); S->Activate("veteran"); }
            return;
        }
        if (TotalT > (Town.IsEmpty() ? 140.f : Town == TEXT("march") ? 600.f : 280.f))
        {
            Proof(TEXT("round_finished"), false, TEXT("timeout"));
            Finish();
            return;
        }
        if (S && S->Mode == EFirebirdSessionMode::Menu && TotalT > 1.f)
        {
            if (Stage == 0) { S->Activate(!Town.IsEmpty() && !Guest ? "town_lan" : (Mission || Horde || Arena) && !Guest ? "foundry" : Duel && !Guest ? "duel" : "multiplayer"); Next(1); return; }
            auto* PC = Cast<APlayerController>(P->GetController());
            auto* HUD = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
            if (!HUD || StageT < .5f) return;
            if (FParse::Param(FCommandLine::Get(), TEXT("nullrhi"))) HUD->BuildMenuItems(S);
            const bool Private = FParse::Param(FCommandLine::Get(), TEXT("FBPrivate"));
            auto Type = [this](const FString& Text)
            {
                auto* View = GetWorld()->GetGameViewport();
                if (View) for (TCHAR Ch : Text) View->InputChar(View->Viewport, 0, Ch);
            };
            if (!Guest && S->Screen == EFirebirdScreen::HostSetup)
            {
                if (Stage == 2)
                {
                    S->Activate("start_room");
                    Proof(TEXT("requires_name"), S->Mode == EFirebirdSessionMode::Menu && !S->Status.IsEmpty(), S->Status);
                    Type(TEXT("Dawn SquadX\b"));
                    Proof(TEXT("name_entry"), S->RoomName == TEXT("Dawn Squad"), S->RoomName);
                    S->SelectedItem = 1;
                    if (Private) S->Activate("privacy");
                    Next(3);
                    return;
                }
                if (Stage == 3) { Shot(TEXT("02-setup")); Next(4); return; }
                FString Place;     // -FBPlace=/Game/Firebird/Maps/L_Solstice: the same mode on another map
                if (FParse::Value(FCommandLine::Get(), TEXT("FBPlace="), Place)) S->Place = Place;
                S->Activate("start_room");
                if (Private) FFileHelper::SaveStringToFile(S->InviteCode, *(OutDir / TEXT("invite.txt")));
                return;
            }
            if (Guest && Private)
            {
                if (Stage == 1)
                {
                    if (StageT < 3.f) return;
                    Proof(TEXT("unlisted"), !S->Rooms().ContainsByPredicate([](const FFirebirdLanRoom& R){return R.Host == TEXT("Dawn Squad");}), TEXT("private room absent from Play LAN"));
                    S->Activate("enter_code");
                    Next(2);
                    return;
                }
                if (Stage == 2)
                {
                    Type(TEXT("00000000"));
                    S->Activate("join_code");
                    Next(3);
                    return;
                }
                if (Stage == 3)
                {
                    Proof(TEXT("wrong_code"), S->Status.Contains(TEXT("No game found")), S->Status);
                    FString Code;
                    FFileHelper::LoadFileToString(Code, *(OutDir / TEXT("../host/invite.txt")));
                    S->Activate("enter_code");
                    Type(Code.ToLower());
                    Next(4);
                    return;
                }
                if (Stage == 4) { Shot(TEXT("02-code")); Next(5); return; }
                S->Activate("join_code");
                return;
            }
            const FName Action = Guest ? FName("join") : Mission ? FName("furnace") : Horde ? FName("horde") : Arena ? FName("arena") : Duel ? FName("host_duel") : Rush ? FName("rush") : !Town.IsEmpty() ? FName(TEXT("host_town_") + Town) : FName("host");
            for (const auto& Item : HUD->MenuItems)
            {
                if (Item.Action != Action || !Item.bEnabled) continue;
                if (Guest && !Item.Value.Contains(DeckLAN ? TEXT("FREE PATROL") : Town == TEXT("march") ? TEXT("TOWN MISSION") : Mission ? TEXT("MISSION") : Horde ? TEXT("ZOMBIES") : Arena ? TEXT("FFA") : Duel ? TEXT("DUEL") : Rush ? TEXT("RUSH") : TEXT("SIEGE"))) continue;
                UE_LOG(LogFirebird, Display, TEXT("FB_AUTO pick %s %s"), *Item.Label, *Item.Value);
                if (Stage == 1) { Shot(TEXT("01-lan")); Next(6); return; }
                if (Guest) Proof(TEXT("named_game"), Item.Label.Contains(TEXT("Dawn Squad")), Item.Label);
                S->Activate(Action, Item.Room);
                if (!Guest) Next(2);
                return;
            }
        }
        if (!Hall || Hall->bWaiting) return;
        P->Input = FFirebirdInput();
        if (Solo && FParse::Param(FCommandLine::Get(), TEXT("FBQuay")))
        {
            TickQuay(P, Hall);
            return;
        }
        if (Solo && FParse::Param(FCommandLine::Get(), TEXT("FBMarketPass")))
        {
            // Enter from Story with actual player input. No fixture enemy,
            // direct damage, teleport, time scaling or changes to AI.
            if (!Hall->bMarch || TotalT > 35.f)
            {
                Proof(TEXT("market_route"), false, FString::Printf(TEXT("step=%d at %s"), Hall->Step, *P->GetActorLocation().ToCompactString()));
                Finish();
                return;
            }
            if (Hall->Step >= 2)
            {
                Proof(TEXT("market_route"), Shots.Contains(TEXT("market-skid")) && P->HallScore > 0 && !P->bDead &&
                    !Hall->bLaneSafe && Hall->Left == Hall->Stop().Foes,
                    FString::Printf(TEXT("step=%d score=%d"), Hall->Step, P->HallScore));
                Shot(TEXT("market-clear"));
                Finish();
                return;
            }
            for (TActorIterator<AFBHound> It(GetWorld()); It; ++It)
            {
                if (!It->IsAlive()) continue;
                if (!Shots.Contains(TEXT("market-approach")))
                {
                    Proof(TEXT("market_opener"), Hall->Step == 1 && Hall->Left == 1 && P->WeaponKind() == 0,
                        FString::Printf(TEXT("hound, left=%d weapon=%d"), Hall->Left, P->WeaponKind()));
                    Shot(TEXT("market-approach"));
                }
                const double Distance = P->GetDistanceTo(*It);
                const auto* Mesh = It->GetMesh();
                const FVector Joint = FMath::Lerp(Mesh->GetBoneLocation(TEXT("fore_lower_R")), Mesh->GetBoneLocation(TEXT("fore_foot_R")), .25);
                if (P->Drum == 6)
                {
                    AimAt(P, Joint);
                    // Exercise two coincident local ping overlays while
                    // the radio and the distance plaque are both visible.
                    if (Distance < 850. && !Shots.Contains(TEXT("market-pings")))
                    {
                        if (auto* PC = Cast<APlayerController>(P->GetController()))
                            if (auto* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                            {
                                Hud->ShowPing(Joint, TEXT("HOUND"), true, 1);
                                Hud->ShowPing(Joint, TEXT("HERE"), false, 2);
                                Shot(TEXT("market-pings"));
                            }
                    }
                    P->Input.Move.Y = Distance > 900. ? .52f : 0.f;
                    P->Input.bAimHeld = Distance < 1400.;
                    P->Input.bFirePressed = It->State == EHollowState::Windup && It->WindupT >= .1f;
                    if (P->Input.bFirePressed) Shot(TEXT("market-sights"));
                }
                else
                {
                    AimAt(P, It->GetActorLocation());
                    if (!Shots.Contains(TEXT("market-hit")))
                    {
                        Proof(TEXT("market_leg"), !It->DamagedJoint().IsNone() && P->Drum == 5 && It->ImpactMarkCount() == 1, It->DamagedJoint().ToString());
                        Shot(TEXT("market-hit"));
                    }
                    if (!Shots.Contains(TEXT("market-paving")))
                        for (TActorIterator<AFBFx> Fx(GetWorld()); Fx; ++Fx)
                            if (Fx->HasBounced() && FMath::Abs(Fx->GetActorLocation().Z) < 22.)
                            {
                                Shot(TEXT("market-paving"));
                                break;
                            }
                    if (It->State == EHollowState::Windup && It->WindupT > AFBHound::LockAt && !Shots.Contains(TEXT("market-lock")))
                    {
                        P->Input.Move.X = 1.f;
                        P->Input.bDash = true;
                        Shot(TEXT("market-lock"));
                    }
                    if (It->GetVelocity().Size2D() > 950. && !Shots.Contains(TEXT("market-charge")))
                    {
                        const double Speed = It->GetVelocity().Size2D();
                        Proof(TEXT("market_thrust"), FMath::IsNearlyEqual(Speed, 1320.f, 15.f), FString::Printf(TEXT("%.1f cm/s"), Speed));
                        Shot(TEXT("market-charge"));
                    }
                    if (It->IsCracked() && !Shots.Contains(TEXT("market-skid")))
                    {
                        Proof(TEXT("market_sparks"), Shots.Contains(TEXT("market-paving")), TEXT("brass reflected at street height"));
                        Proof(TEXT("market_dodge"), Shots.Contains(TEXT("market-charge")) && P->Health == P->MaxHealth, FString::Printf(TEXT("health %.0f"), float(P->Health)));
                        Shot(TEXT("market-skid"));
                    }
                    else if (Shots.Contains(TEXT("market-skid"))) P->Input.bFireHeld = true;
                }
                return;
            }
            AimAt(P, FVector(-10000, -185, 150));
            P->Input.Move.Y = .85f;
            return;
        }
        TickCarry(P, Hall);
        if ((Mission || Horde || Arena) && Hall->Wave == 1 && Stage == 0 && Hall->Countdown == 0)
        {
            Shot(TEXT("02-map"));
            Next(10);
        }
        if (Duel && Stage != 99)
        {
            if (Hall->Winner > 0)
            {
                if (Guest && Hall->Countdown >= 10 && P->HallScore < Hall->TagGoal()) return;
                Proof(TEXT("mode"), Hall->bDuel && !Hall->bRush && !Hall->Titan && Hall->bArena == Arena && (!Arena || GetWorld()->GetMapName().EndsWith(TEXT("L_CinderYard")) || GetWorld()->GetMapName().EndsWith(TEXT("L_Solstice"))), Arena ? TEXT("arena") : TEXT("duel"));
                const bool bSelf = FParse::Param(FCommandLine::Get(), TEXT("FBSelf"));
                Proof(TEXT("round_finished"), bSelf ? Hall->Winner > 0 : Hall->Winner == 2,
                    FString::Printf(TEXT("winner=%d"),Hall->Winner));
                if (bSelf) Proof(TEXT("self_play"), SelfFirstSight >= 0.f,
                    FString::Printf(TEXT("first sight %.1f s, saw each other %.0f s, my stuck %.0f s, score %d-%d, %.0f s"),
                        SelfFirstSight, SelfSeen, SelfStuck, P->HallScore, Hall->Rival ? Hall->Rival->HallScore : -1, TotalT - SelfLiveAt));
                Proof(TEXT("player_joined"), GetWorld()->GetNetMode() == (Solo ? NM_Standalone : Guest ? NM_Client : NM_ListenServer),
                    FString::Printf(TEXT("P%d score=%d hits=%d"), P->PlayerIndex+1,P->HallScore,P->ConfirmedHits));
                if (Rival) Proof(TEXT("ai_scores"), Hall->Rival && Hall->Rival->HallScore == AFBHall::DuelGoal, TEXT("AI wins by tags"));
                if (Guest) Proof(TEXT("guest_scores"), P->HallScore == Hall->TagGoal() && P->ConfirmedHits > 0, TEXT("guest tags host"));
                Shot(TEXT("03-result"));
                if (Solo) Next(99);
                else Finish();
                return;
            }
            // -FBSelf: the player's seat uses the rival's own head, so the game plays itself
            if (!Guest && FParse::Param(FCommandLine::Get(), TEXT("FBSelf")) && Hall->DuelLive() && IsValid(Hall->Rival) && !P->bDead)
            {
                static AFBHall::FDuelMind Mind;
                bool bSees = false;
                AimAt(P, AFBHall::SteerDuelist(P, Hall->Rival, DeltaSeconds, 2, Mind, bSees));
                SelfSeen += bSees ? DeltaSeconds : 0.f;
                if (bSees && SelfFirstSight < 0.f) SelfFirstSight = TotalT - SelfLiveAt;
                if (SelfLiveAt < 0.f) SelfLiveAt = TotalT;
                if (Mind.Stuck > 1.5f) SelfStuck += DeltaSeconds;
                SelfLogT += DeltaSeconds;
                if (SelfLogT > 2.f)
                {
                    SelfLogT = 0.f;
                    const FVector A = P->GetActorLocation(), B = Hall->Rival->GetActorLocation();
                    UE_LOG(LogFirebird, Display, TEXT("FB_SELF t=%.0f me=(%.0f,%.0f,%.0f) rival=(%.0f,%.0f,%.0f) sees=%d score=%d-%d stuck=%.1f"),
                        TotalT, A.X, A.Y, A.Z, B.X, B.Y, B.Z, bSees ? 1 : 0, P->HallScore, Hall->Rival->HallScore, Mind.Stuck);
                }
                if (FMath::Fmod(TotalT, 15.f) < DeltaSeconds) Shot(FString::Printf(TEXT("self-%03.0f"), TotalT));
                return;
            }
            if (Guest && Hall->DuelLive())
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                    if (*It != P && !It->bDead)
                    {
                        if (!P->GetController()->LineOfSightTo(*It))      // comebacks are out of sight now (FBRespawn.cpp): go and look
                        {
                            FVector To = It->GetActorLocation();
                            bool bPath = false;
                            if (UNavigationPath* Way = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), P->GetActorLocation(), To - FVector(0, 0, 90), P))
                                for (int32 k = 1; k < Way->PathPoints.Num() && !bPath; ++k)
                                    if (FVector::Dist2D(Way->PathPoints[k], P->GetActorLocation()) > 70.f) { To = Way->PathPoints[k] + FVector(0, 0, 130); bPath = true; }
                            AimAt(P, To);
                            P->Input.Move.Y = .9f;
                            P->Input.Move.X = bPath ? 0.f : FMath::Sin(TotalT * .8f) * .8f;      // no map of the floor: sway round what is in the way
                            P->Input.bJump = !bPath && FMath::Fmod(TotalT, 2.f) < DeltaSeconds;
                            continue;
                        }
                        AimAt(P,It->GetActorLocation()+FVector(0,0,20));
                        P->Input.bFireHeld = P->Input.bAimHeld = true;
                        // -FBTinder: open with a bomb whenever one is ready and the rival is close (proves bombs hurt rivals)
                        if (FParse::Param(FCommandLine::Get(), TEXT("FBTinder")) && P->GetDistanceTo(*It) < 900.f && P->TinderCooldown <= 0.f)
                        {
                            P->Input.bThrow = true;
                            P->Input.bFireHeld = false;
                        }
                        P->Input.Move.Y = P->GetDistanceTo(*It)>650 ? .7f : 0.f;
                    }
            return;
        }
        if (Stage == 99)
        {
            if (Hall->Winner < 0 && (Hall->bMarch ? Hall->Step == 0 : Hall->Wave == 1))
            {
                Proof(TEXT("replay"), !Hall->bFinale && !Hall->Titan && !Hall->ReleasedBy && !P->HallScore && !P->Blessings && !P->BellHits,TEXT("fresh wave, score and blessings reset"));
                Finish();
            }
            return;
        }
        if (Hall->Winner >= 0)
        {
            if (Mission || Horde)
            {
                Proof(TEXT("mode"), GetWorld()->GetMapName().EndsWith(TEXT("L_Furnace")) && Mission == Hall->bMission && Horde == Hall->bHorde && !Hall->Titan, Mission ? TEXT("mission") : TEXT("horde"));
                Proof(TEXT("round_finished"), Hall->Winner==0 && (Mission ? Hall->Wave==3 && Hall->Charge==100 : Hall->Wave==AFBHall::HordeWaves),
                    FString::Printf(TEXT("winner=%d wave=%d"),Hall->Winner,Hall->Wave));
                Proof(TEXT("player_joined"), GetWorld()->GetNetMode()==(Solo ? NM_Standalone : Guest ? NM_Client : NM_ListenServer),
                    FString::Printf(TEXT("P%d score=%d hits=%d"),P->PlayerIndex+1,P->HallScore,P->ConfirmedHits));
                Shot(TEXT("03-result"));
                if (Solo) Next(99);
                else Finish();
                return;
            }
            // The winning seat and its pawn's score replicate separately.
            if (Rush && Guest && Hall->Winner == P->PlayerIndex+1 && P->HallScore < AFBHall::Goal && Hall->Countdown >= 10) return;
            if (Rival)
            {
                Proof(TEXT("ai_scores"), Hall->Rival && Hall->Rival->HallScore == AFBHall::Goal && Hall->Winner == 2,
                    FString::Printf(TEXT("AI score %d"),Hall->Rival ? Hall->Rival->HallScore : -1));
            }
            if (Town == TEXT("march")) Proof(TEXT("mission"), Hall->bMarch && Hall->Step == AFBHall::Stops().Num(), FString::Printf(TEXT("%d legs, %.0f s"), Hall->Step, TotalT));
            if (!Rush)
            {
                Proof(TEXT("titan_fan"),bSawFan,TEXT("fan emitted"));
                Proof(TEXT("titan_pulse"),bSawPulse,TEXT("ring expanded"));
                Proof(TEXT("titan_freed"),bSawGold && Hall->ReleasedBy > 0,FString::Printf(TEXT("P%d"),Hall->ReleasedBy));
                const bool Valid = Guest ? P->Rank(3)==2 && P->Rank(2)==1 && P->RescueHealth()==40.f :
                    P->Rank(1)==2 && P->Rank(2)==1 && (P->WeaponKind() || P->Held[0].Rarity || FMath::IsNearlyEqual(P->LoadDuration(),1.7f,.001f));   // 2.1 less two upgrades: the sixgun's
                Proof(TEXT("blessings"),Valid && P->BellDuration()==6.f,FString::Printf(TEXT("caster=%d bell=%d heart=%d"),P->Rank(1),P->Rank(2),P->Rank(3)));
                Proof(TEXT("bell"),P->BellHits>0,FString::Printf(TEXT("bell hits=%d"),P->BellHits));
            }
            ProveCarry(P);
            if (!Town.IsEmpty()) Proof(TEXT("town"), AFBHall::IsTown(GetWorld()), GetWorld()->GetMapName());
            Proof(TEXT("mode"), Hall->bRush == Rush, Rush ? TEXT("rush") : TEXT("siege"));
            Proof(TEXT("round_finished"), Rush ? Hall->Winner > 0 : Hall->Winner == 0 && Hall->Wave == AFBHall::Waves,
                FString::Printf(TEXT("winner=%d wave=%d"), Hall->Winner, Hall->Wave));
            Proof(TEXT("player_joined"), GetWorld()->GetNetMode() == (Solo ? NM_Standalone : Guest ? NM_Client : NM_ListenServer),
                FString::Printf(TEXT("P%d score=%d hits=%d"), P->PlayerIndex+1,P->HallScore,P->ConfirmedHits));
            Shot(TEXT("03-result"));
            if (Solo) Next(99);
            else Finish();
            return;
        }
        if (Mission && Hall->Wave && !Hall->Countdown && Hall->Charge < 100)
        {
            AimAt(P,Hall->Beacon()+FVector(0,0,110));
            if (FVector::Dist2D(P->GetActorLocation(),Hall->Beacon())>110) P->Input.Move.Y = .78f;
            if (!Guest || Solo) return;
        }
        if (Rival && P->HallScore >= 3) return; // Leave the rest to the AI. No help or free points.
        if (!Rush && Hall->OffersBlessing())
        {
            if (Hall->Wave==1 && PickedWave==0 && Hall->Countdown<=8)
            {
                Shot(TEXT("06-blessings"));
                PickedWave=-1;
            }
            if (PickedWave != Hall->Wave && Hall->Countdown <= 7)
            {
                PickedWave = Hall->Wave;
                P->Server_Blessing(PickedWave,PickedWave==2 ? 2 : Guest ? 3 : 1);
                P->Server_Blessing(PickedWave,2); // A second choice cannot override the first.
            }
            return;
        }
        if (Hall->Liftable() && !P->bDead)       // a friend is down: go and stand by them until they are up (FBRespawn.cpp)
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                if (*It != P && It->bDead && Hall->Holding(It->PlayerIndex) && P->GetDistanceTo(*It) < 3000.f)
                {
                    AimAt(P, It->GetActorLocation() + FVector(0, 0, 40));
                    if (FVector::Dist2D(P->GetActorLocation(), It->GetActorLocation()) > 110.f) P->Input.Move.Y = .9f;
                    return;
                }
        AHollow* Best = nullptr;
        double Near = 1.e9;
        if (auto* Boss = Hall->Titan; IsValid(Boss) && Boss->IsAlive())
        {
            const float D = FVector::Dist2D(P->GetActorLocation(),Boss->GetActorLocation());
            const FVector Chest = Boss->GetActorLocation()+FVector(0,0,64);
            AimAt(P,Chest);
            // A controller can see the Titan's head over the waystone while
            // the center of the shell is still hidden. Move out of the aisle.
            const FVector Eye = P->GetActorLocation()+FVector(0,0,65);
            FCollisionObjectQueryParams Cover;
            Cover.AddObjectTypesToQuery(ECC_WorldStatic);
            Cover.AddObjectTypesToQuery(ECC_WorldDynamic);
            FCollisionQueryParams Sight(SCENE_QUERY_STAT(FBTitanSight),false,P);
            Sight.AddIgnoredActor(Boss);
            const bool Blocked = GetWorld()->LineTraceTestByObjectType(Eye,Chest,Cover,Sight);
            if (!bSawFan && Boss->Fans) { bSawFan = true; Shot(TEXT("03-titan")); }
            if (Boss->PulseAt >= 0)
            {
                const float Reach = D - Boss->Radius();
                if (!bSawPulse && Boss->Radius() > 230) { bSawPulse = true; Shot(TEXT("04-pulse")); }
                P->Input.bJump = Reach > 0 && Reach < AForgeTitan::PulseSpeed*.3f;
            }
            if (Boss->IsCracked())
            {
                if (!bSawGold)
                {
                    if (Boss->BossKind == EFBGiantBoss::ForgeTitan)
                        Proof(TEXT("forge_counter"),Boss->bForgeCountered && Boss->Pulses>0 && Boss->Fans>=2,
                            FString::Printf(TEXT("%d fans and %d rings before gold"),Boss->Fans,Boss->Pulses));
                    bSawGold = true;
                    Shot(TEXT("05-gold"));
                }
                if (D > 210) P->Input.Move.Y = Blocked ? .35f : 1.f;
                if (Blocked) P->Input.Move.X = Guest ? -.85f : .85f;
                AimAt(P,Boss->GetActorLocation());
                P->Input.bFist = D < 270;
            }
            else if (!Blocked && (D < 900.f || Boss->PulseAt >= 0))
            {
                P->Input.bFireHeld = Boss->LifeFraction > .5f || bSawPulse;
            }
            else { P->Input.Move.Y = Blocked ? .25f : .8f; P->Input.Move.X = Guest ? -.75f : .75f; }
            if (!Town.IsEmpty() && (Blocked || D >= 900.f))     // carts and crates stand in the way out here
            {
                P->Input.Move = FVector2D(FMath::Sin(TotalT * .7f) * .95f, .6f);
                P->Input.bJump |= FMath::Fmod(TotalT, 1.5f) < DeltaSeconds;
            }
            return;
        }
        for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        {
            const double Dist = P->GetDistanceTo(*It);
            if (It->IsAlive() && Dist < Near && P->GetController()->LineOfSightTo(*It))
                { Near = Dist; Best = *It; }
        }
        if (Hall->bMarch && FMath::Fmod(TotalT, 3.f) < DeltaSeconds)
            UE_LOG(LogFirebird, Display, TEXT("FB_EVENT bot t=%.0f leg=%d left=%d at=%s foe=%s near=%.0f sparks=%d dead=%d yaw=%.0f"), TotalT, Hall->Step, Hall->Left,
                *P->GetActorLocation().ToCompactString(), Best ? *Best->GetActorLocation().ToCompactString() : TEXT("none"), Near, P->Sparks, P->bDead, P->GetControlRotation().Yaw);
        if (Best)
        {
            AimAt(P,Best->GetActorLocation()+FVector(0,0,22));
            if (!Rush && P->BellRemaining() <= 0 && Near < 920 && !Best->IsCracked())
                P->Input.bBell = true;
            if (!bShotBell && P->BellAnim > .48f && P->BellAnim < .65f)
            {
                Shot(TEXT("07-bell"));
                bShotBell = true;
            }
            // Leave the waystone's shadow and close on a retreating Bellkeeper.
            const bool CloseIn = Near > 780 || P->Sparks == 0 || Best->IsCracked();
            if (Horde) { P->Input.bAimHeld = true; P->Input.bFireHeld = true; }
            if (!Horde && CloseIn && Near>200) P->Input.Move.Y = .77f;
            if (!Horde && Near > 300) P->Input.Move.X = Guest ? -.48f : .48f;
            if (P->ReleaseTarget()) P->Input.bFist = true;
            else P->Input.bFireHeld = true;
            if ((Stage == 0 || Stage == 10) && P->ConfirmedHits >= 2) { Shot(TEXT("02-fight")); Next(1); }
        }
        else if ((Hall->Wave || Hall->bMarch) && !Hall->Countdown)
        {
            FVector To(0,0,120);
            double Best2At = 1.e9;
            if (!Town.IsEmpty())        // a big place: go to the nearest one, round whatever is in the way
            {
                double& Best2 = Best2At;
                for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
                    if (It->IsAlive() && P->GetDistanceTo(*It) < Best2) { Best2 = P->GetDistanceTo(*It); To = It->GetActorLocation(); }
            }
            if (Hall->bMarch && (!Hall->Left || Best2At > 2300.f))      // nobody near: walk the road east, round the fountain
            {
                To = Hall->Beacon() + FVector(0, 0, 100);
            }
            // in the town, walk round corners like a person: the ground the enemies use knows the way
            bool bPath = false;
            if (!Town.IsEmpty())
                if (UNavigationPath* Way = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), P->GetActorLocation(), To - FVector(0, 0, 90), P))
                    for (int32 k = 1; k < Way->PathPoints.Num() && !bPath; ++k)
                        if (FVector::Dist2D(Way->PathPoints[k], P->GetActorLocation()) > 70.f) { To = Way->PathPoints[k] + FVector(0, 0, 130); bPath = true; }
            AimAt(P,To);
            if (Hall->bMarch) P->Input.bJump = FMath::Fmod(TotalT, 2.6f) < DeltaSeconds;
            P->Input.Move.Y = .7f;
            P->Input.Move.X = Town.IsEmpty() ? .45f : bPath ? 0.f : FMath::Sin(TotalT * .8f) * .8f;
        }
        return;
    }
    if (Scenario == TEXT("controller"))
    {
        TickController(P);
        return;
    }
    if (Scenario == TEXT("frontend"))
    {
        TickFrontend(P);
        return;
    }
    if (Scenario == TEXT("gun"))
    {
        TickGun(P, DeltaSeconds);
        return;
    }
    if (Scenario == TEXT("row"))
    {
        P->Input = FFirebirdInput();
        AFBBellRow* Row = AFBBellRow::Get(GetWorld());
        if (TotalT > 14.f)
        {
            Proof(TEXT("finish_row"), false, FString::Printf(TEXT("stage=%d shots=%d"), Stage, Row ? Row->Shots : -1));
            Finish();
            return;
        }
        if (!Row)
        {
            if (Stage == 0 && StageT > .5f)
            {
                auto* S = UFirebirdSession::Get(P);
                S->Activate("quick_play");
                S->Activate("foundry");
                Next(1);
            }
            else if (Stage == 1 && StageT > .5f)
            {
                auto* PC = Cast<APlayerController>(P->GetController());
                auto* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
                if (Hud && FParse::Param(FCommandLine::Get(), TEXT("nullrhi"))) Hud->BuildMenuItems(UFirebirdSession::Get(P));
                if (!Hud || Hud->MenuItems.IsEmpty() || Hud->MenuItems[0].Label != TEXT("BELLFOUNDERS' ROW") ||
                    Hud->MenuItems[0].Action != TEXT("solo_row"))
                {
                    Proof(TEXT("mission_menu"), false, TEXT("missing solo duel"));
                    Finish();
                    return;
                }
                Shot(TEXT("00-mission"));
                Next(2);
            }
            else if (Stage == 2 && StageT > .15f)
            {
                UFirebirdSession::Get(P)->Activate("solo_row");
                Next(3);
            }
            return;
        }
        AFBWickman* Man = Row->Wickman;
        if (Row->Victory > .75f)
        {
            Proof(TEXT("release"), Row->bReleased && Row->bParried && Row->Banked == INDEX_NONE &&
                Row->Shots == 1 && P->Releases == 1, FString::Printf(TEXT("%d shots, %d releases"), Row->Shots, P->Releases));
            Shot(TEXT("06-return"));
            Finish();
            return;
        }
        if (!IsValid(Man) || !Man->IsAlive()) return;
        switch (Stage)
        {
        case 0:
            if (Row->Elapsed < .95f) break;
            Proof(TEXT("street"), Row->LampParts() == 6 && !AFBHall::Get(GetWorld()) && P->Drum == 6 &&
                P->WeaponKind() == 0 && FMath::Abs(P->GetActorLocation().X + 990) < 50, GetWorld()->GetMapName());
            Shot(TEXT("01-row"));
            Next(1);
            break;
        case 1:
            if (Man->HoldsEmber() && Man->bCommitted)
            {
                Proof(TEXT("locked_throw"), Row->Banked == 2, TEXT("far lantern"));
                Shot(TEXT("02-lock"));
                Next(2);
            }
            break;
        case 2:
            if (Man->Throws == 1 && Man->HoldsEmber())
            {
                Proof(TEXT("live_brand"), P->Health < P->MaxHealth && Row->Banked == 1,
                    FString::Printf(TEXT("health %.0f, dark lamp %d"), P->Health, Row->Banked));
                Next(3);
            }
            break;
        case 3:
            P->Input.bAimHeld = true;
            AimAt(P, Man->EmberHand());
            if (StageT > .52f)
            {
                Shot(TEXT("03-sight"));
                P->Input.bFirePressed = true;
                Next(4);
            }
            break;
        case 4:
            if (StageT > .14f)
            {
                Proof(TEXT("interrupt"), Man->bInterrupted && Man->IsCracked() && Man->Throws == 1 && P->Drum == 5,
                    FString::Printf(TEXT("hp=%.1f rounds=%d"), Man->Hp, P->Drum));
                Shot(TEXT("04-break"));
                Next(5);
            }
            break;
        case 5:
        case 6:
            AimAt(P, Man->GetActorLocation() + FVector(0,0,32));
            if (FVector::Dist2D(P->GetActorLocation(), Man->GetActorLocation()) > 145.f) P->Input.Move.Y = 1.f;
            else if (Stage == 5) { Shot(TEXT("05-approach")); Next(6); }
            else if (StageT > .18f) P->Input.bFist = true;
            break;
        }
        return;
    }
    if (Scenario == TEXT("town")) { TickTown(P, DeltaSeconds); return; }
    if (Scenario == TEXT("bookseller")) { TickBookseller(P); return; }
    if (Scenario == TEXT("market"))
    {
        TickMarket(P, DeltaSeconds);
        if (bFrames && !bShotTaken)
            FScreenshotRequest::RequestScreenshot(OutDir / FString::Printf(TEXT("frames/f_%05d.png"), Frame++), true, false);
        return;
    }
    if (Scenario == TEXT("ashgate")) { TickAshgate(P, DeltaSeconds); return; }
    if (Scenario == TEXT("contract")) { TickContract(P, DeltaSeconds); return; }
    if (Scenario == TEXT("story_parity")) { TickStoryParity(P); return; }
    if (Scenario == TEXT("underworld")) { TickUnderworld(P, DeltaSeconds); return; }
    if (Scenario == TEXT("finishes")) { TickFinishes(P); return; }
    if (Scenario == TEXT("arms") || Scenario == TEXT("rocket")) { TickArms(P, DeltaSeconds); return; }
    if (Scenario == TEXT("body")) { TickBody(P, DeltaSeconds); return; }
    if (Scenario == TEXT("train")) { TickTrain(P, DeltaSeconds); return; }
    if (Scenario == TEXT("brains") || Scenario == TEXT("impacts")) { TickBrains(P, DeltaSeconds); return; }
    if (Scenario == TEXT("kinds"))
    {
        TickKinds(P, DeltaSeconds);
        return;
    }
    // the start menu, as a kid sees it: a friend's room is listed, picking it joins
    if (Scenario == TEXT("menu"))
    {
        UFirebirdSession* S = UFirebirdSession::Get(P);
        APlayerController* PC = Cast<APlayerController>(P->GetController());
        AFirebirdHUD* Hud = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
        if (!S || !Hud) return;
        if (S->Mode == EFirebirdSessionMode::Menu && Stage == 0)
        {
            if (S->Screen != EFirebirdScreen::Multiplayer) S->Activate(FName("multiplayer"));
            const int32 Room = Hud->MenuItems.IndexOfByPredicate([](const AFirebirdHUD::FMenuItem& It) { return It.Action == FName("join"); });
            if (S->Screen == EFirebirdScreen::Multiplayer && Room != INDEX_NONE && TotalT > 2.f)
            {
                Shot(TEXT("01-menu"));
                Proof(TEXT("menu_lists_friends_game"), true, Hud->MenuItems[Room].Label);
                S->SelectedItem = Room;
                S->Activate(FName("join"), Hud->MenuItems[Room].Room);   // what choosing it does
                Stage = 1;
            }
            else if (TotalT > 30.f) { Shot(TEXT("99-no-room")); Proof(TEXT("menu_lists_friends_game"), false, TEXT("no room listed after 30 s")); Finish(); Stage = 200; }
        }
        else if (S->Mode == EFirebirdSessionMode::Joined && Stage < 200)
        {
            int32 N = 0;
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) N++;
            if (N >= 2 && TotalT > 1.5f)
            {
                Shot(TEXT("02-joined"));
                Proof(TEXT("joined_from_menu"), true, FString::Printf(TEXT("%d players, playing as P%d"), N, P->PlayerIndex + 1));
                Finish();
                Stage = 200;
            }
        }
        return;
    }

    if (Scenario == TEXT("motion"))
    {
        TickMotion(P, DeltaSeconds);
        return;
    }

    if (Scenario == TEXT("timber"))
    {
        if (Stage == 0)
        {
            int32 Beams = 0, Planks = 0;
            for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
            {
                const auto* Mat = It->GetStaticMeshComponent()->GetMaterial(0);
                if (!Mat) continue;
                Beams += Mat->GetFName() == TEXT("M_FB_EmberBeam");
                Planks += Mat->GetFName() == TEXT("M_FB_EmberPlank");
            }
            Proof(TEXT("burning_wood"), Beams == 6 && Planks == 2,
                FString::Printf(TEXT("%d beams, %d planks"), Beams, Planks));
            P->GetCharacterMovement()->DisableMovement();
            P->TeleportOwned(FVector(360, 0, 110), 180);
            P->GetController()->SetControlRotation(FRotator(10,180,0));
            Next(1);
        }
        else if (Stage == 1 && StageT > 3.f) { Shot(TEXT("01-hall")); Next(2); }
        else if (Stage == 2 && StageT > .3f)
        {
            P->TeleportOwned(FVector(-565,-10,125), 169);
            Next(3);
        }
        else if (Stage == 3 && StageT > 1.5f) { Shot(TEXT("02-embers")); Next(4); }
        else if (Stage == 4 && StageT > .6f) { Shot(TEXT("03-flicker")); Next(5); }
        else if (Stage == 5 && StageT > .3f) { Finish(); Next(200); }
        return;
    }

    // Art review uses the real game world and first-person rig; no offline backdrop.
    if (Scenario == TEXT("art"))
    {
        static const FVector Views[] = { FVector(200, 0, 100), FVector(3020, -180, 100), FVector(4300, 0, 100), FVector(5800, -450, 100), FVector(8250, 1050, 100), FVector(7000, 0, 100), FVector(6760, 0, 100), FVector(6700, -300, 100), FVector(3060, 0, 100), FVector(6370, -650, 100) };
        static const FRotator Angles[] = { FRotator(6, 0, 0), FRotator(-20, 14, 0), FRotator(4, 0, 0), FRotator(8, 15, 0), FRotator(5, -145, 0), FRotator(65, 90, 0), FRotator(-10, 0, 0), FRotator(-10, 0, 0), FRotator(-65, 0, 0), FRotator(0, 0, 0) };
        static const TCHAR* Names[] = { TEXT("01-arrival-surfaces"), TEXT("02-furnace-pit"), TEXT("03-bronze-gate"), TEXT("04-bell-arena"), TEXT("05-arena-reverse"), TEXT("06-ceiling"), TEXT("07-hollow-detail"), TEXT("08-firebird-armor"), TEXT("09-mercury"), TEXT("10-weapon-clearance") };
        P->Input = FFirebirdInput();
        for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        {
            It->bHoldFire = true;
            It->GetCharacterMovement()->DisableMovement();
        }
        if (Stage < UE_ARRAY_COUNT(Views))
        {
            if (StageT <= DeltaSeconds * 1.5f)
            {
#if WITH_EDITOR
                // Benchmark time runs faster than shader workers on a cold editor cache.
                if (Stage == 0 && GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
                if (Stage == 7)
                {
                    AFirebirdCharacter* Model = GetWorld()->SpawnActor<AFirebirdCharacter>(AFirebirdCharacter::StaticClass(), FVector(7100, -300, 88), FRotator(0, 180, 0));
                    if (Model) { Model->bAutoDriven = true; Model->GetCharacterMovement()->DisableMovement(); }
                }
                P->TeleportOwned(Views[Stage], Angles[Stage].Yaw);
                if (AController* Controller = P->GetController()) Controller->SetControlRotation(Angles[Stage]);
            }
            if (StageT > (Stage == 0 ? 8.f : 2.f))
            {
                Shot(Names[Stage]);
                Next(Stage + 1);
            }
        }
        else if (Stage == 10)
        {
            if (StageT <= DeltaSeconds * 1.5f)
            {
                P->TeleportOwned(FVector(6680, 0, 100), 0);
                if (AController* Controller = P->GetController()) Controller->SetControlRotation(FRotator(-6, 0, 0));
                AHollow* H = HollowAt(0);
                Proof(TEXT("authored_hollow_loaded"), H && H->GetMesh()->GetSkeletalMeshAsset(), TEXT("rendered the gameplay Hollow skeletal mesh"));
                if (H)
                {
                    H->TakeHit(30, FVector::ForwardVector, false, P);
                    H->TakeHit(1, FVector::ForwardVector, true, P);
                    H->SetActorRotation(FRotator(0, 180, 0));
                }
            }
            if (StageT > .33f) { Shot(TEXT("11-shell-release")); Next(11); }
        }
        else if (Stage == 11)
        {
            if (StageT <= DeltaSeconds * 1.5f)
            {
                P->TeleportOwned(FVector(5800, -450, 100), 15);
                if (AController* Controller = P->GetController()) Controller->SetControlRotation(FRotator(8, 15, 0));
                if (AFBRange* R = AFBRange::Get(GetWorld())) R->Multi_ArenaClear(42.f);
            }
            if (StageT > 8.5f) { Shot(TEXT("12-restored-arena")); Next(12); }
        }
        else if (Stage != 200)
        {
            Proof(TEXT("art_views_captured"), Shots.Num() == UE_ARRAY_COUNT(Views) + 2, TEXT("ten surface views plus shell release and restored arena"));
            Finish(); Stage = 200;
        }
        return;
    }

    // the arcade's boot check: the game starts, the course builds, the Firebird stands on it
    if (Scenario == TEXT("boot"))
    {
        if (TotalT > 2.f && Stage == 0)
        {
            Proof(TEXT("boots"), GetWorld()->GetMapName().EndsWith(TEXT("L_LookRoom")) && P->GetCharacterMovement()->IsMovingOnGround(),
                FString::Printf(TEXT("%s at z=%.0f"), *GetWorld()->GetMapName(), P->GetActorLocation().Z));
            UE_LOG(LogFirebird, Display, TEXT("%s"), bAllOk ? TEXT("ARCADE_BOOT_OK") : TEXT("ARCADE_BOOT_FAILED"));
            Finish();
            Stage = 200;
        }
        return;
    }
    if (Scenario == TEXT("coop"))
    {
        TickCoop(P, DeltaSeconds);
        return;
    }
    // A typo must not turn an unknown test into a passing feel run.
    if (Scenario != TEXT("feel") && Scenario != TEXT("nodash"))
    {
        Proof(TEXT("known_scenario"), false, Scenario);
        Finish();
        return;
    }

    FFirebirdInput& I = P->Input;
    const FVector L = P->GetActorLocation();
    const bool bGround = P->GetCharacterMovement()->IsMovingOnGround();
    if (P->Health < LastHealth - 0.5f) Hurts++;
    LastHealth = P->Health;
    const bool bNoDash = Scenario == TEXT("nodash");

    // every stage has a time limit: a stuck run is a failed proof, not a hang
    if (StageT > 9.f && Stage < 100)
    {
        Proof(FString::Printf(TEXT("stage_%d_timeout"), Stage), false, FString::Printf(TEXT("at (%.0f, %.0f, %.0f)"), L.X, L.Y, L.Z));
        Next(100);
    }

    switch (Stage)
    {
    case 0:   // arrive: look down the course
        I.Move = FVector2D::ZeroVector;
        AimAt(P, FVector(3000, 0, 60));
        if (StageT > 1.0f) { Shot(TEXT("01-arrival")); Next(1); }
        break;

    case 1:   // run off the first ledge and jump LATE: only coyote time saves this
        I.Move = FVector2D(0, 1);
        AimAt(P, FVector(L.X + 2000, 0, 60));
        if (!bGround && L.X > FBCourse::GapAStart + 30.f && P->TimeSinceGrounded >= 0.06f) { I.bJump = true; Next(2); }   // the press lands a frame later: ~100 ms after the edge
        break;

    case 2:
        I.Move = FVector2D(0, 1);
        if (StageT > 0.15f && StageT < 0.2f) Shot(TEXT("02-coyote-jump"));
        if (StageT > 0.3f && bGround)
        {
            Proof(TEXT("coyote_jump"), P->CoyoteJumps >= 1 && L.X > FBCourse::GapAEnd && L.Z > -50.f,
                  FString::Printf(TEXT("jumped ~100 ms after leaving the edge, landed at x=%.0f z=%.0f"), L.X, L.Z));
            Next(3);
        }
        break;

    case 3:   // the long gap: jump at the edge, dash at the top
        I.Move = FVector2D(0, 1);
        if (L.X > FBCourse::GapBStart - 70.f && bGround) { I.bJump = true; Next(4); }
        break;

    case 4:
        I.Move = FVector2D(0, 1);
        if (!bNoDash && !bDashedB && P->GetVelocity().Z <= 60.f && StageT > 0.1f) { I.bDash = true; bDashedB = true; }   // dash at the top of the jump
        if (StageT > 0.3f && StageT < 0.34f) Shot(bNoDash ? TEXT("03-no-dash") : TEXT("03-dash"));
        if (StageT > 0.4f && (bGround || L.Z < -650.f || P->bDead))
        {
            const bool bMade = L.X > FBCourse::GapBEnd - 40.f && L.Z > -50.f;   // standing on the far lip counts
            if (bNoDash)
            {
                // the control: without the dash the gap must be too far
                Proof(TEXT("gap_needs_dash"), !bMade, FString::Printf(TEXT("jump alone reached x=%.0f (gap ends at %.0f)"), L.X, FBCourse::GapBEnd));
                Finish();
                Next(200);
            }
            else
            {
                Proof(TEXT("dash_gap"), bMade && P->Dashes >= 1, FString::Printf(TEXT("jump + air dash landed at x=%.0f z=%.0f"), L.X, L.Z));
                Next(5);
            }
        }
        break;

    case 5:   // run at the low gate and slide under it
        I.Move = FVector2D(0, 1);
        AimAt(P, FVector(L.X + 2000, 0, 60));
        if (L.X > FBCourse::GateStart - 380.f && bGround) { I.bCrouchPressed = true; I.bCrouchHeld = true; Next(6); }
        break;

    case 6:
        I.Move = FVector2D(0, 1);
        I.bCrouchHeld = L.X < FBCourse::GateEnd + 60.f;
        if (StageT > 0.3f && StageT < 0.34f) Shot(TEXT("04-slide"));
        if (L.X > FBCourse::GateEnd + 60.f)
        {
            Proof(TEXT("slide_gate"), P->Slides >= 1, FString::Printf(TEXT("passed under the %.0f cm gate in %.2f s (crouch-walking would take %.2f s)"),
                FBCourse::GateBottom, StageT, (FBCourse::GateEnd - FBCourse::GateStart + 380.f) / 360.f));
            Next(7);
        }
        break;

    case 7:   // into the arena; stage the fight so the heal is visible
        I.bCrouchHeld = false;
        I.Move = FVector2D(0, 1);
        if (AHollow* H = HollowAt(0)) AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        if (L.X > 6000.f)
        {
            I.Move = FVector2D::ZeroVector;
            P->Health = FMath::Min(P->Health, 55.f);
            UE_LOG(LogFirebird, Display, TEXT("FB_AUTO staged health=%.0f so the release heal shows"), P->Health);
            Next(8);
        }
        break;

    case 8:   // crack the shell with the Spark Caster
    {
        AHollow* H = HollowAt(0);
        I.Move = FVector2D::ZeroVector;
        if (!H) { Proof(TEXT("crack_then_release"), false, TEXT("the first Hollow broke before it cracked")); Next(10); break; }
        AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        I.bFireHeld = !H->IsCracked();
        if (H->IsCracked()) { Shot(TEXT("05-cracked")); HealthBeforeRelease = P->Health; Next(9); }
        break;
    }

    case 9:   // close in and release it with the Ember Fist
    {
        AHollow* H = HollowAt(0);
        I.bFireHeld = false;
        if (H)
        {
            AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
            const float D = FVector::Dist2D(H->GetActorLocation(), L);
            I.Move = FVector2D(0, D > 220.f ? 1.f : 0.f);
            if (StageT > 0.05f && StageT < 0.09f && D > 400.f) I.bDash = true;
            if (P->ReleaseTarget() == H) I.bFist = true;
        }
        if (P->Releases >= 1)
        {
            Proof(TEXT("crack_then_release"), P->LastReleaseHeal > 0.f,
                  FString::Printf(TEXT("released: +%.0f health (now %.0f)"), P->LastReleaseHeal, P->Health));
            Next(10);
        }
        break;
    }

    case 10:   // the release moment on camera, then the second Hollow
        I.Move = FVector2D::ZeroVector;
        I.bFist = false;
        if (StageT > 0.12f && StageT < 0.16f) Shot(TEXT("06-release"));
        if (StageT > 1.2f) Next(11);
        break;

    case 11:   // watch the tell, then dash sideways out of the ember's path
    {
        AHollow* H = HollowAt(1);
        if (!H) { Next(13); break; }
        AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        I.Move = FVector2D::ZeroVector;
        if (H->State == EHollowState::Windup && H->WindupT > 0.35f)
        {
            Shot(TEXT("07-windup-tell"));
            HurtsAtWindup = Hurts;
            I.Move = FVector2D(1, 0);
            I.bDash = true;
            DodgeWatchT = 1.4f;
            Next(12);
        }
        break;
    }

    case 12:
    {
        AHollow* H = HollowAt(1);
        if (H) AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        I.Move = FVector2D(StageT < 0.5f ? 1.f : 0.f, 0);
        DodgeWatchT -= DeltaSeconds;
        if (DodgeWatchT <= 0.f)
        {
            Proof(TEXT("read_and_dodge"), Hurts == HurtsAtWindup, FString::Printf(TEXT("saw the windup, side-dashed; hits taken in the next 1.4 s: %d"), Hurts - HurtsAtWindup));
            Next(13);
        }
        break;
    }

    case 13:   // finish it: crack, then release
    {
        AHollow* H = HollowAt(1);
        if (!H) { Shot(TEXT("08-clear")); Proof(TEXT("arena_clear"), P->Releases >= 2, FString::Printf(TEXT("releases %d, dashes %d, slides %d, hits taken %d"), P->Releases, P->Dashes, P->Slides, Hurts)); Finish(); Next(200); break; }
        AimAt(P, H->GetActorLocation() + FVector(0, 0, 10));
        const float D = FVector::Dist2D(H->GetActorLocation(), L);
        I.bFireHeld = !H->IsCracked();
        I.Move = FVector2D(0, H->IsCracked() && D > 200.f ? 1.f : 0.f);
        if (P->ReleaseTarget() == H) I.bFist = true;
        break;
    }

    case 100:  // a failure: still write what we have
        Shot(TEXT("99-failed"));
        Finish();
        Next(200);
        break;
    default: break;
    }

}

// ---- co-op: each process plays its own Firebird through the arena ------------------------------

void UFirebirdAutomation::TickCoop(AFirebirdCharacter* P, float DeltaSeconds)
{
    FFirebirdInput& I = P->Input;
    I = FFirebirdInput();
    const FVector L = P->GetActorLocation();
    AFBRange* Range = AFBRange::Get(GetWorld());

    // what this computer sees of the others
    int32 Mates = 0;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        if (*It == P) continue;
        Mates++;
        const FVector T = It->GetActorLocation();
        if (bTeammatePosSet) TeammateTravel += FVector::Dist(T, LastTeammatePos);
        LastTeammatePos = T; bTeammatePosSet = true;
        USkeletalMeshComponent* Visual = It->GetMesh();
        if (Visual->GetBoneIndex(TEXT("foot_L")) != INDEX_NONE && Cast<UFBPlayerAnimInstance>(Visual->GetAnimInstance()))
        {
            const FVector Foot = Visual->GetSocketTransform(TEXT("foot_L"), RTS_Component).GetLocation();
            const TWeakObjectPtr<AFirebirdCharacter> Key(*It);
            if (const FVector* Before = TeammateFeet.Find(Key))
                if (It->HorizontalSpeed() > 50.f) TeammateArtMotion += FVector::Dist(Foot, *Before);
            TeammateFeet.Add(Key, Foot);
        }
    }
    MaxTeammatesSeen = FMath::Max(MaxTeammatesSeen, Mates);
    int32 HollowsHere = 0;
    const bool bCheckMarks = FParse::Param(FCommandLine::Get(), TEXT("FBCheckMarks"));
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        if (!It->IsAlive()) continue;
        ++HollowsHere;
        if (!bCheckMarks || bSawBoundMark || It->ImpactMarkCount() == 0) continue;
        USkeletalMeshComponent* Mesh = It->GetMesh();
        for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
        {
            auto* Mat = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(Slot));
            FLinearColor Value;
            if (!Mat || !Mat->GetVectorParameterValue(FName(TEXT("ImpactA")), Value)) continue;
            const FVector Center(Value.R, Value.G, Value.B);
            if (Center.IsNearlyZero() || Center.ContainsNaN() || Center.GetAbsMax() >= 1000.) continue;
            Proof(TEXT("impact_mark_bound"), true, FString::Printf(TEXT("%s %s"), *It->GetName(), *Center.ToString()));
            bSawBoundMark = true;
            break;
        }
    }
    MaxHollowsSeen = FMath::Max(MaxHollowsSeen, HollowsHere);
    if (P->bDead && !bWasDead) DownsSeen++;
    bWasDead = P->bDead;

    switch (Stage)
    {
    case 0:   // wait for everyone
        if (Mates + 1 >= WantPlayers && StageT > 1.f)
        {
            Proof(TEXT("sees_teammates"), Mates + 1 >= WantPlayers, FString::Printf(TEXT("%d player(s) in this world, playing as P%d"), Mates + 1, P->PlayerIndex + 1));
            // walk into the arena side by side (this computer owns its own position)
            P->Checkpoint = FVector(FBCourse::ArenaStart + 250.f, -200.f + P->PlayerIndex * 200.f, 110.f);
            P->TeleportOwned(P->Checkpoint, 0.f);
            Next(1);
        }
        else if (StageT > 60.f) { Proof(TEXT("sees_teammates"), false, FString::Printf(TEXT("only %d player(s) after 60 s"), Mates + 1)); Next(100); }
        break;

    case 1:   // look at the team together for the picture
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) if (*It != P) AimAt(P, It->GetActorLocation() + FVector(0, 0, 40));
        if (StageT > 1.2f) { Shot(TEXT("01-together")); Next(2); }
        break;

    case 2:   // fight until the arena is clear
    {
        if (P->bDead) break;
        AHollow* Target = nullptr;
        float Best = BIG_NUMBER;
        for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        {
            if (!It->IsAlive()) continue;
            const float D = FVector::Dist2D(It->GetActorLocation(), L) - (It->IsCracked() ? 800.f : 0.f);   // go for cracked ones first
            if (D < Best) { Best = D; Target = *It; }
        }
        // stay in the arena
        if (L.X < FBCourse::ArenaStart + 150.f) I.Move.Y = 1.f;
        if (Target)
        {
            const FVector T = Target->GetActorLocation();
            const float D = FVector::Dist2D(T, L);
            AimAt(P, T + FVector(0, 0, 10));
            if (Target->IsCracked())
            {
                // close in and release it
                I.Move.Y = D > 220.f ? 1.f : 0.f;
                if (D > 700.f && P->DashCharge >= 1.f) I.bDash = true;
                if (P->ReleaseTarget() == Target) I.bFist = true;
            }
            else
            {
                I.bFireHeld = true;
                if (D > 1500.f) I.Move.Y = 1.f;
                // keep moving sideways so embers miss; sidestep hard when one winds up
                StrafeT -= DeltaSeconds;
                if (StrafeT <= 0.f) { StrafeT = FMath::FRandRange(0.8f, 1.6f); StrafeDirX = -StrafeDirX; }
                I.Move.X = StrafeDirX;
                if (Target->State == EHollowState::Windup && Target->WindupT > 0.4f && P->DashCharge >= 1.f) I.bDash = true;
            }
            if (!bFightShot && HollowsHere >= 3) { Shot(TEXT("02-fight")); bFightShot = true; }
        }
        if (Range && Range->bArenaClear)
        {
            Shot(TEXT("03-clear"));
            Next(3);
        }
        else if (StageT > 300.f) { Proof(TEXT("arena_clear"), false, TEXT("not clear after 300 s")); Next(100); }
        break;
    }

    case 3:
        AimAt(P, FVector(FBCourse::ArenaEnd - 100, 0, 150));
        if (StageT > 3.0f)
        {
            Shot(TEXT("04-restored-grid"));
            if (bCheckMarks && !bSawBoundMark)
                Proof(TEXT("impact_mark_bound"), false, TEXT("no live enemy with a bound damage mark"));
            Proof(TEXT("arena_clear"), Range && Range->bArenaClear, FString::Printf(TEXT("cleared together in %.0f s (host clock)"), Range ? Range->ClearTime : -1.f));
            Proof(TEXT("hollows_replicated"), MaxHollowsSeen >= 1, FString::Printf(TEXT("up to %d Hollows alive at once on this computer"), MaxHollowsSeen));
            Proof(TEXT("my_hits_confirmed_by_host"), P->ConfirmedHits > 0, FString::Printf(TEXT("%d hits, %d broken by shots"), P->ConfirmedHits, P->Breaks));
            Proof(TEXT("my_releases_healed"), P->Releases > 0, FString::Printf(TEXT("%d releases"), P->Releases));
            Proof(TEXT("teammate_moving_here"), WantPlayers < 2 || TeammateTravel > 500.f, FString::Printf(TEXT("the teammate travelled %.0f m as seen on this computer"), TeammateTravel / 100.f));
            Proof(TEXT("teammate_animation"), WantPlayers < 2 || TeammateArtMotion > 10.f,
                FString::Printf(TEXT("remote skeletal foot accumulated %.0f cm of local pose movement"), TeammateArtMotion));
            UE_LOG(LogFirebird, Display, TEXT("FB_AUTO coop P%d downs=%d dashes=%d"), P->PlayerIndex + 1, DownsSeen, P->Dashes);
            Proofs.Add(FString::Printf(TEXT("    \"info\": { \"ok\": true, \"detail\": \"P%d: knocked down %d times, %d dashes, %d slides\" }"), P->PlayerIndex + 1, DownsSeen, P->Dashes, P->Slides));
            Finish();
            Next(200);
        }
        break;

    case 100:
        Shot(TEXT("99-failed"));
        Finish();
        Next(200);
        break;
    default: break;
    }
}

// A camera watches a second pawn driven through the same input and movement
// functions as a player. Bone measurements catch missing clips and frozen rigs.
void UFirebirdAutomation::TickMotion(AFirebirdCharacter* P, float Dt)
{
    // A clean review camera only for this automation scenario.
    P->Fov = 65.f;
    if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
        if (AHUD* Hud = PC->GetHUD()) Hud->bShowHUD = false;
    TInlineComponentArray<UPrimitiveComponent*> ObserverParts(P);
    for (UPrimitiveComponent* Part : ObserverParts)
        if (Part->FirstPersonPrimitiveType == EFirstPersonPrimitiveType::FirstPerson) Part->SetVisibility(false);
    static const TCHAR* Names[] = { TEXT("01-idle"), TEXT("02-run"), TEXT("03-backpedal"),
        TEXT("04-strafe-left"), TEXT("05-strafe-right"), TEXT("06-crouch"), TEXT("07-jump"),
        TEXT("08-fall"), TEXT("09-punch"), TEXT("10-fire"), TEXT("11-down"), TEXT("12-held-from-the-right") };
    if (Stage >= UE_ARRAY_COUNT(Names))
    {
        if (Stage != 200) { Proof(TEXT("motion_views"), Shots.Num() == UE_ARRAY_COUNT(Names), TEXT("eleven poses and a held-revolver side view captured from the native animation graph")); Finish(); Stage = 200; }
        return;
    }
    P->Input = FFirebirdInput();
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        It->bHoldFire = true;
        It->GetCharacterMovement()->DisableMovement();
    }
    if (!MotionModel)
    {
#if WITH_EDITOR
        if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
        MotionModel = GetWorld()->SpawnActor<AFirebirdCharacter>(FVector(7600, -300, 100), FRotator(0, 180, 0));
        if (!MotionModel) { Proof(TEXT("player_spawn"), false, TEXT("could not spawn review pawn")); Finish(); Stage = 200; return; }
        MotionModel->bAutoDriven = true;
        AAIController* Driver = GetWorld()->SpawnActor<AAIController>();
        Driver->Possess(MotionModel);
        Driver->SetControlRotation(FRotator(0, 180, 0));
        MotionModel->Checkpoint = FVector(7600, -300, 100);
    }
    if (StageT <= Dt * 1.5f)
    {
        MotionModel->bDead = false; MotionModel->Health = 100;
        MotionModel->Input = FFirebirdInput();
        MotionModel->TeleportOwned(FVector(7600, -300, Stage == 7 ? 360 : 100), 180);
        if (Stage == 10) MotionModel->bDead = true;
    }
    FFirebirdInput& I = MotionModel->Input;
    I.Move = Stage == 1 ? FVector2D(0, 1) : Stage == 2 ? FVector2D(0, -1) :
        Stage == 3 ? FVector2D(-1, 0) : Stage == 4 ? FVector2D(1, 0) : FVector2D::ZeroVector;
    I.bCrouchHeld = Stage == 5;
    if (Stage == 6 && StageT > .10f && StageT < .14f) I.bJump = true;
    if (Stage == 8 && StageT > .30f && StageT < .34f) I.bFist = true;
    I.bFireHeld = Stage == 9 && StageT > .30f && StageT < .36f;
    const FVector At = MotionModel->GetActorLocation();
    const float CameraRise = FMath::Max(0.f, At.Z - 94.f);
    // the last view stands off the figure's right side, where the held revolver shows its length
    P->TeleportOwned(Stage == 11 ? FVector(At.X - 40, At.Y - 230, 110) : FVector(At.X - 260, At.Y - 220, 100 + CameraRise), 0);
    AimAt(P, Stage == 11 ? FVector(At.X - 20, At.Y, 100) : FVector(At.X, At.Y, 95 + CameraRise));
    // the longest reach of the foot over the whole run, not one lucky frame of the stride
    static float Stride = 0.f;
    if (Stage == 1) Stride = FMath::Max(StageT <= Dt * 1.5f ? 0.f : Stride, FVector::Dist(MotionModel->GetMesh()->GetSocketTransform(TEXT("foot_L"), RTS_Component).GetLocation(), MotionFoot));
    const float CaptureTime = Stage == 0 ? 3.f : Stage == 6 || Stage == 8 || Stage == 9 ? .48f : Stage == 7 ? .3f : .7f;
    if (StageT > CaptureTime)
    {
        USkeletalMeshComponent* Mesh = MotionModel->GetMesh();
        const FVector Foot = Mesh->GetSocketTransform(TEXT("foot_L"), RTS_Component).GetLocation();
        const FVector Hand = Mesh->GetSocketTransform(TEXT("hand_L"), RTS_Component).GetLocation();
        if (Stage == 0)
        {
            Proof(TEXT("articulated_player_loaded"), Mesh->GetSkeletalMeshAsset() && Mesh->GetNumBones() >= 21 && Cast<UFBPlayerAnimInstance>(Mesh->GetAnimInstance()),
                FString::Printf(TEXT("skeletal player with %d bones and native blend graph"), Mesh->GetNumBones()));
            MotionFoot = Foot; MotionHand = Hand;
        }
        if (Stage == 1) Proof(TEXT("running_articulation"), Stride > 10.f && MotionModel->HorizontalSpeed() > 600.f,
            FString::Printf(TEXT("foot moved %.1f cm in the rig at %.0f cm/s"), Stride, MotionModel->HorizontalSpeed()));
        if (Stage == 5)
        {
            const float HeadZ = Mesh->GetBoneLocation(TEXT("head")).Z;
            Proof(TEXT("crouch_pose"), MotionModel->bIsCrouched && HeadZ < 125.f, FString::Printf(TEXT("crouched head pivot %.1f cm above the floor"), HeadZ));
        }
        if (Stage == 6) Proof(TEXT("air_pose"), MotionModel->GetCharacterMovement()->IsFalling() && FVector::Dist(Foot, MotionFoot) > 10.f,
            FString::Printf(TEXT("airborne foot offset %.1f cm"), FVector::Dist(Foot, MotionFoot)));
        if (Stage == 6 || Stage == 7)
        {
            APlayerController* PC = Cast<APlayerController>(P->GetController());
            int32 Width = 0, Height = 0; PC->GetViewportSize(Width, Height);
            bool bFramed = true;
            for (FName Bone : { FName(TEXT("head")), FName(TEXT("foot_L")), FName(TEXT("foot_R")) })
            {
                FVector2D Screen;
                bFramed &= PC->ProjectWorldLocationToScreen(Mesh->GetBoneLocation(Bone), Screen) &&
                    Screen.X > 20 && Screen.X < Width - 20 && Screen.Y > 20 && Screen.Y < Height - 20;
            }
            Proof(Stage == 6 ? TEXT("jump_framing") : TEXT("fall_framing"), bFramed, TEXT("head and both feet remain inside the review camera"));
        }
        if (Stage == 0 || Stage == 9)
        {
            const USceneComponent* Gun = MotionModel->GetBodyGun();
            const float FromHand = Gun ? FVector::Dist(Gun->GetComponentLocation(), Mesh->GetBoneLocation(TEXT("hand_R"))) : -1.f;
            const float GunScale = Gun ? Gun->GetComponentScale().GetMax() : 0.f;
            Proof(Stage == 0 ? TEXT("body_gun_held") : TEXT("body_gun_held_firing"), Gun && Gun->IsVisible() && FromHand >= 0.f && FromHand < 15.f && GunScale < 2.f,
                FString::Printf(TEXT("revolver %s at world scale %.2f, %.1f cm from the right hand, pointing %s"), Gun ? (Gun->IsVisible() ? TEXT("shown") : TEXT("hidden")) : TEXT("missing"),
                    GunScale, FromHand, Gun ? *Gun->GetForwardVector().ToCompactString() : TEXT("-")));
        }
        if (Stage == 8) Proof(TEXT("layered_punch"), FVector::Dist(Hand, MotionHand) > 20.f,
            FString::Printf(TEXT("punch hand extended %.1f cm"), FVector::Dist(Hand, MotionHand)));
        Shot(Names[Stage]); Next(Stage + 1);
    }
}
