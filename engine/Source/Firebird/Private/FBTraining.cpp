#include "FBTraining.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "FBWeaponPickup.h"
#include "FBWeapons.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static FString TrainingFile() { return FPaths::ProjectSavedDir() / TEXT("Firebird") / TEXT("training.json"); }

void UFBTraining::OnWorldBeginPlay(UWorld& InWorld)
{
    Super::OnWorldBeginPlay(InWorld);
    bActive = InWorld.GetMapName().Contains(TEXT("L_TrainingYard"));
    if (!bActive) return;
    static const FName TargetTag(TEXT("TR_Target")), BellTag(TEXT("TR_Bell")), RackTag(TEXT("TR_Rack"));
    for (TActorIterator<AActor> It(&InWorld); It; ++It)
    {
        const TArray<FName>& Tags = It->Tags;
        if (Tags.Contains(TargetTag) && Tags.Num() >= 3)
        {
            FMan& M = Men.FindOrAdd(Tags[2]);
            M.Parts.Add(*It);
            M.At = It->GetActorLocation();
        }
        else if (Tags.Contains(BellTag) && Tags.Num() >= 3)
        {
            if (Tags[2] == TEXT("Start")) StartAt = It->GetActorLocation();
            if (Tags[2] == TEXT("Finish")) FinishAt = It->GetActorLocation();
        }
        else if (Tags.Contains(RackTag) && Tags.Num() >= 3)
        {
            FRack R;
            R.At = It->GetActorLocation() + FVector(0, -140, 0);
            for (uint8 K = 0; K < uint8(EFBWeapon::Count); ++K)
                if (FString(FBWeapons::Get(K).Name).Replace(TEXT(" "), TEXT("")).Equals(Tags[2].ToString(), ESearchCase::IgnoreCase)) R.Kind = K;
            if (R.Kind != 255) Racks.Add(R);
        }
    }
    FString Text;
    if (FFileHelper::LoadFileToString(Text, *TrainingFile()))
    {
        TSharedPtr<FJsonObject> J;
        if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) && J.IsValid()) BestTime = J->GetNumberField(TEXT("best"));
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_TRAIN ready: %d men, %d racks, start %s, finish %s, best %.2f"),
        Men.Num(), Racks.Num(), *StartAt.ToString(), *FinishAt.ToString(), BestTime);
}

int32 UFBTraining::Down() const
{
    int32 N = 0;
    for (const auto& M : Men) N += M.Value.bDown ? 1 : 0;
    return N;
}

TArray<FVector> UFBTraining::TargetSpots() const
{
    TArray<FVector> Out;
    for (const auto& M : Men) if (!M.Value.bDown) Out.Add(M.Value.At);
    return Out;
}

void UFBTraining::Struck(AActor* By, AActor* Actor)
{
    if (!Actor || !Actor->Tags.Contains(FName(TEXT("TR_Target"))) || Actor->Tags.Num() < 3) return;
    UFBTraining* T = Actor->GetWorld() ? Actor->GetWorld()->GetSubsystem<UFBTraining>() : nullptr;
    if (!T || !T->bActive) return;
    FMan* M = T->Men.Find(Actor->Tags[2]);
    if (!M || M->bDown) return;
    M->bDown = true;
    for (auto& Part : M->Parts)
        if (AActor* A = Part.Get()) { A->SetActorHiddenInGame(true); A->SetActorEnableCollision(false); }
    UE_LOG(LogFirebird, Display, TEXT("FB_TRAIN down %s at %.2f s (%d/%d)"), *Actor->Tags[2].ToString(), T->Clock, T->Down(), T->Total());
}

void UFBTraining::Reset()
{
    bRunning = bFinished = false;
    Clock = 0.f;
    for (auto& M : Men)
    {
        M.Value.bDown = false;
        for (auto& Part : M.Value.Parts)
            if (AActor* A = Part.Get()) { A->SetActorHiddenInGame(false); A->SetActorEnableCollision(true); }
    }
}

void UFBTraining::Finish()
{
    bRunning = false;
    bFinished = true;
    ++Runs;
    const int32 Missed = Total() - Down();
    LastTime = Clock + MissPenalty * Missed;
    const bool bBest = BestTime < 0.f || LastTime < BestTime;
    if (bBest)
    {
        BestTime = LastTime;
        FFileHelper::SaveStringToFile(FString::Printf(TEXT("{ \"best\": %.3f }"), BestTime), *TrainingFile());
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_TRAIN finish %.2f s (clock %.2f, missed %d, best %.2f%s)"), LastTime, Clock, Missed, BestTime, bBest ? TEXT(", new best") : TEXT(""));
}

void UFBTraining::Tick(float Dt)
{
    UWorld* W = GetWorld();
    AFirebirdCharacter* P = W ? Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(W, 0)) : nullptr;
    if (!P) return;
    // the gun racks: a pickup on each, filled again a moment after it is taken
    if (W->GetNetMode() != NM_Client)
        for (FRack& R : Racks)
        {
            if (!R.Pickup.IsValid())
            {
                R.Pickup = W->SpawnActor<AFBWeaponPickup>(R.At, FRotator::ZeroRotator);
                if (R.Pickup.IsValid()) R.Pickup->Fill(R.Kind, 0);
            }
            else if (!R.Pickup->IsReady() && R.Pickup->EmptyFor > 1.5f) R.Pickup->Fill(R.Kind, 0);
        }
    const float X = P->GetActorLocation().X;
    if (X < StartAt.X + 60.f && (bRunning || bFinished)) Reset();                   // back at the start: go again
    if (!bRunning && !bFinished && X > StartAt.X + 120.f) { bRunning = true; Clock = 0.f; }
    if (bRunning)
    {
        Clock += Dt;
        if (FVector::Dist2D(P->GetActorLocation(), FinishAt) < 260.f) Finish();
    }
    // the clock, on the banner line
    SayT -= Dt;
    if (SayT > 0.f) return;
    SayT = .1f;
    auto* PC = Cast<APlayerController>(P->GetController());
    auto* HUD = PC ? Cast<AFirebirdHUD>(PC->GetHUD()) : nullptr;
    if (!HUD) return;
    const FString Best = BestTime >= 0.f ? FString::Printf(TEXT("   best %.2f"), BestTime) : FString();
    if (bRunning) HUD->Say(FString::Printf(TEXT("DRILL YARD: %.1f s   men %d/%d%s"), Clock, Down(), Total(), *Best), .3f, FBUI::Gold);
    else if (bFinished) HUD->Say(FString::Printf(TEXT("DRILL YARD: %.2f s (%d missed, +%.0f s)%s   walk back to the start bell to go again"),
        LastTime, Total() - Down(), MissPenalty * (Total() - Down()), *Best), .3f, FBUI::Gold);
    else HUD->Say(FString::Printf(TEXT("DRILL YARD: run past the bell to start the clock. Shoot every straw man.%s"), *Best), .3f, FBUI::Aether);
}
