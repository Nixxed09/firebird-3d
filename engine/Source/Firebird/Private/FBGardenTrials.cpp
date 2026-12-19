#include "FBGardenTrials.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdSession.h"
#include "Engine/GameViewportClient.h"
#include "Slate/SceneViewport.h"
#include "Input/Events.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformMisc.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

// All places are from tools/editor/build_jump_garden.py (L_TownGardenDay). Capsule half height 92.
static constexpr float Feet = 92.f;

void UFBGardenTrials::OnWorldBeginPlay(UWorld& InWorld)
{
    Super::OnWorldBeginPlay(InWorld);
    const TCHAR* Cmd = FCommandLine::Get();
    bActive = FParse::Param(Cmd, TEXT("FBGarden")) && InWorld.GetMapName().Contains(TEXT("L_TownGarden"));
    if (!bActive) return;
    if (!FParse::Value(Cmd, TEXT("FBOut="), OutDir) || OutDir.IsEmpty()) OutDir = FPaths::ProjectSavedDir() / TEXT("fb-garden");
    if (UFirebirdSession* S = UFirebirdSession::Get(&InWorld)) S->Mode = EFirebirdSessionMode::Solo;
    Plan();
    UE_LOG(LogFirebird, Display, TEXT("FB_GARDEN start: %d tries, out %s"), Tries.Num(), *OutDir);
}

TStatId UFBGardenTrials::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UFBGardenTrials, STATGROUP_Tickables); }
bool UFBGardenTrials::DoesSupportWorldType(const EWorldType::Type W) const { return W == EWorldType::Game || W == EWorldType::PIE; }

void UFBGardenTrials::Plan()
{
    FString Want = TEXT("both");
    FParse::Value(FCommandLine::Get(), TEXT("FBDevice="), Want);
    TArray<FString> Devices;
    if (Want != TEXT("pad")) Devices.Add(TEXT("keys"));
    if (Want != TEXT("keys")) Devices.Add(TEXT("pad"));
    FString Only;   // -FBOnly=<part of a jump name>: try just those jumps
    FParse::Value(FCommandLine::Get(), TEXT("FBOnly="), Only);
    const float JumpAts[] = { -90.f, -45.f, 0.f, 45.f, 90.f, 135.f };
    const float Dash1s[] = { 0.05f, 0.15f, 0.25f, 0.35f, 0.45f };

    for (const FString& D : Devices)
    {
        auto Gap = [&](const TCHAR* Name, FVector Start, float Yaw, float Edge, FVector Goal, FVector2D Half, bool bDash, bool bTwo)
        {
            for (float J : JumpAts)
            {
                TArray<float> D1s; if (bDash) { D1s.Append(Dash1s, UE_ARRAY_COUNT(Dash1s)); D1s.Add(-1.f); } else D1s.Add(-1.f);
                for (float D1 : D1s)
                {
                    TArray<float> D2s; if (bTwo && D1 >= 0.f) D2s = { 0.17f, 0.27f, 0.37f }; else D2s = { -1.f };
                    for (float D2 : D2s)
                    {
                        FTry X; X.Jump = Name; X.Device = D; X.Kind = EKind::Gap; X.Start = Start; X.Yaw = Yaw; X.Edge = Edge;
                        X.JumpAt = J; X.Dash1 = D1; X.Dash2 = D2; X.Goal = Goal; X.GoalHalf = Half;
                        Tries.Add(X);
                    }
                }
            }
        };
        // the practice line: landing stones 4 m deep, tops at 0, in a channel 100 deep (y -1720..-1480)
        Gap(TEXT("line_650_gold"),   FVector(-2120, -1600, Feet + 8), 0.f, 220.f, FVector(-1050, -1600, 0), FVector2D(200, 120), false, false);
        Gap(TEXT("line_950_green"),  FVector(-1220, -1600, Feet + 8), 0.f, 370.f, FVector(300, -1600, 0),   FVector2D(200, 120), true, false);
        Gap(TEXT("line_1350_red"),   FVector(130, -1600, Feet + 8),   0.f, 370.f, FVector(2000, -1600, 0),  FVector2D(150, 120), true, true);
        // the real dash gap: east tree platform (x 1800..2150, top 420) to the palm-house roof (x -700..700, top 420)
        Gap(TEXT("tree_to_roof_1100"), FVector(2110, -180, 420 + Feet + 8), 180.f, 310.f, FVector(480, -180, 420), FVector2D(220, 300), true, false);

        // stump to stump, from standing on a small top: hold forward a while, jump soon after
        auto Hop = [&](const TCHAR* Name, FVector From, float FromTop, FVector To, float ToTop, float Radius)
        {
            const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(To.Y - From.Y, To.X - From.X));
            for (float H : { 0.10f, 0.15f, 0.20f, 0.25f, 0.30f, 0.40f })
                for (float JD : { 0.f, 0.04f, 0.08f })
                {
                    FTry X; X.Jump = Name; X.Device = D; X.Kind = EKind::Hop; X.Start = FVector(From.X, From.Y, FromTop + Feet + 8);
                    X.Yaw = Yaw; X.Hold = H; X.JumpDelay = JD; X.Goal = FVector(To.X, To.Y, ToTop); X.GoalHalf = FVector2D(Radius, Radius);
                    Tries.Add(X);
                }
        };
        // roof to the first palm stump (430,0) top 525: a short hop from beside it, like a player would
        Hop(TEXT("roof_to_stump1"), FVector(430, -260, 0), 420, FVector(430, 0, 0), 525, 110);
        Hop(TEXT("stump1_to_stump2"), FVector(430, 0, 0), 525, FVector(560, 380, 0), 630, 110);
        Hop(TEXT("stump2_to_stump3"), FVector(560, 380, 0), 630, FVector(260, 640, 0), 735, 110);
        Hop(TEXT("stump3_to_nest"),   FVector(260, 640, 0), 735, FVector(-120, 820, 0), 840, 190);

        // the terraces: four 105 steps going -Y (edges at y 1140, 980, 820, 660), top at 420
        for (float J : { 20.f, 60.f, 100.f, 140.f, 180.f })
        {
            FTry X; X.Jump = TEXT("terrace_climb"); X.Device = D; X.Kind = EKind::Climb; X.Start = FVector(0, 1400, Feet + 8);
            X.Yaw = -90.f; X.JumpAt = J; X.Goal = FVector(0, 600, 420);
            Tries.Add(X);
        }
        // slide under the east fallen log (x 1080..1220, 110 clear underneath) running west along y = 0
        for (float J : { 50.f, 150.f, 250.f, 350.f, 450.f, 600.f })
        {
            FTry X; X.Jump = TEXT("slide_under_log"); X.Device = D; X.Kind = EKind::Slide; X.Start = FVector(1900, 0, Feet + 8);
            X.Yaw = 180.f; X.Edge = 680.f; X.JumpAt = J;
            Tries.Add(X);
        }
    }
    if (!Only.IsEmpty()) Tries.RemoveAll([&](const FTry& X) { return !X.Jump.Contains(Only); });
}

FKey UFBGardenTrials::KJump() const   { return Tries[Index].Device == TEXT("pad") ? EKeys::Gamepad_FaceButton_Bottom : EKeys::SpaceBar; }
FKey UFBGardenTrials::KDash() const   { return Tries[Index].Device == TEXT("pad") ? EKeys::Gamepad_RightShoulder : EKeys::LeftShift; }
FKey UFBGardenTrials::KCrouch() const { return Tries[Index].Device == TEXT("pad") ? EKeys::Gamepad_FaceButton_Right : EKeys::LeftControl; }

void UFBGardenTrials::Press(const FKey& Key, bool bDown)
{
    UGameViewportClient* Client = GetWorld()->GetGameViewport();
    FSceneViewport* V = Client ? Client->GetGameViewport() : nullptr;
    if (!V) return;
    const FKeyEvent E(Key, FModifierKeysState(), 0u, false, 0, 0);
    if (bDown) { V->OnKeyDown(FGeometry(), E); Held.AddUnique(Key); }
    else { V->OnKeyUp(FGeometry(), E); Held.Remove(Key); }
}

void UFBGardenTrials::Stick(float Forward)
{
    UGameViewportClient* Client = GetWorld()->GetGameViewport();
    if (FSceneViewport* V = Client ? Client->GetGameViewport() : nullptr)
        V->OnAnalogValueChanged(FGeometry(), FAnalogInputEvent(EKeys::Gamepad_LeftY, FModifierKeysState(), 0u, false, 0, 0, Forward));
}

void UFBGardenTrials::ReleaseAll()
{
    for (const FKey& K : TArray<FKey>(Held)) Press(K, false);
    ToRelease.Reset();
    Stick(0.f);
}

void UFBGardenTrials::Tick(float Dt)
{
    AFirebirdCharacter* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(GetWorld(), 0));
    if (!P) return;
    TotalT += Dt;
    T += Dt;
    if (TotalT < 3.f)
    {
#if WITH_EDITOR
        if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
        return;
    }
    if (Index >= Tries.Num()) return;

    // taps let go after three frames, so "just pressed" is seen once
    for (int32 i = ToRelease.Num() - 1; i >= 0; --i)
        if (--ToRelease[i].Value <= 0) { Press(ToRelease[i].Key, false); ToRelease.RemoveAt(i); }
    auto Tap = [&](const FKey& K) { Press(K, true); ToRelease.Add({ K, 3 }); };

    FTry& X = Tries[Index];
    const bool bPad = X.Device == TEXT("pad");
    UCharacterMovementComponent* M = P->GetCharacterMovement();
    const FVector Dir = FRotator(0, X.Yaw, 0).Vector();
    const FVector Right = FRotator(0, X.Yaw + 90.f, 0).Vector();
    const FVector Loc = P->GetActorLocation();
    auto Forward = [&](bool bOn)
    {
        if (bPad) Stick(bOn ? 1.f : 0.f);
        else if (bOn != Held.Contains(EKeys::W)) Press(EKeys::W, bOn);
    };
    auto Done = [&](bool bOk, const FString& Note)
    {
        X.bOk = bOk; X.Note = Note;
        UE_LOG(LogFirebird, Display, TEXT("FB_GARDEN %s %s jump@%.0f d1=%.2f d2=%.2f hold=%.2f -> %s %s"),
            *X.Jump, *X.Device, X.JumpAt, X.Dash1, X.Dash2, X.Hold, bOk ? TEXT("OK") : TEXT("MISS"), *Note);
        ReleaseAll();
        ++Index; Phase = 0; T = 0.f;
        if (Index >= Tries.Num()) { Write(); FPlatformMisc::RequestExit(false, TEXT("FBGarden")); }
    };

    switch (Phase)
    {
    case 0:     // put the Firebird at the start, standing, full dashes
        ReleaseAll();
        P->TeleportOwned(X.Start, X.Yaw);
        M->StopMovementImmediately();
        P->DashCharge = float(P->DashCharges);
        JumpT = Dash1T = -1.f; Dashes = 0; bJumped = bCrouched = bLeftGround = false;
        Phase = 1; T = 0.f;
        break;
    case 1:     // settle (and let a crouch stand back up)
        if (T > 0.5f && M->IsMovingOnGround()) { Phase = 2; T = 0.f; }
        else if (T > 2.f) Done(false, TEXT("start not on the ground"));
        break;
    case 2:
    {
        const float S = FVector::DotProduct(Loc - X.Start, Dir);
        if (!M->IsMovingOnGround()) bLeftGround = true;
        if (P->Dashes > 0 && Dashes == 0 && Dash1T < 0.f) {}   // (counter only)

        if (X.Kind == EKind::Gap || X.Kind == EKind::Hop)
        {
            if (X.Kind == EKind::Gap) Forward(true);
            else Forward(T < X.Hold);
            const bool bJumpNow = X.Kind == EKind::Gap ? S >= X.Edge - X.JumpAt : T >= X.JumpDelay;
            if (!bJumped && bJumpNow) { Tap(KJump()); bJumped = true; JumpT = T; }
            if (JumpT >= 0.f && X.Dash1 >= 0.f && Dashes == 0 && T - JumpT >= X.Dash1) { Tap(KDash()); Dashes = 1; Dash1T = T; }
            if (Dash1T >= 0.f && X.Dash2 >= 0.f && Dashes == 1 && T - Dash1T >= X.Dash2) { Tap(KDash()); Dashes = 2; }
            const bool bLanded = bLeftGround && M->IsMovingOnGround() && T - FMath::Max(0.f, JumpT) > 0.08f;
            if (bLanded)
            {
                const FVector Rel = Loc - FVector(X.Goal.X, X.Goal.Y, 0);
                const float Along = FVector::DotProduct(Rel, X.Kind == EKind::Gap ? Dir : FVector::ForwardVector);
                const float Across = FVector::DotProduct(Rel, X.Kind == EKind::Gap ? Right : FVector::RightVector);
                const bool bHigh = Loc.Z >= X.Goal.Z + Feet - 20.f;
                const bool bOn = X.Kind == EKind::Gap
                    ? FMath::Abs(Along) <= X.GoalHalf.X + 30.f && FMath::Abs(Across) <= X.GoalHalf.Y + 30.f
                    : FVector2D(Rel.X, Rel.Y).Size() <= X.GoalHalf.X + 30.f;
                const float Past = FVector::DotProduct(Loc - FVector(X.Goal.X, X.Goal.Y, 0), Dir);
                Done(bOn && bHigh, FString::Printf(TEXT("landed %s at %.0f from the goal centre, z %.0f, dashes %d%s"),
                    bOn && bHigh ? TEXT("on target") : (Loc.Z < X.Goal.Z + Feet - 20.f ? TEXT("low") : TEXT("off target")),
                    Past, Loc.Z - Feet, P->Dashes, bJumped ? TEXT("") : TEXT(", never jumped")));
            }
            else if (Loc.Z < X.Start.Z - 300.f || T > 4.f) Done(false, FString::Printf(TEXT("fell or timed out at %.0f past start, z %.0f"), S, Loc.Z - Feet));
        }
        else if (X.Kind == EKind::Climb)
        {
            Forward(true);
            static const float Edges[] = { 1140.f, 980.f, 820.f, 660.f };
            float Ahead = 99999.f;
            for (float E : Edges) if (E < Loc.Y - 34.f) { Ahead = Loc.Y - 34.f - E; break; }
            if (M->IsMovingOnGround() && Ahead <= X.JumpAt && (JumpT < 0.f || T - JumpT > 0.2f)) { Tap(KJump()); JumpT = T; }
            if (Loc.Z >= X.Goal.Z + Feet - 15.f && M->IsMovingOnGround()) Done(true, FString::Printf(TEXT("on the roof in %.2f s"), T));
            else if (T > 6.f) Done(false, FString::Printf(TEXT("stuck at y %.0f, z %.0f"), Loc.Y, Loc.Z - Feet));
        }
        else    // Slide
        {
            Forward(true);
            if (!bCrouched && S >= X.Edge - X.JumpAt) { Press(KCrouch(), true); bCrouched = true; JumpT = T; }
            if (S >= X.Edge + 220.f) Done(true, FString::Printf(TEXT("under the log in %.2f s (crouch at %.2f s, slides %d)"), T, JumpT, P->Slides));
            else if (T > 3.f) Done(false, FString::Printf(TEXT("blocked at %.0f of %.0f"), S, X.Edge + 220.f));
        }
        break;
    }
    default: break;
    }
}

void UFBGardenTrials::Write()
{
    FString Rows;
    TMap<FString, FIntPoint> Groups;   // jump|device -> (ok, total)
    TArray<FString> Order;
    for (const FTry& X : Tries)
    {
        Rows += FString::Printf(TEXT("%s    {\"jump\":\"%s\",\"device\":\"%s\",\"jump_at\":%.0f,\"dash1\":%.2f,\"dash2\":%.2f,\"hold\":%.2f,\"jump_delay\":%.2f,\"ok\":%s,\"note\":\"%s\"}"),
            Rows.IsEmpty() ? TEXT("") : TEXT(",\n"), *X.Jump, *X.Device, X.JumpAt, X.Dash1, X.Dash2, X.Hold, X.JumpDelay,
            X.bOk ? TEXT("true") : TEXT("false"), *X.Note.Replace(TEXT("\""), TEXT("'")));
        const FString K = X.Jump + TEXT("|") + X.Device;
        if (!Groups.Contains(K)) Order.Add(K);
        FIntPoint& G = Groups.FindOrAdd(K);
        G.X += X.bOk ? 1 : 0; G.Y += 1;
    }
    FFileHelper::SaveStringToFile(TEXT("{\n  \"tries\": [\n") + Rows + TEXT("\n  ]\n}\n"), *(OutDir / TEXT("garden.json")));
    FString Sum;
    for (const FString& K : Order)
        Sum += FString::Printf(TEXT("%s    \"%s\": { \"made\": %d, \"tried\": %d }"), Sum.IsEmpty() ? TEXT("") : TEXT(",\n"), *K, Groups[K].X, Groups[K].Y);
    FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\n  \"seconds\": %.1f,\n  \"jumps\": {\n%s\n  }\n}\n"), TotalT, *Sum), *(OutDir / TEXT("summary.json")));
    UE_LOG(LogFirebird, Display, TEXT("FB_GARDEN done (%d tries)"), Tries.Num());
}
