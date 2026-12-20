#include "FBAgent.h"
#include "FirebirdCharacter.h"
#include "FBHall.h"
#include "Hollow.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

bool UFBAgent::ShouldCreateSubsystem(UObject* Outer) const
{
#if WITH_EDITOR
    const TCHAR* Cmd = FCommandLine::Get();
    return Super::ShouldCreateSubsystem(Outer) && CastChecked<UWorld>(Outer)->WorldType == EWorldType::Game
        && FParse::Param(Cmd, TEXT("FBAgent")) && !FParse::Param(Cmd, TEXT("FBAuto"));
#else
    return false;
#endif
}

TStatId UFBAgent::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UFBAgent, STATGROUP_Tickables); }

void UFBAgent::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    bFilm = FParse::Param(FCommandLine::Get(), TEXT("FBFilm"));
    Deadline = FPlatformTime::Seconds() + 180;
    if (World.GetNetMode() != NM_Standalone || !FParse::Value(FCommandLine::Get(), TEXT("FBOut="), Dir) || Dir.IsEmpty())
        FPlatformMisc::RequestExit(false, TEXT("Agent needs a standalone game and an output directory"));
}

void UFBAgent::Observe(AFirebirdCharacter* P, AFBHall* Hall)
{
    auto S = MakeShared<FJsonObject>();
    S->SetNumberField(TEXT("turn"), Turn);
    S->SetNumberField(TEXT("seconds"), GetWorld()->TimeSeconds);
    S->SetStringField(TEXT("map"), GetWorld()->GetMapName());
    S->SetStringField(TEXT("mode"), Hall->bDuel ? TEXT("duel") : Hall->bRush ? TEXT("rush") : TEXT("siege"));
    S->SetNumberField(TEXT("skill"), Hall->RivalSkill);
    S->SetNumberField(TEXT("wave"), Hall->Wave);
    S->SetNumberField(TEXT("countdown"), Hall->Countdown);
    S->SetBoolField(TEXT("pick"), Hall->OffersBlessing() && !P->Choice(Hall->Wave));
    S->SetNumberField(TEXT("score"), P->HallScore);
    S->SetNumberField(TEXT("rival"), IsValid(Hall->Rival) ? Hall->Rival->HallScore : 0);
    S->SetNumberField(TEXT("seat"), P->PlayerIndex + 1);
    S->SetNumberField(TEXT("winner"), Hall->Winner);
    S->SetStringField(TEXT("hero"), P->HeroName());
    S->SetNumberField(TEXT("hp"), P->Health);
    S->SetBoolField(TEXT("dead"), P->bDead);
    S->SetNumberField(TEXT("deaths"), Deaths);
    S->SetNumberField(TEXT("dash"), P->DashCharge);
    S->SetNumberField(TEXT("bell"), P->BellRemaining());
    S->SetNumberField(TEXT("tinder"), P->TinderCooldown);
    S->SetStringField(TEXT("gun"), P->Weapon().Id);
    S->SetNumberField(TEXT("ammo"), P->Drum);
    S->SetNumberField(TEXT("sparks"), P->Sparks);
    S->SetNumberField(TEXT("reload"), P->ReloadT);
    S->SetNumberField(TEXT("shots"), P->GetBodyShotSerial());
    S->SetNumberField(TEXT("instant_shots"), InstantShots);
    S->SetNumberField(TEXT("instant_hits"), InstantHits);
    S->SetNumberField(TEXT("hits"), P->ConfirmedHits);
    S->SetNumberField(TEXT("breaks"), P->Breaks);
    S->SetNumberField(TEXT("releases"), P->Releases);
    S->SetNumberField(TEXT("dashes"), P->Dashes);
    S->SetNumberField(TEXT("slides"), P->Slides);
    S->SetNumberField(TEXT("speed"), P->HorizontalSpeed());
    S->SetNumberField(TEXT("pitch"), FRotator::NormalizeAxis(P->GetControlRotation().Pitch));
    S->SetNumberField(TEXT("yaw"), P->GetControlRotation().Yaw);
    S->SetBoolField(TEXT("picture"), bPicture);
    if (bFilm) S->SetNumberField(TEXT("film_frame"), FilmFrame);

    // Only screen-space contacts with line of sight. No enemy roster, navigation,
    // hidden health, aim assist or omniscient target coordinates.
    TArray<TSharedPtr<FJsonValue>> Contacts;
    auto* PC = CastChecked<APlayerController>(P->GetController());
    int32 Width, Height;
    PC->GetViewportSize(Width, Height);
    const FVector Eye = P->Camera->GetComponentLocation();
    auto See = [&](AActor* Actor, const TCHAR* Kind, double Offset = 0.)
    {
        const FVector At = Actor->GetActorLocation() + FVector(0, 0, Offset);
        FVector2D Point;
        if (P->bDead || !PC->ProjectWorldLocationToScreen(At, Point) ||
            Point.X < 0 || Point.Y < 0 || Point.X >= Width || Point.Y >= Height) return;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(FBAgentSight), false, P);
        Q.AddIgnoredActor(Actor);
        if (GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Q)) return;
        const FRotator Delta = ((At - Eye).Rotation() - P->GetControlRotation()).GetNormalized();
        auto C = MakeShared<FJsonObject>();
        C->SetStringField(TEXT("kind"), Kind);
        C->SetNumberField(TEXT("yaw"), Delta.Yaw);
        C->SetNumberField(TEXT("pitch"), Delta.Pitch);
        C->SetNumberField(TEXT("metres"), FVector::Distance(At, Eye) / 100.);
        Contacts.Add(MakeShared<FJsonValueObject>(C));
    };
    if (Hall->bDuel && IsValid(Hall->Rival) && !Hall->Rival->bDead && !Hall->Rival->IsHidden())
    {
        See(Hall->Rival, TEXT("rival"));
        // A waist-high wall can conceal the centre while the upper body is exposed.
        if (Contacts.IsEmpty()) See(Hall->Rival, TEXT("rival"), 42.);
        // Over a basin or crate only the head can show; a player still reads that.
        if (Contacts.IsEmpty()) See(Hall->Rival, TEXT("rival"), 70.);
    }
    if (!Hall->bDuel)
        for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
            if (It->IsAlive() && !It->IsHidden())
                See(*It, It->IsCracked() ? TEXT("cracked") : It->State == EHollowState::Windup ? TEXT("windup") : TEXT("enemy"));
    S->SetArrayField(TEXT("visible"), Contacts);

    if (bPicture) FScreenshotRequest::RequestScreenshot(Dir / FString::Printf(TEXT("frame-%d.png"), Turn), true, false);
    FString Json;
    FJsonSerializer::Serialize(S, TJsonWriterFactory<>::Create(&Json));
    const FString Path = Dir / FString::Printf(TEXT("state-%d.json"), Turn);
    const FString Tmp = Path + TEXT(".tmp");
    if (!FFileHelper::SaveStringToFile(Json, *Tmp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) ||
        !IFileManager::Get().Move(*Path, *Tmp, false))
        FPlatformMisc::RequestExit(false, TEXT("Cannot publish agent state"));
}

void UFBAgent::Act(AFirebirdCharacter* P, AFBHall* Hall, const FJsonObject& Action)
{
    auto Number = [&](const TCHAR* Key, double Limit)
    {
        double V = 0;
        return Action.TryGetNumberField(Key, V) && FMath::IsFinite(V) ? FMath::Clamp(V, -Limit, Limit) : 0.;
    };
    auto Down = [&](const TCHAR* Key) { bool B = false; return Action.TryGetBoolField(Key, B) && B; };
    FramesLeft = FMath::Max(1, int32(Number(TEXT("frames"), 90)));
    bPicture = Down(TEXT("picture"));
    auto& I = P->Input;
    I = FFirebirdInput();
    I.Move = FVector2D(Number(TEXT("right"), 1), Number(TEXT("forward"), 1));
    I.Look = FVector2D(Number(TEXT("yaw"), 180), Number(TEXT("pitch"), 90));
    I.bFirePressed = I.bFireHeld = Down(TEXT("fire"));
    I.bAimHeld = Down(TEXT("aim"));
    I.bCrouchPressed = I.bCrouchHeld = Down(TEXT("crouch"));
    I.bJump = Down(TEXT("jump"));
    I.bDash = Down(TEXT("dash"));
    I.bBell = Down(TEXT("bell"));
    I.bFist = Down(TEXT("fist"));
    I.bReload = Down(TEXT("reload"));
    I.bThrow = Down(TEXT("throw"));
    I.bUse = Down(TEXT("use"));
    I.Slot = FMath::Max(0, int32(Number(TEXT("slot"), 3)));
    const int32 Pick = int32(Number(TEXT("blessing"), 3));
    if (Pick > 0 && Hall->OffersBlessing() && !P->Choice(Hall->Wave)) P->Server_Blessing(Hall->Wave, Pick);
}

void UFBAgent::Tick(float Dt)
{
    Super::Tick(Dt);
    if (Dir.IsEmpty() || GetWorld()->GetNetMode() != NM_Standalone) return;
    if (FPlatformTime::Seconds() > Deadline || FPaths::FileExists(Dir / TEXT("stop")))
    {
        FPlatformMisc::RequestExit(false, TEXT("Agent finished or idle"));
        return;
    }
    auto* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
    auto* Hall = AFBHall::Get(GetWorld());
    if (!P || !Hall || !P->IsLocallyControlled()) return;
    P->bAutoDriven = true;
    if (FramesLeft > 0)
    {
        if (P->bDead && !bWasDead) ++Deaths;
        bWasDead = P->bDead;
        // One rendered view per simulation tick, never a frame while waiting for a decision.
        // On decision boundaries use the regular observation PNG for that frame.
        if (bFilm && Turn > 0) ++FilmFrame;
        if (--FramesLeft > 0 && Hall->Winner < 0)
        {
            if (bFilm && Turn > 0)
                FScreenshotRequest::RequestScreenshot(Dir / FString::Printf(TEXT("film-%d.png"), FilmFrame), true, false);
            return;
        }
        FramesLeft = 0;
        P->Input = FFirebirdInput();
        if (!UGameplayStatics::SetGamePaused(this, true))
        {
            FPlatformMisc::RequestExit(false, TEXT("Agent could not pause"));
            return;
        }
        Deadline = FPlatformTime::Seconds() + 180;
        bPicture |= bFilm || Hall->Winner >= 0;
        Observe(P, Hall);
        return;
    }
    const FString Path = Dir / FString::Printf(TEXT("action-%d.json"), Turn);
    if (Hall->Winner >= 0 || !FPaths::FileExists(Path))
    {
        FPlatformProcess::Sleep(.025f);
        return;
    }
    FString Text;
    TSharedPtr<FJsonObject> Action;
    if (!FFileHelper::LoadFileToString(Text, *Path) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Action) || !Action.IsValid() ||
        !UGameplayStatics::SetGamePaused(this, false))
    {
        FPlatformMisc::RequestExit(false, TEXT("Invalid agent action or cannot resume"));
        return;
    }
    Act(P, Hall, *Action);
    ++Turn;
}
