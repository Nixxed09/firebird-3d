#include "FBShoulder.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "FBHall.h"
#include "ForgeTitan.h"
#include "Hollow.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"

static FString ShoulderDir()
{
    FString Dir;
    if (!FParse::Value(FCommandLine::Get(), TEXT("FBShoulder="), Dir))
        Dir = FPlatformMisc::GetEnvironmentVariable(TEXT("FIREBIRD_SHOULDER"));
    return Dir;
}

bool UFBShoulder::ShouldCreateSubsystem(UObject* Outer) const
{
    return Super::ShouldCreateSubsystem(Outer) && CastChecked<UWorld>(Outer)->WorldType == EWorldType::Game
        && !FParse::Param(FCommandLine::Get(), TEXT("FBAuto")) && !ShoulderDir().IsEmpty();
}

TStatId UFBShoulder::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UFBShoulder, STATGROUP_Tickables); }

void UFBShoulder::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    Dir = ShoulderDir();
    IFileManager::Get().MakeDirectory(*Dir, true);
}

void UFBShoulder::Publish(AFirebirdCharacter* P, AFBHall* Hall)
{
    auto S = MakeShared<FJsonObject>();
    S->SetNumberField(TEXT("seconds"), GetWorld()->TimeSeconds);
    S->SetStringField(TEXT("mode"), Hall->bDuel ? TEXT("duel") : Hall->bRush ? TEXT("rush") : TEXT("siege"));
    S->SetNumberField(TEXT("wave"), Hall->Wave);
    S->SetNumberField(TEXT("countdown"), Hall->Countdown);
    S->SetNumberField(TEXT("winner"), Hall->Winner);
    S->SetNumberField(TEXT("hp"), P->Health);
    S->SetBoolField(TEXT("dead"), P->bDead);
    S->SetNumberField(TEXT("ammo"), P->Drum);
    S->SetBoolField(TEXT("reloading"), P->ReloadT > 0);
    S->SetNumberField(TEXT("heard"), Heard);

    // Everything in the yard, told the way a teammate would say it: where it is from the player.
    auto* PC = Cast<APlayerController>(P->GetController());
    int32 Width = 0, Height = 0;
    if (PC) PC->GetViewportSize(Width, Height);
    const FVector Eye = P->Camera->GetComponentLocation();
    const FRotator View = P->GetControlRotation();
    TArray<TSharedPtr<FJsonValue>> Things;
    Marked.Reset();
    auto Tell = [&](AActor* Actor, const TCHAR* Kind)
    {
        const FVector At = Actor->GetActorLocation();
        const double Bearing = FRotator::NormalizeAxis((At - Eye).Rotation().Yaw - View.Yaw);
        FVector2D Point;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(FBShoulderSight), false, P);
        Q.AddIgnoredActor(Actor);
        const bool bOnScreen = PC && PC->ProjectWorldLocationToScreen(At, Point) &&
            Point.X >= 0 && Point.Y >= 0 && Point.X < Width && Point.Y < Height;
        const int32 Id = Things.Num() + 1;
        Marked.Add(Id, Actor);
        auto T = MakeShared<FJsonObject>();
        T->SetNumberField(TEXT("id"), Id);
        T->SetStringField(TEXT("kind"), Kind);
        T->SetNumberField(TEXT("bearing"), FMath::RoundToInt(Bearing));
        T->SetNumberField(TEXT("clock"), (FMath::RoundToInt(Bearing / 30.) + 11) % 12 + 1);
        T->SetNumberField(TEXT("metres"), FMath::RoundToInt(FVector::Distance(At, Eye) / 100.));
        T->SetNumberField(TEXT("higher"), FMath::RoundToInt((At.Z - Eye.Z) / 100.));
        T->SetBoolField(TEXT("player_sees"), bOnScreen && !GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Q));
        Things.Add(MakeShared<FJsonValueObject>(T));
    };
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        if (It->IsAlive() && !It->IsHidden())
            Tell(*It, It->IsA<AForgeTitan>() ? TEXT("titan") : It->IsCracked() ? TEXT("cracked")
                : It->State == EHollowState::Windup ? TEXT("windup") : TEXT("enemy"));
    if (Hall->bDuel && IsValid(Hall->Rival) && !Hall->Rival->bDead && !Hall->Rival->IsHidden()) Tell(Hall->Rival, TEXT("rival"));
    S->SetArrayField(TEXT("yard"), Things);

    FString Json;
    FJsonSerializer::Serialize(S, TJsonWriterFactory<>::Create(&Json));
    const FString Path = Dir / TEXT("yard.json");
    const FString Tmp = Path + TEXT(".tmp");
    if (FFileHelper::SaveStringToFile(Json, *Tmp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        IFileManager::Get().Move(*Path, *Tmp, true);
}

void UFBShoulder::Hear(AFirebirdCharacter* P)
{
    FString Text;
    TSharedPtr<FJsonObject> Call;
    if (!FFileHelper::LoadFileToString(Text, *(Dir / TEXT("call.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Call) || !Call.IsValid()) return;
    int32 Serial = 0;
    FString Say, Name, Colour;
    if (!Call->TryGetNumberField(TEXT("serial"), Serial) || Serial <= Heard) return;
    Heard = Serial;
    Call->TryGetStringField(TEXT("say"), Say);
    Call->TryGetStringField(TEXT("name"), Name);
    Call->TryGetStringField(TEXT("colour"), Colour);
    Say = Say.Left(90).Replace(TEXT("\n"), TEXT(" "));
    auto* PC = Cast<APlayerController>(P->GetController());
    auto* HUD = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
    if (!HUD || Say.IsEmpty()) return;
    const FLinearColor Tint = Colour.Len() == 7 ? FLinearColor(FColor::FromHex(Colour)) : FBUI::Aether;
    HUD->Say(Name.IsEmpty() ? Say : Name.Left(40) + TEXT(": ") + Say, 5.f, Tint);
    int32 Mark = 0;
    if (Call->TryGetNumberField(TEXT("mark"), Mark))
        if (const auto* Found = Marked.Find(Mark); Found && Found->IsValid())
            HUD->ShowPing((*Found)->GetActorLocation(), Name.Left(40), true, 99);
    UE_LOG(LogTemp, Display, TEXT("FB_EVENT shoulder_call serial=%d seconds=%.2f"), Serial, GetWorld()->TimeSeconds);
}

void UFBShoulder::Tick(float Dt)
{
    Super::Tick(Dt);
    if (Dir.IsEmpty()) return;
    auto* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
    auto* Hall = AFBHall::Get(GetWorld());
    if (!P || !Hall || !P->IsLocallyControlled()) return;
    const double Now = GetWorld()->TimeSeconds;
    if (Now >= NextHear)
    {
        NextHear = Now + .2;
        Hear(P);
    }
    if (Now >= NextPublish)
    {
        NextPublish = Now + .5;
        Publish(P, Hall);
    }
}
