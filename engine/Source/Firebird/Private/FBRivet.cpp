#include "FBRivet.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdSession.h"
#include "FirebirdHUD.h"
#include "FBHall.h"
#include "FBTactics.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Engine/GameViewportClient.h"
#include "Slate/SceneViewport.h"

namespace FBRivet
{
    const TCHAR* Name(int32 Id)
    {
        static const TCHAR* Names[] = {TEXT("CROWN"), TEXT("FOUNDRY"), TEXT("SPIRE"), TEXT("LANTERN"),
            TEXT("FUSE"), TEXT("ATLAS"), TEXT("VECTOR")};
        static_assert(UE_ARRAY_COUNT(Names) == Count);
        return Id >= 0 && Id < Count ? Names[Id] : TEXT("YOU");
    }

    const TCHAR* Tip(int32 Id)
    {
        static const TCHAR* Tips[] = {
            TEXT("Face the house champion. First to three tags wins."),
            TEXT("Keep your distance. Foundry dashes in for a punch."),
            TEXT("Break the sightline. Spire backs away to line up a shot."),
            TEXT("Try your first duel. Lantern takes time to aim."),
            TEXT("Mind the bomb. Fuse jumps on the second shot."),
            TEXT("Watch both lanes. Atlas changes course after a snag."),
            TEXT("Lead your shots. Vector strafes and fires down the sights.")
        };
        static_assert(UE_ARRAY_COUNT(Tips) == Count);
        return Tips[FMath::Clamp(Id, 0, int32(Count)-1)];
    }

    int32 Find(const FString& Text)
    {
        for (int32 Id = 0; Id < Count; ++Id)
            if (Text.Equals(Name(Id), ESearchCase::IgnoreCase)) return Id;
        return None;
    }

    static View Observe(AFirebirdCharacter* Me, AFirebirdCharacter* Other)
    {
        View V;
        V.Speed = Me->HorizontalSpeed();
        V.Pitch = FRotator::NormalizeAxis(Me->GetControlRotation().Pitch);
        V.Ammo = Me->Drum;
        V.Score = Me->HallScore;
        V.Reloading = Me->IsReloading();
        V.CanThrow = Me->TinderCooldown <= 0;
        if (!IsValid(Other) || Other->bDead || Other->IsHidden()) return V;

        // Project each body sample into the club's own 16:9 view. No player
        // viewport dependency, so headless seats use the same sight test.
        const FVector Eye = Me->Camera->GetComponentLocation();
        const FRotator Rotation = Me->GetControlRotation();
        const double Edge = FMath::Tan(FMath::DegreesToRadians(Me->Camera->FieldOfView * .5));
        FCollisionQueryParams Sight(SCENE_QUERY_STAT(FBRivetSight), false, Me);
        Sight.AddIgnoredActor(Other);
        for (double Z : {0., 42., 70.})
        {
            const FVector At = Other->GetActorLocation() + FVector(0, 0, Z);
            const FVector Local = Rotation.UnrotateVector(At - Eye);
            if (Local.X <= 0 || FMath::Abs(Local.Y) > Local.X * Edge ||
                FMath::Abs(Local.Z) > Local.X * Edge * 9./16.) continue;
            if (Me->GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Sight)) continue;
            const FRotator Delta = ((At - Eye).Rotation() - Rotation).GetNormalized();
            V.Visible = true;
            V.YawError = Delta.Yaw;
            V.PitchError = Delta.Pitch;
            V.Metres = FVector::Distance(At, Eye) / 100.;
            break;
        }
        return V;
    }

    // After three seconds of fruitless turning, run the public courtyard
    // loop. It uses only our position and map landmarks, never enemy data.
    static void Patrol(AFirebirdCharacter* Me, Mind& M, int32 Seat, Action& A)
    {
        static const FVector Corners[] = {{650, 610, 100}, {-650, 610, 100},
                                           {-650,-610, 100}, {650,-610, 100}};
        const FVector Origin = Me->GetActorLocation();
        const int32 Direction = Seat == 0 ? 1 : -1;
        // A patrol can miss a stationary player behind a column every lap.
        // Stop and check a full circle from different points on the route.
        if (M.Misses >= 17 && M.Misses % 17 < 5)
        {
            A.Yaw = 72. * Direction;
            A.Pitch = -FRotator::NormalizeAxis(Me->GetControlRotation().Pitch);
            A.Forward = A.Right = 0;
            A.Dash = A.Jump = false;
            return;
        }
        auto Target = [&] { return Corners[(4 + Direction * (M.Waypoint % 4)) % 4]; };
        if (FVector::Dist2D(Origin, Target()) < 210 || M.Misses % 11 == 0) ++M.Waypoint;
        FVector Next = Target();
        // The outer house wall has a centre door. A partial path ending
        // against its trim can trap a club at x=1314 indefinitely.
        const double X = FMath::Abs(Origin.X), Y = FMath::Abs(Origin.Y);
        const double Side = FMath::Sign(Origin.X);
        if (X > 760 && Y < 470)
        {
            // On the court side, steer away from the door jamb. Only
            // approach the centre of the doorway from inside the house.
            if (X < 960.) Next = FVector(460. * Side, Origin.Y, Origin.Z);
            else if (Y > 85) Next = FVector(Side * (X > 1260 ? 1440. : 1030.), 0, Origin.Z);
            else Next = FVector(520. * Side, 0, Origin.Z);
        }
        else if (auto* Nav = UFBTactics::Get(Me))
        {
            TArray<FVector> Route;
            bool Whole = false;
            if (Nav->Route(Origin, Next, Route, &Whole) && Whole)
                for (const FVector& Step : Route)
                    if (FVector::Dist2D(Origin, Step) > 110) { Next = Step; break; }
        }
        const double Heading = (Next-Origin).Rotation().Yaw;
        double Chosen = Heading;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(RivetRoute), false, Me);
        // A 39 cm probe overlaps a wall while the 34 cm player is touching
        // it. Leave clearance at the origin so the exit can actually pass.
        const auto Shape = FCollisionShape::MakeSphere(Me->GetCapsuleComponent()->GetScaledCapsuleRadius() * .94f);
        // If every sweep starts blocked, vary the exit instead of repeating
        // the last rejected sweep straight into the wall.
        Chosen += (M.Misses % 8) * 45. * Direction;
        // Prefer a clear step along the path, then try either side of a
        // blocked arch. Ignore moving actors and never query the opponent.
        const int32 Turn = (M.Misses / 17) % 2 ? -Direction : Direction;
        for (const double Offset : {0., 35., -35., 70., -70., 100., -100., 145., -145., 180.})
        {
            const double Candidate = Heading + Offset * Turn;
            const FVector End = Origin + FRotator(0, Candidate, 0).Vector() * 190;
            if (!Me->GetWorld()->SweepTestByObjectType(Origin, End, FQuat::Identity,
                FCollisionObjectQueryParams(ECC_WorldStatic), Shape, Q))
            {
                Chosen = Candidate;
                break;
            }
        }
        A.Yaw = FRotator::NormalizeAxis(Chosen - Me->GetControlRotation().Yaw);
        A.Dash = false;
        A.Forward = FMath::Clamp(FVector::Dist2D(Origin, Next) / 210., .4, .86);
    }

    void Drive(AFirebirdCharacter* Me, float Seconds)
    {
        AFBHall* Hall = AFBHall::Get(Me->GetWorld());
        if (!Hall || !Hall->IsRivet()) return;
        const int32 Seat = Me == Hall->Rival ? 1 : 0;
        const int32 Style = Hall->RivetSeats[Seat];
        if (Style <= Crown) return; // human input and Champion keep their normal drivers
        // The watch worker renders the left club's actual view at 30 Hz.
        // Use the engine frame number in both the film and the tag log.
        if (Seat == 0 && Hall->Winner < 0 && FParse::Param(FCommandLine::Get(), TEXT("FBRivetFilm")))
        {
            const FString Dir = FPaths::ProjectSavedDir() / TEXT("Rivet/film");
            FScreenshotRequest::RequestScreenshot(Dir / FString::Printf(TEXT("%08llu.png"), GFrameCounter), true, false);
        }
        auto& M = Hall->RivetMinds[Seat];
        auto& I = Me->Input;
        // Reproduce the recorded jam on an isolated menu walk only.
        if (Seat == 1 && Hall->DuelLive() && M.Search == 0 && M.Lock == 0 && !M.Respawned &&
            FParse::Param(FCommandLine::Get(), TEXT("FBRivetWalk")) &&
            FParse::Param(FCommandLine::Get(), TEXT("FBRivetJamb")))
        {
            Me->TeleportOwned(FVector(-805.905, 287.712, 94.15), 180.f);
            M.Misses = 11;
            M.Search = 11;
            UE_LOG(LogFirebird, Display, TEXT("RIVET_JAMB start=%s"), *Me->GetActorLocation().ToString());
        }
        // A club that has just punched must still be able to shoot. One stood here for six minutes, unable to.
        if (Seat == 1 && Hall->DuelLive() && M.Search == 0 && M.Lock == 0 && !M.Respawned &&
            FParse::Param(FCommandLine::Get(), TEXT("FBRivetWalk")) &&
            FParse::Param(FCommandLine::Get(), TEXT("FBRivetPunch")))
        {
            if (auto* Rival = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerPawn(Me, 0)))
                Rival->TeleportOwned(FVector(650., 585., 94.15), 196.f);
            Me->TeleportOwned(FVector(420.845, 519.284, 199.585), 16.f);
            M.Search = 11;
            UE_LOG(LogFirebird, Display, TEXT("RIVET_PUNCHED start=%s"), *Me->GetActorLocation().ToString());
        }
        if (!Hall->DuelLive() || Me->bDead || UFirebirdSession::Get(Me)->MenuOpen())
        {
            if (Me->bDead) { M = Mind(); M.Respawned = true; }
            I = FFirebirdInput();
            return;
        }
        M.Delay -= Seconds;
        if (M.Delay <= 0)
        {
            auto* Other = Seat ? Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerPawn(Me, 0)) : Hall->Rival;
            const View V = Observe(Me, Other);
            Action A = M.Decide(Style, V);
            if (Seat == 1 && M.Lock == 1 && FParse::Param(FCommandLine::Get(), TEXT("FBRivetPunch"))) A.Fist = true;   // test only
            M.Misses = V.Visible ? 0 : M.Misses + 1;
            const FVector At = Me->GetActorLocation();
            if (!V.Visible && (M.Misses > 10 || FMath::Abs(At.X) > 750 || FMath::Abs(At.Y) > 725))
                Patrol(Me, M, Seat, A);
            M.Delay = FMath::Max(0., M.Delay + A.Frames / 30.);
            M.Forward = A.Forward;
            M.Right = A.Right;
            M.HoldAim = A.Aim;
            M.HoldFire = A.Fire;
            I = FFirebirdInput();
            I.Look = FVector2D(A.Yaw, A.Pitch);
            I.bFirePressed = A.Fire;
            I.bDash = A.Dash;
            I.bJump = A.Jump;
            I.bReload = A.Reload;
            I.bThrow = A.Throw;
            I.bFist = A.Fist;
            if (FParse::Param(FCommandLine::Get(), TEXT("FBRivetTrace")))
            {
                UE_LOG(LogFirebird, Display, TEXT("RIVET_POSE seat=%d at=%s yaw=%.1f"), Seat, *Me->GetActorLocation().ToString(), Me->GetControlRotation().Yaw);
                UE_LOG(LogFirebird, Display, TEXT("RIVET_INPUT seat=%d t=%.3f seen=%d range=%.2f yaw=%.2f pitch=%.2f move=%.2f,%.2f fire=%d aim=%d dash=%d jump=%d throw=%d fist=%d reload=%d"),
                    Seat, Me->GetWorld()->GetTimeSeconds(), V.Visible, V.Metres, A.Yaw, A.Pitch,
                    A.Forward, A.Right, A.Fire, A.Aim, A.Dash, A.Jump, A.Throw, A.Fist, A.Reload);
            }
        }
        else I = FFirebirdInput();
        I.Move = FVector2D(M.Right, M.Forward);
        I.bFireHeld = M.HoldFire;
        I.bAimHeld = M.HoldAim;
    }

    // Packaged check. Only the isolated test process receives keys, through
    // its own viewport. Walk the front door and restart a completed match.
    void Walk(UWorld* World)
    {
        auto* S = UFirebirdSession::Get(World);
        auto* Client = World->GetGameViewport();
        auto* V = Client ? Client->GetGameViewport() : nullptr;
        if (!V || !S || !UGameplayStatics::GetPlayerPawn(World, 0)) return;
        static int32 Stage = 0, Frames = 0;
        static FKey Held;
        // Session ticks every 250 ms. Release before menu auto-repeat at 400 ms.
        if (Held.IsValid())
        {
            V->OnKeyUp(FGeometry(), FKeyEvent(Held, FModifierKeysState(), 0u, false, 0, 0));
            Held = FKey();
        }
        if (++Frames < (Stage == 0 ? 12 : 3)) return;
        auto Tap = [&](FKey Key)
        {
            Held = Key;
            V->OnKeyDown(FGeometry(), FKeyEvent(Key, FModifierKeysState(), 0u, false, 0, 0));
        };
        auto Shot = [](const TCHAR* File)
        {
            const FString Dir = FPaths::ProjectSavedDir() / TEXT("Rivet");
            IFileManager::Get().MakeDirectory(*Dir, true);
            FScreenshotRequest::RequestScreenshot(Dir / File, true, false);
        };
        auto* Hall = AFBHall::Get(World);
        auto* Player = World->GetFirstPlayerController();
        auto* Hud = Player ? Cast<AFirebirdHUD>(Player->GetHUD()) : nullptr;
        // Look for the row by name, so a new mode or option on the menu does not send the walk elsewhere.
        static int32 Looked = 0;
        auto Fail = [&](const TCHAR* Why)
        {
            UE_LOG(LogFirebird, Error, TEXT("RIVET_WALK %s screen=%d item=%d club=%d"), Why, int32(S->Screen), S->SelectedItem, S->RivetPick);
            Stage = 99;
            FPlatformMisc::RequestExitWithStatus(false, 1);
        };
        auto Seek = [&](FKey Key, auto Match)
        {
            if (Hud && Hud->MenuItems.IsValidIndex(S->SelectedItem) && Match(Hud->MenuItems[S->SelectedItem]))
            {
                Looked = 0;
                return true;
            }
            if (++Looked > 12) Fail(TEXT("row not found"));
            else Tap(Key);
            Frames = 0;
            return false;
        };
        switch (Stage)
        {
        case 0: Tap(EKeys::Enter); break;
        case 1:
            if (!Seek(EKeys::Right, [](const auto& Row) { return Row.Action == "pick_mode" && Row.Label == "Duel"; })) return;
            break;
        case 2: break;
        case 3: case 4: Tap(EKeys::Enter); break;
        case 5:
            if (!Seek(EKeys::Down, [](const auto& Row) { return Row.Action == "rivet"; })) return;
            break;
        case 6: break;
        case 7: Tap(EKeys::Right); break;
        case 8:
            Shot(TEXT("menu.png"));
            if (S->Screen != EFirebirdScreen::PickPlayers || S->RivetPick != Foundry)
            {
                Fail(TEXT("wrong selection"));
                return;
            }
            break;
        case 9: Tap(EKeys::Enter); break;
        case 10:
            if (!Hall || Hall->RivetSeats[1] != Foundry || !Hall->DuelLive()) return;
            Shot(TEXT("duel.png")); break;
        case 11:
            if (!Hall || Hall->Winner < 1) return;
            Shot(TEXT("result.png")); break;
        case 12: Tap(EKeys::R); break;
        case 13:
            if (!Hall || Hall->RivetSeats[1] != Foundry || !Hall->DuelLive()) return;
            S->BackToMenu(TEXT("")); break;
        case 14:
            if (!S->InMenu() || Hall || S->RivetOpponent != None || !World->GetMapName().EndsWith(TEXT("L_LookRoom"))) return;
            UE_LOG(LogFirebird, Display, TEXT("RIVET_WALK_OK"));
            FPlatformMisc::RequestExit(false, TEXT("Rivet walk"));
            break;
        default: return;
        }
        UE_LOG(LogFirebird, Display, TEXT("RIVET_WALK step=%d item=%d"), Stage, S->SelectedItem);
        ++Stage;
        Frames = 0;
    }

    void Finish(AFBHall* Hall)
    {
        const FString Id = FGuid::NewGuid().ToString(EGuidFormats::Digits);
        const FString Folder = FPaths::ProjectSavedDir() / TEXT("Rivet");
        IFileManager::Get().MakeDirectory(*Folder, true);
        const TCHAR* Left = Name(Hall->RivetSeats[0]);
        const TCHAR* Right = Name(Hall->RivetSeats[1]);
        const FString Json = FString::Printf(
            TEXT("{\"format\":1,\"map\":\"L_TownTwinDay\",\"policy\":\"rivet-rt2\",\"left\":\"%s\",\"right\":\"%s\",\"tags\":\"%s\",\"winner\":%d,\"seconds\":%.3f}"),
            Left, Right, *Hall->RivetTags, Hall->Winner, Hall->GetWorld()->GetTimeSeconds());
        if (!FFileHelper::SaveStringToFile(Json, *(Folder / (Id + TEXT(".json"))), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
            UE_LOG(LogFirebird, Warning, TEXT("RIVET could not save local score"));
        UE_LOG(LogFirebird, Display, TEXT("RIVET_RESULT %s"), *Json);
    }
}
