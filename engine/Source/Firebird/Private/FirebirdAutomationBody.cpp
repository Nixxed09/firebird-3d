// -FBScenario=body: the body gym. Men are shot down, flipped head over heels, cartwheeled with a gymnast's
// joints and dropped on their heads, and every frame every joint is measured: no knee or elbow may bend
// backwards, no joint may leave its range or be pulled apart, nothing may fly off, and the body must come
// to rest on the floor. Pictures of each fall are for a person to judge; a bot only proves the joints hold.
#include "FirebirdAutomation.h"
#include "Firebird.h"
#include "FBBody.h"
#include "FBRange.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/BodySetup.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

namespace FBBodyGym
{
    const FVector Here(6450, 0, 100);
    TWeakObjectPtr<AHollow> Man;
    FBBody::FWorst Worst;
    FBBody::ERange Range = FBBody::ERange::Person;
    float Clock = 0.f;
    float Recent[5] = {};
    int32 RecentAt = 0;
    float FirstOver = 0.f, EndSpeed = 0.f, PelvisZ = 0.f, Floor = 0.f, Travelled = 0.f;
    FVector Start = FVector::ZeroVector;
    bool bFell = false;

    AHollow* Stand(UWorld* W, const FVector& At, const FRotator& Facing)
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AHollow* H = W->SpawnActor<AHollow>(AHollow::StaticClass(), At, Facing, Args);
        if (H) { H->bHoldFire = true; H->WakeRange = 0.f; H->GetCharacterMovement()->DisableMovement(); }
        return H;
    }

    // every part moving as one stiff body: speed V, turning Spin (degrees a second) about its middle
    void Throw(USkeletalMeshComponent* M, const FVector& V, const FVector& SpinDeg)
    {
        FVector Middle = FVector::ZeroVector;
        int32 N = 0;
        for (FBodyInstance* B : M->Bodies) if (B && B->IsValidBodyInstance()) { Middle += B->GetUnrealWorldTransform().GetLocation(); ++N; }
        if (!N) return;
        Middle /= N;
        const FVector Spin = FMath::DegreesToRadians(SpinDeg);
        for (FBodyInstance* B : M->Bodies)
            if (B && B->IsValidBodyInstance())
            {
                B->SetLinearVelocity(V + FVector::CrossProduct(Spin, B->GetUnrealWorldTransform().GetLocation() - Middle), false);
                B->SetAngularVelocityInRadians(Spin, false);
            }
    }

    // bEased: the pose has had 0.6 s to ease into range (limits are springs, and an animated pose can start well outside)
    void Watch(bool bFirstFrame, bool bEased)
    {
        if (!Man.IsValid()) return;
        const USkeletalMeshComponent* M = Man->GetMesh();
        const FBBody::FWorst Now = FBBody::Measure(M, Range);
        if (bFirstFrame)
        {
            FirstOver = Now.LimitOverDeg;
            for (const FConstraintInstance* C : M->Constraints)   // where each joint starts, to find a wrong frame
                if (C) UE_LOG(LogFirebird, Display, TEXT("FB_BODY joint %s starts swing1 %.0f (limit %.0f) swing2 %.0f (limit %.0f) twist %.0f (limit %.0f)"), *C->JointName.ToString(),
                    FMath::RadiansToDegrees(C->GetCurrentSwing1()), C->GetAngularSwing1Limit(), FMath::RadiansToDegrees(C->GetCurrentSwing2()), C->GetAngularSwing2Limit(),
                    FMath::RadiansToDegrees(C->GetCurrentTwist()), C->GetAngularTwistLimit());
        }
        if (Now.HingeOverDeg > Worst.HingeOverDeg) { Worst.HingeOverDeg = Now.HingeOverDeg; Worst.Hinge = Now.Hinge; }
        // a joint counts as out of range only if it stays out for five frames (1/6 s): a foot slapping the stone
        // overshoots for one frame and nobody can see that
        Recent[RecentAt++ % 5] = bEased ? Now.LimitOverDeg : 0.f;
        const float Held = FMath::Min(FMath::Min3(Recent[0], Recent[1], Recent[2]), FMath::Min(Recent[3], Recent[4]));
        if (bEased && Held > Worst.LimitOverDeg) { Worst.LimitOverDeg = Held; Worst.Limit = Now.Limit; }
        if (Now.StretchCm > Worst.StretchCm) { Worst.StretchCm = Now.StretchCm; Worst.Stretched = Now.Stretched; }
        Worst.SpeedCmS = FMath::Max(Worst.SpeedCmS, Now.SpeedCmS);
        EndSpeed = Now.SpeedCmS;
        const int32 Before = int32(Clock * 4.f);
        Clock += M->GetWorld()->GetDeltaSeconds();
        if (Before != int32(Clock * 4.f))   // four times a second: who is still moving
        {
            const FBodyInstance* Fast = nullptr;
            for (const FBodyInstance* Body : M->Bodies)
                if (Body && Body->IsValidBodyInstance() && (!Fast || Body->GetUnrealWorldVelocity().SizeSquared() > Fast->GetUnrealWorldVelocity().SizeSquared())) Fast = Body;
            if (Fast) UE_LOG(LogFirebird, Display, TEXT("FB_BODY t %.2f fastest %s %.0f cm/s spin %.0f deg/s, hips %.0f, over %.0f at %s, stretch %.1f at %s"), Clock, *Fast->BodySetup->BoneName.ToString(),
                Fast->GetUnrealWorldVelocity().Size(), FMath::RadiansToDegrees(Fast->GetUnrealWorldAngularVelocityInRadians().Size()), M->GetBoneLocation(TEXT("pelvis")).Z,
                Now.LimitOverDeg, *Now.Limit.ToString(), Now.StretchCm, *Now.Stretched.ToString());
        }
        const FVector Pelvis = M->GetBoneLocation(TEXT("pelvis"));
        PelvisZ = Pelvis.Z;
        Travelled = FVector::Dist2D(Pelvis, Start);
    }
}

void UFirebirdAutomation::TickBody(AFirebirdCharacter* P, float Dt)
{
    using namespace FBBodyGym;
    P->Input = FFirebirdInput();
    const bool bFirst = StageT <= Dt * 1.5f;
    auto At = [&](float T) { return StageT >= T && StageT < T + Dt; };   // true on exactly one frame
    static const TCHAR* Names[] = { TEXT("shot"), TEXT("flip"), TEXT("gymnast"), TEXT("headfirst") };
    const int32 Fall = Stage - 1;

    if (Stage == 0)
    {
        if (bFirst)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            TArray<AHollow*> Old;
            for (TActorIterator<AHollow> It(GetWorld()); It; ++It) Old.Add(*It);
            for (AHollow* H : Old) H->Destroy();
            for (TActorIterator<AFBRange> It(GetWorld()); It; ++It) It->SetActorTickEnabled(false);
            P->TeleportOwned(Here, 0);
            // the real floor under where the men fall, not the player's feet (the player is still dropping in)
            FHitResult Ground;
            const FVector Over = Here + FVector(520.f, 0.f, 200.f);
            Floor = GetWorld()->LineTraceSingleByObjectType(Ground, Over, Over - FVector(0.f, 0.f, 1000.f), FCollisionObjectQueryParams(ECC_WorldStatic))
                ? Ground.ImpactPoint.Z : P->GetActorLocation().Z - P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
            UE_LOG(LogFirebird, Display, TEXT("FB_BODY floor at %.1f"), Floor);
        }
        if (StageT > 1.5f) Next(1);
        return;
    }
    if (Stage >= 200) return;
    if (Fall >= 4) { Finish(); Next(200); return; }

    const FVector Spot = Here + FVector(520.f, 0.f, 0.f);
    if (bFirst)
    {
        Worst = FBBody::FWorst();
        FirstOver = EndSpeed = Travelled = Clock = 0.f; for (float& R : Recent) R = 0.f;
        bFell = false;
        Range = Fall == 2 ? FBBody::ERange::Gymnast : FBBody::ERange::Person;
        // the last one starts upside down, four metres up
        Man = Stand(GetWorld(), Spot + FVector(0, 0, Fall == 3 ? 420.f : 0.f), Fall == 3 ? FRotator(180.f, 180.f, 0.f) : FRotator(0.f, 180.f, 0.f));
    }
    if (!Man.IsValid() && !bFell) { Proof(FString::Printf(TEXT("%s_man_stands"), Names[Fall]), false, TEXT("no man was made")); Next(Stage + 1); return; }
    if (Man.IsValid()) AimAt(P, bFell ? Man->GetMesh()->GetBoneLocation(TEXT("pelvis")) : Man->GetActorLocation());

    if (At(.9f) && Fall == 0) Shot(TEXT("0-standing"));
    if (At(1.f) && Man.IsValid())
    {
        USkeletalMeshComponent* M = Man->GetMesh();
        Start = Man->GetActorLocation();
        Man->TakeHit(9999.f, FVector(1.f, 0.f, 0.f), false, P);   // the real way a man goes down: shot from the front
        bFell = M->IsAnySimulatingPhysics();
        if (bFell)
        {
            if (Fall == 1) Throw(M, FVector(0.f, 0.f, 620.f), FVector(0.f, 720.f, 0.f));              // head over heels, two turns a second
            if (Fall == 2)
            {
                FBBody::Knockout(M, FVector::ZeroVector, FVector::ZeroVector, NAME_None, FBBody::ERange::Gymnast);
                Throw(M, FVector(0.f, 260.f, 560.f), FVector(600.f, 0.f, 0.f));                          // a cartwheel
            }
            if (Fall == 3) Throw(M, FVector::ZeroVector, FVector::ZeroVector);                           // dropped, not pushed
            const FBBody::FBuilt& B = FBBody::For(M->GetSkeletalMeshAsset(), Range);
            for (const FBBody::FJoint& J : B.Joints)
                if (J.bHinge) UE_LOG(LogFirebird, Display, TEXT("FB_BODY %s %s starts at %.0f deg (range %.0f to %.0f)"), Names[Fall], *J.Name.ToString(), FBBody::Flex(M, J), J.Flex[0], J.Flex[1]);
        }
    }
    if (StageT > 1.f && bFell && Man.IsValid()) Watch(StageT < 1.f + Dt * 2.5f, StageT > 1.6f);
    if (At(1.3f)) Shot(FString::Printf(TEXT("%d-%s-a"), Stage, Names[Fall]));
    if (At(1.7f)) Shot(FString::Printf(TEXT("%d-%s-b"), Stage, Names[Fall]));
    if (At(2.9f)) Shot(FString::Printf(TEXT("%d-%s-c-down"), Stage, Names[Fall]));

    if (StageT > 4.0f)   // 3 s after the shot: a body thrown 3.5 m up lands at 1.3 s and needs time to lie still (it is gone at 3.3 s)
    {
        auto Key = [&](const TCHAR* What) { return FString::Printf(TEXT("%s_%s"), Names[Fall], What); };
        Proof(Key(TEXT("falls_as_a_body")), bFell, bFell ? TEXT("the shared body took over") : TEXT("the mesh was not accepted as a person"));
        if (bFell)
        {
            Proof(Key(TEXT("no_knee_or_elbow_bends_back")), Worst.HingeOverDeg < 12.f, FString::Printf(TEXT("worst %.1f deg at %s"), Worst.HingeOverDeg, *Worst.Hinge.ToString()));
            Proof(Key(TEXT("joints_stay_in_range")), Worst.LimitOverDeg < 15.f, FString::Printf(TEXT("worst %.1f deg held at %s once eased in (the pose started %.1f deg out)"), Worst.LimitOverDeg, *Worst.Limit.ToString(), FirstOver));
            Proof(Key(TEXT("joints_stay_together")), Worst.StretchCm < 4.f, FString::Printf(TEXT("worst %.1f cm at %s"), Worst.StretchCm, *Worst.Stretched.ToString()));
            Proof(Key(TEXT("nothing_flies_off")), Worst.SpeedCmS < 3000.f && Travelled < 1500.f, FString::Printf(TEXT("top speed %.0f cm/s, came down %.0f cm away"), Worst.SpeedCmS, Travelled));
            Proof(Key(TEXT("comes_to_rest_on_the_floor")), EndSpeed < 60.f && PelvisZ > Floor - 15.f && PelvisZ < Floor + 70.f,
                FString::Printf(TEXT("%.0f cm/s at the end, hips %.0f cm above the floor"), EndSpeed, PelvisZ - Floor));
        }
        if (Man.IsValid()) Man->Destroy();
        Man.Reset();
        Next(Stage + 1);
    }
}
