#include "FBHollowAnim.h"
#include "Hollow.h"
#include "FBHound.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Components/SkeletalMeshComponent.h"

void UFBHollowAnim::Wear(const TCHAR* Folder, const TCHAR* Who, float FwdMetres, float SideMetres)
{
    auto Clip = [Folder, Who](const TCHAR* Name) {
        return LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%s/Clips/A_%s_%s.A_%s_%s"), Folder, Who, Name, Who, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
    };
    Walks.Reset();
    for (const TCHAR* N : { TEXT("Idle"), TEXT("Fwd"), TEXT("Back"), TEXT("Left"), TEXT("Right") }) Walks.Add(Clip(N));
    Acts.Reset();
    for (const TCHAR* N : { TEXT("Idle"), TEXT("Brace"), TEXT("Windup"), TEXT("Throw"), TEXT("Slam"), TEXT("Impact"), TEXT("Cracked"), TEXT("Release"), TEXT("Fall") })
        Acts.Add(Clip(N));
    FwdCycle = FwdMetres * 100.f;
    SideCycle = SideMetres * 100.f;
    IdleT = FMath::FRand() * 3.f;   // a pack never breathes in step
    Phase = FMath::FRand();
}

float UFBHollowAnim::Length(EFBAct Act) const
{
    return Acts.IsValidIndex(int32(Act)) && Acts[int32(Act)] ? Acts[int32(Act)]->GetPlayLength() : 0.f;
}

void UFBHollowAnim::Kick(const FVector& WorldDir, float Degrees)
{
    const FVector D = GetSkelMeshComponent()->GetComponentTransform().InverseTransformVectorNoScale(WorldDir).GetSafeNormal2D();
    LeanSpeed += FVector2f(D.X, D.Y) * Degrees * 22.f;
}

void UFBHollowAnim::KickZone(const FVector& WorldDir, FName Part, float Degrees, float Torque)
{
    const FVector D = GetSkelMeshComponent()->GetComponentTransform().InverseTransformVectorNoScale(WorldDir).GetSafeNormal2D();
    if (Part == TEXT("head"))
    {
        HeadSnapSpeed += FVector2f(D.X, D.Y) * Degrees * 42.f;
        LeanSpeed += FVector2f(D.X, D.Y) * Degrees * 18.f;
    }
    else if (Part == TEXT("arm"))
    {
        TwistSpeed += Torque * Degrees * 32.f;
        LeanSpeed += FVector2f(D.X, D.Y) * Degrees * 15.f;
    }
    else if (Part == TEXT("leg"))
    {
        BuckleSpeed += Degrees * 26.f;
        LeanSpeed += FVector2f(D.X, D.Y) * Degrees * 16.f;
    }
    else
    {
        // A glancing hit rolls the near shoulder. A centre hit drives straight back.
        TwistSpeed += Torque * Degrees * 16.f;
        LeanSpeed += FVector2f(D.X, D.Y) * Degrees * 26.f;
        HeadSnapSpeed += FVector2f(D.X, D.Y) * Degrees * 12.f;
    }
}

void UFBHollowAnim::NativeUpdateAnimation(float Dt)
{
    Super::NativeUpdateAnimation(Dt);
    const AHollow* H = Cast<AHollow>(TryGetPawnOwner());
    if (!H || Walks.Num() < 5 || !Walks[0] || Dt <= 0.f) return;
    const float Size = FMath::Max(.01f, H->GetActorScale3D().Z);

    // where it is going, in its own terms
    const FVector V = H->GetVelocity();
    const FVector Own = H->GetActorTransform().InverseTransformVectorNoScale(FVector(V.X, V.Y, 0));
    const float Speed = Own.Size2D();
    Going = FMath::FInterpTo(Going, FMath::Clamp((Speed - 12.f) / 70.f, 0.f, 1.f), Dt, 10.f);
    if (Speed > 12.f)
    {
        const FVector2f Want(Own.X / Speed, Own.Y / Speed);
        Way += (Want - Way) * FMath::Min(1.f, Dt * 9.f);
    }
    const float Fwd = FMath::Abs(Way.X), Side = FMath::Abs(Way.Y), Sum = FMath::Max(.01f, Fwd + Side);
    const float Cycle = (FwdCycle * (Way.X < 0 ? .8f : 1.f) * Fwd + SideCycle * Side) / Sum * Size;
    const float Turns = FMath::Min(Speed / Cycle, 3.4f) * Dt;
    Phase = FMath::Frac(Phase + Turns);
    Stepped += Turns * 2.f;
    IdleT += Dt;

    Pose.Layers.Reset();
    auto Lay = [this](const UAnimSequence* Clip, float Time, float Alpha) { if (Clip && Alpha > .002f) Pose.Layers.Add({ Clip, Time, Alpha }); };
    Pose.Layers.Add({ Walks[0], FMath::Fmod(IdleT, Walks[0]->GetPlayLength()), 1.f });
    if (Going > .002f)
    {
        const UAnimSequence* A = Walks[Way.X >= 0 ? 1 : 2];
        const UAnimSequence* B = Walks[Way.Y >= 0 ? 4 : 3];
        // idle, then the forward clip, then the sideways one over it by its share
        if (A) Lay(A, Phase * A->GetPlayLength(), Going);
        if (B) Lay(B, Phase * B->GetPlayLength(), Going * Side / Sum);
    }

    float Pinned = -1.f;
    const EFBAct Now = H->CurrentAct(Pinned);
    if (const auto* Hound = Cast<AFBHound>(H))
    {
        Pose.GuardUpper = Hound->DamagedJoint();
        if (!Pose.GuardUpper.IsNone())
        {
            const bool bRight = Pose.GuardUpper == TEXT("fore_upper_R") || Pose.GuardUpper == TEXT("hind_upper_R");
            const bool bRear = Pose.GuardUpper == TEXT("hind_upper_L") || Pose.GuardUpper == TEXT("hind_upper_R");
            Pose.GuardLower = bRear ? (bRight ? TEXT("hind_lower_R") : TEXT("hind_lower_L"))
                                   : (bRight ? TEXT("fore_lower_R") : TEXT("fore_lower_L"));
            // The gallop plants hind feet first. Shorten only the injured
            // stride and transfer weight to the opposite shoulder at launch.
            const float Plant = (bRear ? 0.f : .48f) + (bRight ? .1f : 0.f);
            const float Load = .5f + .5f * FMath::Cos((Phase - Plant) * 2.f * PI);
            const float Guard = Now == EFBAct::Windup ? .45f + .55f * Pinned :
                Now == EFBAct::Throw ? 1.f : Now == EFBAct::Move ? .24f + .66f * Going * Load : 0.f;
            Pose.GuardBend = FMath::FInterpTo(Pose.GuardBend, Guard * (bRear ? 12.f : -12.f), Dt, 18.f);
            Pose.GuardRoll = (bRight ? 1.f : -1.f) * FMath::Abs(Pose.GuardBend) * .52f;
        }
    }
    for (int32 I = 1; I < int32(EFBAct::Count); ++I)
    {
        const bool bOn = I == int32(Now);
        if (bOn && Weight[I] <= 0.f) Clock[I] = 0.f;
        const float Rate = I == int32(EFBAct::Throw) || I == int32(EFBAct::Impact) ? 1.f / .05f : I == int32(EFBAct::Brace) ? 1.f / .22f : 1.f / .12f;
        Weight[I] = FMath::FInterpConstantTo(Weight[I], bOn ? 1.f : 0.f, Dt, bOn ? Rate : 1.f / .18f);
        const UAnimSequence* Clip = Acts.IsValidIndex(I) ? Acts[I].Get() : nullptr;
        if (!Clip || Weight[I] <= 0.f) continue;
        const bool bLoop = I == int32(EFBAct::Cracked) || I == int32(EFBAct::Brace);
        if (bOn && Pinned >= 0.f) Clock[I] = Pinned * Clip->GetPlayLength();
        else if (bOn || bLoop) Clock[I] += Dt;
        const float T = bLoop ? FMath::Fmod(Clock[I], Clip->GetPlayLength()) : FMath::Min(Clock[I], Clip->GetPlayLength() - .001f);
        Lay(Clip, T, FMath::SmoothStep(0.f, 1.f, Weight[I]));
    }

    // looking: the trunk and head carry what the feet have not turned to yet
    const FVector2f Want = H->LookAngles();
    Pose.Look += (Want - Pose.Look) * FMath::Min(1.f, Dt * 7.f);

    // a damped spring: hits shove it, speeding up and stopping tip it
    const FVector Push = H->GetMesh()->GetComponentTransform().InverseTransformVectorNoScale((V - LastVelocity).GetClampedToMaxSize(900.f));
    LastVelocity = V;
    LeanSpeed += FVector2f(Push.X, Push.Y) * .16f;
    // Integrate all four springs on the same short step. A slow frame used to
    // reverse a head impulse before the first visible frame of the reaction.
    const float Elapsed = FMath::Min(Dt, .25f);
    const int32 Steps = FMath::Max(1, FMath::CeilToInt(Elapsed * 120.f));
    const float Step = Elapsed / Steps;
    for (int32 I = 0; I < Steps; ++I)
    {
        LeanSpeed += (-Lean * 130.f - LeanSpeed * 13.f) * Step;
        Lean += LeanSpeed * Step;
        HeadSnapSpeed += (-HeadSnap * 210.f - HeadSnapSpeed * 16.f) * Step;
        HeadSnap += HeadSnapSpeed * Step;
        TwistSpeed += (-TwistYaw * 160.f - TwistSpeed * 14.f) * Step;
        TwistYaw += TwistSpeed * Step;
        BuckleSpeed += (-LegBuckle * 145.f - BuckleSpeed * 13.f) * Step;
        LegBuckle += BuckleSpeed * Step;
    }
    Lean = Lean.GetSafeNormal() * FMath::Min(Lean.Size(), 28.f);
    Pose.Lean = Lean;
    HeadSnap = HeadSnap.GetSafeNormal() * FMath::Min(HeadSnap.Size(), 42.f);
    Pose.HeadSnap = HeadSnap;
    TwistYaw = FMath::Clamp(TwistYaw, -38.f, 38.f);
    Pose.TwistYaw = TwistYaw;
    LegBuckle = FMath::Clamp(LegBuckle, -12.f, 28.f);
    Pose.LegBuckle = LegBuckle;
}

void FFBHollowProxy::PreUpdate(UAnimInstance* In, float Dt)
{
    FAnimInstanceProxy::PreUpdate(In, Dt);
    if (const UFBHollowAnim* A = Cast<UFBHollowAnim>(In)) Pose = A->Pose;
}

bool FFBHollowProxy::Evaluate(FPoseContext& Output)
{
    Output.ResetToRefPose();
    if (Pose.Layers.IsEmpty()) return true;
    bool bFirst = true;
    for (const FFBClipLayer& L : Pose.Layers)
    {
        FPoseContext One(Output);
        One.ResetToRefPose();
        FAnimationPoseData Data(One);
        L.Clip->GetAnimationPose(Data, FAnimExtractContext(double(L.Time), false));
        for (const FCompactPoseBoneIndex B : Output.Pose.ForEachBoneIndex())
        {
            if (bFirst) Output.Pose[B] = One.Pose[B];
            else Output.Pose[B].BlendWith(One.Pose[B], L.Alpha);
        }
        bFirst = false;
    }

    // turn chosen bones about the body's own axes: the mesh faces +Y, up is +Z
    struct FShare { const TCHAR* Bone; float Look; float Lean; float Head; float Twist; float Buckle; };
    static const FShare Shares[] = {
        { TEXT("spine"), .15f, .45f, .05f, .45f, .65f },
        { TEXT("chest"), .20f, .55f, .10f, .55f, .35f },
        { TEXT("neck"),  .25f, -.25f, .40f, -.15f, -.15f },
        { TEXT("head"),  .40f, -.25f, .60f, -.15f, -.20f },
    };
    const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
    if (!Pose.GuardUpper.IsNone())
    {
        auto Flex = [&](FName Name, FVector Axis, float Degrees)
        {
            const int32 Id = Bones.GetPoseBoneIndexForBoneName(Name);
            if (Id == INDEX_NONE) return;
            const auto B = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Id));
            if (!B.IsValid()) return;
            FQuat Parent = FQuat::Identity;
            for (auto P = Bones.GetParentBoneIndex(B); P.IsValid(); P = Bones.GetParentBoneIndex(P))
                Parent = Output.Pose[P].GetRotation() * Parent;
            const FQuat Q(Parent.UnrotateVector(Axis), FMath::DegreesToRadians(Degrees));
            Output.Pose[B].SetRotation((Q * Output.Pose[B].GetRotation()).GetNormalized());
        };
        Flex(TEXT("pelvis"), FVector::YAxisVector, Pose.GuardRoll);
        Flex(Pose.GuardUpper, FVector::XAxisVector, Pose.GuardBend);
        Flex(Pose.GuardLower, FVector::XAxisVector, -1.85f * Pose.GuardBend);
    }
    const float LeanBy = Pose.Lean.Size();
    const FVector LeanAxis = LeanBy > .01f ? FVector(-Pose.Lean.Y, Pose.Lean.X, 0) / LeanBy : FVector::XAxisVector;
    const float SnapBy = Pose.HeadSnap.Size();
    const FVector SnapAxis = SnapBy > .01f ? FVector(-Pose.HeadSnap.Y, Pose.HeadSnap.X, 0) / SnapBy : FVector::XAxisVector;
    for (const FShare& S : Shares)
    {
        const int32 Mesh = Bones.GetPoseBoneIndexForBoneName(S.Bone);
        if (Mesh == INDEX_NONE) continue;
        const FCompactPoseBoneIndex B = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
        if (!B.IsValid()) continue;
        FQuat Parent = FQuat::Identity;
        for (FCompactPoseBoneIndex P = Bones.GetParentBoneIndex(B); P.IsValid(); P = Bones.GetParentBoneIndex(P)) Parent = Output.Pose[P].GetRotation() * Parent;
        const FQuat Turn = FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(Pose.Look.X * S.Look + Pose.TwistYaw * S.Twist))
            * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Pose.Look.Y * S.Look + Pose.LegBuckle * S.Buckle))
            * FQuat(LeanAxis, FMath::DegreesToRadians(LeanBy * S.Lean))
            * FQuat(SnapAxis, FMath::DegreesToRadians(SnapBy * S.Head));
        FTransform& T = Output.Pose[B];
        T.SetRotation((Parent.Inverse() * Turn * Parent * T.GetRotation()).GetNormalized());
    }
    return true;
}
