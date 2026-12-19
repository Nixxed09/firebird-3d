// -FBScenario=train: a bot learns the Drill Yard's run (docs/TRAINING_COURSE.md). It plays the line through the
// same FFirebirdInput a player fills, once for each pair in a grid of timings (how far before an edge it jumps,
// how long after the jump it dashes), logs every run to train.json and keeps the fastest. Station positions
// match tools/editor/build_training.py.
//   UnrealEditor Firebird.uproject /Game/Firebird/Maps/L_TrainingYard -game -FBAuto -FBScenario=train -FBOut=<dir>
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FBTraining.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"

namespace FBTrain
{
    // the timing grid: cm before the take-off edge to press jump, seconds after the jump to dash
    const float Leads[] = { 140.f, 80.f, 30.f };
    const float DashDelays[] = { -1.f, .12f, .25f, .40f };   // -1: no dash at all (does the gap really need one?)
    constexpr int32 Tries = 12;
    constexpr float Up = 105.f, Ledge = 1400.f, Ditch = 2200.f, GateIn = 3880.f, GateOut = 4820.f, Gap = 4900.f, GapOut = 5900.f;

    // the y to steer for at this x: weave the side-step alley, round the close-quarters corner
    float LaneY(float X)
    {
        if (X > 6800.f && X < 8050.f)
        {
            const int32 I = FMath::Clamp(int32((X - 6800.f) / 350.f), 0, 3);
            return (I % 2 == 0) ? -230.f : 230.f;
        }
        if (X > 9600.f && X < 10100.f) return 150.f;   // round the close-quarters corner (its wall is y -225..60 at x 9800)
        if (X > 10750.f) return 0.f;
        return 0.f;
    }
}

void UFirebirdAutomation::TickTrain(AFirebirdCharacter* P, float Dt)
{
    using namespace FBTrain;
    UFBTraining* T = GetWorld()->GetSubsystem<UFBTraining>();
    P->Input = FFirebirdInput();
    if (!T || !T->bActive)
    {
        if (TotalT > 5.f) { Proof(TEXT("training_map"), false, GetWorld()->GetMapName()); Finish(); }
        return;
    }
    auto Restart = [&]()
    {
        P->SetActorLocation(FVector(0, 0, 110), false, nullptr, ETeleportType::ResetPhysics);
        P->GetCharacterMovement()->Velocity = FVector::ZeroVector;
        const int32 Next = Tr.Try + 1;
        Tr = FTrainRun();
        Tr.Try = Next;
    };
    const FVector At = P->GetActorLocation();
    if (Tr.bWaiting)
    {
        // stand behind the start bell for a moment so the course resets, then go
        if (Tr.Try >= Tries)
        {
            FFileHelper::SaveStringToFile(TEXT("[\n") + FString::Join(TrainRows, TEXT(",\n")) + TEXT("\n]\n"), *(OutDir / TEXT("train.json")));
            Proof(TEXT("course_done"), TrainBest > 0.f, FString::Printf(TEXT("best %.2f s over %d tries"), TrainBest, Tries));
            Finish();
            return;
        }
        if (Tr.WaitT == 0.f && At.X > 60.f) { P->SetActorLocation(FVector(0, 0, 110), false, nullptr, ETeleportType::ResetPhysics); }
        Tr.WaitT += Dt;
        Tr.Lead = Leads[Tr.Try % 3];
        Tr.DashDelay = DashDelays[Tr.Try / 3];
        AimAt(P, P->Camera->GetComponentLocation() + FVector(1000, 0, 0));
        if (Tr.WaitT > .6f) Tr.bWaiting = false;
        return;
    }
    Tr.RunT += Dt;
    auto Log = [&](const TCHAR* How)
    {
        const float Time = T->bFinished ? T->LastTime : -1.f;
        TrainRows.Add(FString::Printf(TEXT("  { \"try\": %d, \"lead_cm\": %.0f, \"dash_after_s\": %.2f, \"result\": \"%s\", \"time\": %.2f, \"clock\": %.2f, \"men\": %d, \"of\": %d, \"x\": %.0f }"),
            Tr.Try, Tr.Lead, Tr.DashDelay, How, Time, T->Clock, T->Down(), T->Total(), At.X));
        UE_LOG(LogFirebird, Display, TEXT("FB_TRAINBOT try %d lead %.0f dash %.2f: %s time %.2f men %d/%d at x %.0f"), Tr.Try, Tr.Lead, Tr.DashDelay, How, Time, T->Down(), T->Total(), At.X);
        if (Time > 0.f && (TrainBest < 0.f || Time < TrainBest)) TrainBest = Time;
        Shot(FString::Printf(TEXT("try%02d-%s"), Tr.Try, How));
    };
    if (T->bFinished) { Log(TEXT("finished")); Restart(); return; }
    if (Tr.RunT > 90.f) { Log(TEXT("too_slow")); Restart(); return; }
    if (At.Z < -100.f) { Log(TEXT("fell")); Restart(); return; }   // in a pit: count it as a miss of that jump

    // where to go: along +X, steering to the lane's y
    FVector Goal(At.X + 500.f, LaneY(At.X + 250.f), At.Z);
    if (At.X > 11000.f) Goal = T->FinishAt;
    // what to shoot: the nearest standing man in sight, ahead or beside, within 25 m (the tower man from the brass spot)
    FVector Shoot = FVector::ZeroVector;
    float BestD = 2500.f;
    const FVector Eye = P->Camera->GetComponentLocation();
    for (const FVector& M : T->TargetSpots())
    {
        const bool bTower = M.Z > 500.f;
        if (bTower && (At.X < 10480.f || At.X > 10700.f)) continue;
        if (!bTower && M.X < At.X - 300.f) continue;
        const FVector Head = M;   // the centre of a straw man's post or head
        const float D = FVector::Dist(Eye, Head);
        if (!bTower && D > BestD) continue;
        FHitResult Hit;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(FBTrainBot), false, P);
        if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, Head, ECC_Visibility, Q) && Hit.GetActor() && !Hit.GetActor()->Tags.Contains(FName(TEXT("TR_Target")))) continue;
        Shoot = Head;
        BestD = D;
        if (bTower) break;
    }
    // the long shot: stop on the brass spot, scope in, take the rifle
    const bool bLong = At.X > 10480.f && At.X < 10700.f && !Shoot.IsZero() && Shoot.Z > 600.f && Tr.LongT < 8.f;
    if (bLong) Tr.LongT += Dt;
    // weapons: take the Coach Gun into slot 2 and the Long Rifle into slot 3 as the racks are passed
    P->Input.Slot = bLong ? 3 : (At.X > 9700.f && At.X < 10350.f) ? 2 : 1;
    if (!Shoot.IsZero())
    {
        AimAt(P, Shoot);
        Tr.FireT += Dt;
        P->Input.bFireHeld = true;
        P->Input.bFirePressed = FMath::Fmod(Tr.FireT, .16f) < Dt;
        P->Input.bAimHeld = bLong;
    }
    else
    {
        AimAt(P, FVector(Goal.X, Goal.Y, Eye.Z));
        Tr.FireT = 0.f;
    }
    // walk toward Goal, whichever way the camera faces
    const float Yaw = FMath::DegreesToRadians(P->GetControlRotation().Yaw);
    const FVector2D Want = FVector2D(Goal.X - At.X, Goal.Y - At.Y).GetSafeNormal();
    const FVector2D Fwd(FMath::Cos(Yaw), FMath::Sin(Yaw)), Right(-FMath::Sin(Yaw), FMath::Cos(Yaw));
    P->Input.Move = bLong ? FVector2D::ZeroVector : FVector2D(FVector2D::DotProduct(Want, Right), FVector2D::DotProduct(Want, Fwd));
    // a man close by: slow to a walk until he drops (a straw man left standing costs 2 s; a second of walking is cheaper)
    if (!Shoot.IsZero() && !bLong && BestD < 1600.f) P->Input.Move *= .2f;

    // the moves
    const bool bGround = P->GetCharacterMovement()->IsMovingOnGround();
    if (!Tr.bLedge && At.X > Ledge - 110.f) { P->Input.bJump = true; Tr.bLedge = true; }
    if (!Tr.bDitch && At.X > Ditch - Tr.Lead && At.Z > Up - 20.f) { P->Input.bJump = true; Tr.bDitch = true; }
    if (At.X > GateIn - 120.f && At.X < GateOut) { P->Input.bCrouchHeld = true; P->Input.bCrouchPressed = At.X < GateIn - 60.f; }
    if (!Tr.bGap && At.X > Gap - Tr.Lead && At.Z > Up - 20.f) { P->Input.bJump = true; Tr.bGap = true; Tr.JumpedAt = Tr.RunT; }
    if (Tr.bGap && !bGround && At.X < GapOut)
    {
        const float Since = Tr.RunT - Tr.JumpedAt;
        if (Tr.DashDelay < 0.f) {}
        else if (Tr.Dashes == 0 && Since > Tr.DashDelay) { P->Input.bDash = true; Tr.Dashes = 1; }
        else if (Tr.Dashes == 1 && Since > Tr.DashDelay + .30f && At.Z < Up + 40.f) { P->Input.bDash = true; Tr.Dashes = 2; }   // falling short: the second dash
    }
}
