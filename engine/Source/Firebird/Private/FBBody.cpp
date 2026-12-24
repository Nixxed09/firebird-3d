// The shared GamesOS human body, fitted to a skeleton. See FBBody.h.
//
// How a joint is set up. The description gives each joint's range from the anatomical position
// (standing, arms down), in words: the thigh points "down", bending "forward" is flexion, and so on.
// Here those words become directions in the body's own frame, found from the skeleton itself (hip to hip
// is right, pelvis to head is up, ankle to toe is forward). A range that is not the same both ways
// (a knee: 0 to 140) is made by aiming the middle of the joint's cone at the middle of the range.
// Nothing depends on which way the bones were rolled when the model was made, or on its rest pose.
#include "FBBody.h"
#include "Firebird.h"
#include "GamesOSBodySpec.gen.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ReferenceSkeleton.h"
#include "TimerManager.h"
#include "Engine/World.h"

// A name of its own, not an unnamed namespace: a clean build compiles several files as one, and short
// names such as Cache and Find then collide with other files' helpers.
namespace FBBodyImpl
{
    struct FEntry
    {
        TWeakObjectPtr<USkeletalMesh> Mesh;
        FBBody::ERange Range = FBBody::ERange::Person;
        TUniquePtr<FBBody::FBuilt> Built;
    };
    TArray<FEntry> BodyCache;
    TStrongObjectPtr<UPhysicalMaterial> Skin;

    // Tone in the description is N m s/rad. Unreal's angular drive works in kg cm2: 1 N m is 10,000 of those.
    constexpr float ToneToUnreal = 10000.f;

    FVector Perp(const FVector& V, const FVector& N) { return (V - N * FVector::DotProduct(V, N)).GetSafeNormal(); }

    int32 Find(const FReferenceSkeleton& Ref, const TCHAR* Names)
    {
        TArray<FString> List;
        FString(Names).ParseIntoArray(List, TEXT("|"));
        for (const FString& N : List)
            if (const int32 I = Ref.FindBoneIndex(FName(*N)); I != INDEX_NONE) return I;
        return INDEX_NONE;
    }

    int32 PartNamed(const TCHAR* Id)
    {
        for (int32 I = 0; I < GOSBody::Num; ++I)
            if (FCString::Strcmp(GOSBody::Parts[I].Id, Id) == 0) return I;
        return INDEX_NONE;
    }

    void Build(USkeletalMesh* Mesh, FBBody::ERange Range, FBBody::FBuilt& Out)
    {
        using namespace GOSBody;
        const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
        TArray<FTransform> CS;   // every bone at rest, in the mesh's own space
        CS.SetNum(Ref.GetNum());
        for (int32 I = 0; I < Ref.GetNum(); ++I)
        {
            const int32 P = Ref.GetParentIndex(I);
            CS[I] = P >= 0 ? Ref.GetRefBonePose()[I] * CS[P] : Ref.GetRefBonePose()[I];
        }
        auto At = [&](int32 Bone) { return CS[Bone].GetLocation(); };
        // A skeleton exported from Blender often carries a scale of 100 on every bone. Unreal scales a body
        // part's shape and a joint's place by the bone's scale, so both are written in the bone's own
        // (scaled) units. Left in centimetres, the first gym run pulled every joint 43 metres apart.
        auto Plain = [&](int32 Bone) { return FTransform(CS[Bone].GetRotation(), CS[Bone].GetLocation()); };
        auto Scale = [&](int32 Bone) { return float(CS[Bone].GetScale3D().GetMax()); };

        int32 Bone[Num], End[Num], ShapeAt[Num];
        for (int32 I = 0; I < Num; ++I)
        {
            const FGOSBodyPart& P = Parts[I];
            Bone[I] = Find(Ref, P.Bones);
            End[I] = Find(Ref, P.End);
            ShapeAt[I] = Find(Ref, P.ShapeAt);
            if (ShapeAt[I] == INDEX_NONE) ShapeAt[I] = Bone[I];
            if (Bone[I] == INDEX_NONE || (P.Shape == 0 && End[I] == INDEX_NONE))
            {
                Out.Why = FString::Printf(TEXT("no %s bone for the %s"), Bone[I] == INDEX_NONE ? TEXT("joint") : TEXT("end"), P.Id);
                return;
            }
            const FVector Sc = CS[Bone[I]].GetScale3D();
            if (Sc.GetMin() <= 0. || !FMath::IsNearlyEqual(Sc.GetMin(), Sc.GetMax(), Sc.GetMax() * .01))
            {
                Out.Why = FString::Printf(TEXT("the %s bone is stretched or flipped (%s)"), P.Id, *Sc.ToString());
                return;
            }
        }
        const int32 Pelvis = 0, Head = PartNamed(TEXT("head")), ThighL = PartNamed(TEXT("thigh_l")), ThighR = PartNamed(TEXT("thigh_r")),
            FootL = PartNamed(TEXT("foot_l")), FootR = PartNamed(TEXT("foot_r"));
        if (Head < 0 || ThighL < 0 || ThighR < 0 || FootL < 0 || FootR < 0) { Out.Why = TEXT("the description lacks a head, thighs or feet"); return; }

        // the body's own right, up and forward
        const FVector Right = (At(Bone[ThighR]) - At(Bone[ThighL])).GetSafeNormal();
        const FVector Up = Perp(At(ShapeAt[Head]) - At(Bone[Pelvis]), Right);
        FVector Fwd = Perp(Perp((At(End[FootL]) - At(Bone[FootL])) + (At(End[FootR]) - At(Bone[FootR])), Up), Right);
        if (Right.IsNearlyZero() || Up.IsNearlyZero()) { Out.Why = TEXT("hips or head sit on top of each other"); return; }
        if (Fwd.IsNearlyZero()) Fwd = FVector::CrossProduct(Right, Up);
        const float Ankle = FMath::Min(FVector::DotProduct(At(Bone[FootL]), Up), FVector::DotProduct(At(Bone[FootR]), Up));
        const float H = (FVector::DotProduct(At(ShapeAt[Head]), Up) - Ankle) / (HeadJointHeight - .04f);
        if (H < 40.f || H > 600.f) { Out.Why = FString::Printf(TEXT("%.0f cm tall is not a person"), H); return; }
        Out.HeightCm = H;
        Out.MassKg = RefMassKg * FMath::Cube(H / 175.f);

        auto Word = [&](int32 Dir, int32 Side)
        {
            switch (Dir)
            {
            case 0: return Up;
            case 1: return -Up;
            case 2: return Fwd;
            case 3: return -Fwd;
            case 4: return Right * (Side < 0 ? -1.f : 1.f);
            default: return Right * (Side < 0 ? 1.f : -1.f);
            }
        };

        if (!Skin.IsValid())
        {
            Skin.Reset(NewObject<UPhysicalMaterial>(GetTransientPackage(), TEXT("PM_GOSBody")));
            Skin->Friction = Friction;
            Skin->Restitution = Bounce;
        }
        UPhysicsAsset* PA = NewObject<UPhysicsAsset>(GetTransientPackage(), NAME_None, RF_Transient);
        Out.Asset.Reset(PA);

        FVector Dir[Num];      // where each part points at rest
        FVector SegA[Num], SegB[Num];   // each shape's core line at rest, and
        float SegR[Num];                // its radius: to find parts that already touch
        FQuat Bent[Num];       // how far each part's rest pose is turned from the anatomical position
        for (int32 I = 0; I < Num; ++I)
        {
            const FGOSBodyPart& P = Parts[I];
            const FVector J = At(Bone[I]);
            const float R = P.Radius * H;

            // ---- the part's shape -------------------------------------------------------------------
            USkeletalBodySetup* BS = NewObject<USkeletalBodySetup>(PA, NAME_None, RF_Transient);
            BS->BoneName = Ref.GetBoneName(Bone[I]);
            BS->PhysicsType = PhysType_Default;
            BS->CollisionReponse = EBodyCollisionResponse::BodyCollision_Enabled;
            BS->bNeverNeedsCookedCollisionData = true;
            BS->PhysMaterial = Skin.Get();
            FVector E = J + Up;
            if (P.Shape == 2)
            {
                const FVector C = At(ShapeAt[I]) + Up * (P.Lift * H);
                E = C;
                FKSphereElem S(R / Scale(Bone[I]));
                S.Center = Plain(Bone[I]).InverseTransformPosition(C) / Scale(Bone[I]);
                BS->AggGeom.SphereElems.Add(S);
                SegA[I] = SegB[I] = C; SegR[I] = R;
            }
            else
            {
                FVector C, Axis;
                float Cyl;
                if (P.Shape == 1)
                {
                    if (End[I] != INDEX_NONE) E = At(End[I]);
                    C = I == Pelvis ? (At(Bone[ThighL]) + At(Bone[ThighR])) * .5f + Up * (P.Lift * H) : (J + E) * .5f;
                    Axis = Right;
                    Cyl = FMath::Max(1.f, P.Width * H - 2.f * R);
                }
                else
                {
                    E = At(End[I]);
                    const FVector Along = (E - J).GetSafeNormal();
                    if (P.Length > 0.f) E = J + Along * (P.Length * H);
                    E += Along * (P.Extend * H);
                    C = (J + E) * .5f;
                    Axis = Along;
                    Cyl = FMath::Max(1.f, float(FVector::Dist(J, E)) - R);
                }
                const FTransform Local = FTransform(FQuat::FindBetweenNormals(FVector::UpVector, Axis), C).GetRelativeTransform(Plain(Bone[I]));
                FKSphylElem S(R / Scale(Bone[I]), Cyl / Scale(Bone[I]));
                S.Center = Local.GetLocation() / Scale(Bone[I]);
                S.Rotation = Local.Rotator();
                BS->AggGeom.SphylElems.Add(S);
                SegA[I] = C - Axis * (Cyl * .5f); SegB[I] = C + Axis * (Cyl * .5f); SegR[I] = R;
            }
            FBodyInstance& BI = BS->DefaultInstance;
            BI.SetMassOverride(P.Mass * Out.MassKg, true);
            BI.LinearDamping = LinearDamping;
            BI.AngularDamping = AngularDamping;
            BI.bUseCCD = true;
            BI.bOverrideMaxAngularVelocity = true;
            BI.MaxAngularVelocity = MaxSpinDegS;
            // no cap on how fast a part is pushed back out of the floor: capped at 3 m/s, a body landing at 10 m/s
            // sank 30 to 40 cm into the stone and was then thrown back up (gym timeline, 2026-12-20)
            BI.SetPositionSolverIterationCount(24);
            BI.SetVelocitySolverIterationCount(4);
            PA->SkeletalBodySetups.Add(BS);

            Dir[I] = (E - J).GetSafeNormal();
            Bent[I] = FQuat::Identity;
            if (P.Parent < 0) { Dir[I] = Up; continue; }

            // ---- the joint to its parent ------------------------------------------------------------
            const int32 Par = P.Parent;
            const FVector N = P.Neutral == 6 ? Dir[Par] : P.Neutral == 7 ? Dir[I] : Bent[Par].RotateVector(Word(P.Neutral, P.Side));
            const FVector FlexTo = Bent[Par].RotateVector(Word(P.FlexToward, P.Side)), AbductTo = Bent[Par].RotateVector(Word(P.AbductToward, P.Side));
            Bent[I] = FQuat::FindBetweenNormals(N, Dir[I]) * Bent[Par];

            const bool bGym = Range == FBBody::ERange::Gymnast;
            const float* F = bGym ? P.GymFlex : P.Flex;
            const float* A = bGym ? P.GymAbduct : P.Abduct;
            const float Twist = bGym ? P.GymTwist : P.Twist;
            const float MidF = FMath::DegreesToRadians((F[0] + F[1]) * .5f), HalfF = FMath::Min(175.f, (F[1] - F[0]) * .5f);
            const float MidA = FMath::DegreesToRadians((A[0] + A[1]) * .5f), HalfA = FMath::Min(175.f, (A[1] - A[0]) * .5f);

            FVector U = Perp(FlexTo, N);                         // the way flexing moves the far end
            if (U.IsNearlyZero()) U = Perp(Fwd, N);
            if (U.IsNearlyZero()) U = Perp(Up, N);
            const FVector N1 = N * FMath::Cos(MidF) + U * FMath::Sin(MidF);       // the middle of the flex range
            const FVector U1 = -N * FMath::Sin(MidF) + U * FMath::Cos(MidF);
            FVector V = FVector::CrossProduct(N1, U1);           // the way abducting moves it
            if (FVector::DotProduct(V, AbductTo) < 0.f) V = -V;
            const FVector Mid = N1 * FMath::Cos(MidA) + V * FMath::Sin(MidA);     // the middle of both ranges: the cone's axis

            // Unreal: twist is about the frame's X, swing 1 about its Z (X moves toward Y), swing 2 about its Y.
            const FQuat InParent = FRotationMatrix::MakeFromXY(Mid, U1).ToQuat();
            const FQuat InChild = FQuat::FindBetweenNormals(Mid, Dir[I]) * InParent;
            const FTransform L1 = FTransform(InChild, J).GetRelativeTransform(Plain(Bone[I]));
            const FTransform L2 = FTransform(InParent, J).GetRelativeTransform(Plain(Bone[Par]));

            UPhysicsConstraintTemplate* CT = NewObject<UPhysicsConstraintTemplate>(PA, NAME_None, RF_Transient);
            FConstraintInstance& CI = CT->DefaultInstance;
            CI.JointName = BS->BoneName;
            CI.ConstraintBone1 = BS->BoneName;
            CI.ConstraintBone2 = Ref.GetBoneName(Bone[Par]);
            CI.Pos1 = L1.GetLocation() / Scale(Bone[I]); CI.PriAxis1 = L1.GetUnitAxis(EAxis::X); CI.SecAxis1 = L1.GetUnitAxis(EAxis::Y);
            CI.Pos2 = L2.GetLocation() / Scale(Bone[Par]); CI.PriAxis2 = L2.GetUnitAxis(EAxis::X); CI.SecAxis2 = L2.GetUnitAxis(EAxis::Y);
            CI.SetLinearLimits(LCM_Locked, LCM_Locked, LCM_Locked, 0.f);
            // No axis is welded: an axis the spec holds at zero gets a few degrees of give. The limits are firm;
            // a pose that starts outside them is eased in by Knockout, not by a spring.
            // FB_BODY_TUNE=stiffness,damping,give overrides the three numbers for a test run.
            float Stiff = 0.f, Damp = 0.f, Give = 8.f, ToneX = 1.f;   // stiffness 0: firm limits (springs stored the fall and threw it back)
            {
                TArray<FString> Tune;
                FPlatformMisc::GetEnvironmentVariable(TEXT("FB_BODY_TUNE")).ParseIntoArray(Tune, TEXT(","));
                if (Tune.Num() >= 3) { Stiff = FCString::Atof(*Tune[0]); Damp = FCString::Atof(*Tune[1]); Give = FCString::Atof(*Tune[2]); }
                if (Tune.Num() >= 4) ToneX = FCString::Atof(*Tune[3]);
            }
            CI.SetAngularSwing1Limit(ACM_Limited, FMath::Max(HalfF, Give));
            CI.SetAngularSwing2Limit(ACM_Limited, FMath::Max(HalfA, Give));
            CI.SetAngularTwistLimit(ACM_Limited, FMath::Max(Twist, Give));
            CI.ProfileInstance.bDisableCollision = true;
            CI.ProfileInstance.bEnableProjection = true;
            CI.ProfileInstance.ProjectionAngularAlpha = 1.f;   // a limit is a limit: what the solver leaves over is put right, with no speed added
            CI.ProfileInstance.ConeLimit.bSoftConstraint = Stiff > 0.f;
            CI.ProfileInstance.ConeLimit.Stiffness = Stiff;
            CI.ProfileInstance.ConeLimit.Damping = Damp;
            CI.ProfileInstance.TwistLimit.bSoftConstraint = Stiff > 0.f;
            CI.ProfileInstance.TwistLimit.Stiffness = Stiff;
            CI.ProfileInstance.TwistLimit.Damping = Damp;
            // muscle tone: a limp joint still resists being moved, or the body flops like a string of sausages
            CI.SetAngularDriveMode(EAngularDriveMode::TwistAndSwing);
            CI.SetOrientationDriveTwistAndSwing(false, false);
            CI.SetAngularVelocityDriveTwistAndSwing(Twist > .5f, true);
            CI.SetAngularVelocityTarget(FVector::ZeroVector);
            CI.SetAngularDriveParams(0.f, ToneX * P.Tone * ToneToUnreal * Out.MassKg / RefMassKg, 0.f);
#if WITH_EDITOR
            // Run from the editor's build (every test, and Play-Firebird.cmd), Unreal swaps each joint's limits
            // for the template's default profile, which is blank: every joint came out free and a shot man
            // folded into a ball. Make the default profile the same limits. A packaged game never does this.
            CT->SetDefaultProfile(CI);
#endif
            PA->ConstraintSetup.Add(CT);

            FBBody::FJoint Jt;
            Jt.Name = FName(*FString::Printf(TEXT("%s%s"), P.Joint, P.Side < 0 ? TEXT("_l") : P.Side > 0 ? TEXT("_r") : TEXT("")));
            Jt.Bone = BS->BoneName;
            Jt.ParentBone = CI.ConstraintBone2;
            Jt.Part = I;
            Jt.NeutralInParent = CS[Bone[Par]].InverseTransformVectorNoScale(N);
            Jt.FlexAxisInParent = CS[Bone[Par]].InverseTransformVectorNoScale(FVector::CrossProduct(N, U).GetSafeNormal());
            Jt.EndInBone = CS[Bone[I]].InverseTransformVectorNoScale(Dir[I]);
            Jt.PivotInParent = Plain(Bone[Par]).InverseTransformPosition(J);
            Jt.Flex[0] = F[0]; Jt.Flex[1] = F[1]; Jt.Abduct[0] = A[0]; Jt.Abduct[1] = A[1]; Jt.Twist = Twist;
            Jt.bHinge = HalfA <= .5f && HalfF > .5f;
            Out.Joints.Add(Jt);
        }

        // Parts that sit inside one another at rest must not push each other apart: a part and its parent
        // (the joint sees to that), the torso's parts two apart, and a limb against the torso part beside its root.
        for (int32 I = 0; I < Num; ++I)
            for (int32 K = 0; K < I; ++K)
            {
                const FGOSBodyPart& A = Parts[I];
                const FGOSBodyPart& B = Parts[K];
                const bool bGrand = A.Parent >= 0 && Parts[A.Parent].Parent == K && A.Side == 0 && B.Side == 0;
                const bool bSiblings = A.Parent == B.Parent && (A.Side == 0 || B.Side == 0);
                // and any two parts that already touch standing up (the thighs at the hips, an upper arm against the
                // chest): left to collide, they shove each other apart on every step and the body never lies still
                FVector OnA, OnB;
                FMath::SegmentDistToSegmentSafe(SegA[I], SegB[I], SegA[K], SegB[K], OnA, OnB);
                const bool bTouch = FVector::Dist(OnA, OnB) < SegR[I] + SegR[K] + 4.f;
                if (bTouch && A.Parent != K && !bGrand && !bSiblings)
                    UE_LOG(LogFirebird, Display, TEXT("FB_BODY %s and %s touch at rest: they pass through each other"), A.Id, B.Id);
                if (A.Parent == K || bGrand || bSiblings || bTouch) PA->CollisionDisableTable.Add(FRigidBodyIndexPair(K, I), false);
            }
        PA->UpdateBodySetupIndexMap();
        PA->UpdateBoundsBodiesArray();
        Out.bOk = true;
        UE_LOG(LogFirebird, Display, TEXT("FB_BODY fitted %s: %.0f cm, %.0f kg, %d parts, %d joints (%s)"), *Mesh->GetName(), Out.HeightCm, Out.MassKg,
            PA->SkeletalBodySetups.Num(), Out.Joints.Num(), Range == FBBody::ERange::Gymnast ? TEXT("gymnast") : TEXT("person"));
    }
}

const FBBody::FBuilt& FBBody::For(USkeletalMesh* Mesh, ERange Range)
{
    static const FBuilt None;
    if (!Mesh) return None;
    using FBBodyImpl::FEntry;
    TArray<FEntry>& BodyCache = FBBodyImpl::BodyCache;
    BodyCache.RemoveAll([](const FEntry& E) { return !E.Mesh.IsValid(); });
    for (const FEntry& E : BodyCache)
        if (E.Mesh.Get() == Mesh && E.Range == Range) return *E.Built;
    FEntry& E = BodyCache.AddDefaulted_GetRef();
    E.Mesh = Mesh;
    E.Range = Range;
    E.Built = MakeUnique<FBuilt>();
    FBBodyImpl::Build(Mesh, Range, *E.Built);
    if (!E.Built->bOk)
    {
        E.Built->Asset.Reset();
        E.Built->Joints.Reset();
        UE_LOG(LogFirebird, Display, TEXT("FB_BODY %s is not a person: %s"), *Mesh->GetName(), *E.Built->Why);
    }
    return *E.Built;
}

bool FBBody::Knockout(USkeletalMeshComponent* M, const FVector& Velocity, const FVector& Push, FName PushBone, ERange Range)
{
    if (!M || !M->GetSkeletalMeshAsset()) return false;
    // Not yet proved: until the body gym passes, bodies fall this way only in the gym (-FBScenario=body) or
    // when asked for (-FBBody). Everywhere else a man keeps the animated fall. Remove this when it passes.
    static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("FBBody")) || FCString::Stristr(FCommandLine::Get(), TEXT("FBScenario=body")) != nullptr;
    if (!bOn) return false;
    const FBuilt& B = For(M->GetSkeletalMeshAsset(), Range);
    if (!B.bOk) return false;
    UPhysicsAsset* PA = B.Asset.Get();
    M->SetPhysicsAsset(PA, true);
    M->SetCollisionObjectType(ECC_PhysicsBody);
    M->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    M->SetCollisionResponseToAllChannels(ECR_Ignore);
    M->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
    M->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
    {
        TArray<FString> Tune;   // test runs: a fifth number of 0 lets the body's own parts pass through each other
        FPlatformMisc::GetEnvironmentVariable(TEXT("FB_BODY_TUNE")).ParseIntoArray(Tune, TEXT(","));
        M->SetCollisionResponseToChannel(ECC_PhysicsBody, Tune.Num() >= 5 && FCString::Atoi(*Tune[4]) == 0 ? ECR_Ignore : ECR_Block);
    }   // its own parts, and other fallen bodies
    // Whatever he carries or wears (a torch, a hat, a rifle) rides on a bone. If it has collision of its own it is
    // an unstoppable object strapped to the body, shoving the very parts that carry it; so it stops colliding.
    {
        TArray<USceneComponent*> Worn;
        M->GetChildrenComponents(true, Worn);
        for (USceneComponent* W : Worn)
            if (UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(W))
                if (Prim->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
                {
                    UE_LOG(LogFirebird, Display, TEXT("FB_BODY worn %s had collision (%s): off for the fall"), *Prim->GetName(), *UEnum::GetValueAsString(Prim->GetCollisionObjectType()));
                    Prim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                }
    }
    M->SetAllBodiesSimulatePhysics(true);
    M->SetSimulatePhysics(true);
    M->WakeAllRigidBodies();
    M->SetAllPhysicsLinearVelocity(Velocity);

    // Going still. A dropped body only loses speed, apart from what gravity gives it. So once its fastest part has
    // slowed under 3 m/s it is settling: from then on it is damped hard, and no part may move faster than 4 m/s
    // unless it is falling. Without this, one fall in a few wedges a limb under the body and the solver feeds it
    // until the man is flung across the room (gym, headfirst, 2026-12-20: 60 m/s, three seconds after landing).
    if (UWorld* W = M->GetWorld())
    {
        TWeakObjectPtr<USkeletalMeshComponent> Weak(M);
        TWeakObjectPtr<UWorld> World(W);
        TSharedRef<int32> Tick = MakeShared<int32>(0);
        TSharedRef<bool> bSettling = MakeShared<bool>(false);
        TSharedRef<FTimerHandle> Handle = MakeShared<FTimerHandle>();
        W->GetTimerManager().SetTimer(*Handle, FTimerDelegate::CreateLambda([Weak, World, Tick, bSettling, Handle]()
        {
            USkeletalMeshComponent* Mesh = Weak.Get();
            if (!Mesh || ++*Tick > 60 * 8)   // watched for 8 seconds
            {
                if (World.IsValid()) World->GetTimerManager().ClearTimer(*Handle);
                return;
            }
            float Fastest = 0.f;
            for (const FBodyInstance* Body : Mesh->Bodies)
                if (Body && Body->IsValidBodyInstance()) Fastest = FMath::Max(Fastest, float(Body->GetUnrealWorldVelocity().Size()));
            if (!*bSettling && *Tick > 18 && Fastest < 300.f)
            {
                *bSettling = true;
                for (FBodyInstance* Body : Mesh->Bodies)
                    if (Body && Body->IsValidBodyInstance()) { Body->LinearDamping = 1.5f; Body->AngularDamping = 4.f; Body->UpdateDampingProperties(); }
            }
            if (*bSettling)
                for (FBodyInstance* Body : Mesh->Bodies)
                {
                    if (!Body || !Body->IsValidBodyInstance()) continue;
                    const FVector V = Body->GetUnrealWorldVelocity();
                    if (V.Z > -100.f && V.SizeSquared() > 400.f * 400.f) Body->SetLinearVelocity(V.GetSafeNormal() * 400.f, false);
                    const FVector Spin = Body->GetUnrealWorldAngularVelocityInRadians();
                    if (Spin.SizeSquared() > 2.f * PI * 2.f * PI) Body->SetAngularVelocityInRadians(Spin.GetSafeNormal() * 2.f * PI, false);
                }
        }), 1.f / 60.f, true);
    }

    // An animated pose is rarely anatomical (a torch arm's elbow sits 50 degrees out of its hinge plane), and a
    // firm limit that starts that far out is snapped back in one step, which tears the joint. So each joint's
    // limits open just far enough to hold the pose it was handed, then close to the real range over half a
    // second: the limb goes slack into where a real one can be.
    {
        struct FEase { float From[3], To[3]; };
        TArray<FEase> Ease;
        bool bAny = false;
        for (FConstraintInstance* C : M->Constraints)
        {
            FEase E{};
            if (C)
            {
                const float Now[3] = { float(FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentSwing1()))), float(FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentSwing2()))), float(FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentTwist()))) };
                E.To[0] = C->GetAngularSwing1Limit(); E.To[1] = C->GetAngularSwing2Limit(); E.To[2] = C->GetAngularTwistLimit();
                for (int32 A = 0; A < 3; ++A) { E.From[A] = FMath::Min(175.f, FMath::Max(E.To[A], Now[A] + 2.f)); bAny |= E.From[A] > E.To[A]; }
                C->SetAngularSwing1Limit(ACM_Limited, E.From[0]);
                C->SetAngularSwing2Limit(ACM_Limited, E.From[1]);
                C->SetAngularTwistLimit(ACM_Limited, E.From[2]);
            }
            Ease.Add(E);
        }
        if (bAny && M->GetWorld())
        {
            TWeakObjectPtr<USkeletalMeshComponent> Weak(M);
            TWeakObjectPtr<UWorld> World(M->GetWorld());
            TSharedRef<int32> Step = MakeShared<int32>(0);
            TSharedRef<FTimerHandle> Handle = MakeShared<FTimerHandle>();
            const int32 Steps = 15;   // every 1/30 s for half a second
            M->GetWorld()->GetTimerManager().SetTimer(*Handle, FTimerDelegate::CreateLambda([Weak, World, Step, Handle, Ease, Steps]()
            {
                USkeletalMeshComponent* Mesh = Weak.Get();
                const float T = float(++*Step) / Steps;
                if (Mesh && Mesh->Constraints.Num() == Ease.Num())
                    for (int32 I = 0; I < Ease.Num(); ++I)
                        if (FConstraintInstance* C = Mesh->Constraints[I])
                        {
                            C->SetAngularSwing1Limit(ACM_Limited, FMath::Lerp(Ease[I].From[0], Ease[I].To[0], T));
                            C->SetAngularSwing2Limit(ACM_Limited, FMath::Lerp(Ease[I].From[1], Ease[I].To[1], T));
                            C->SetAngularTwistLimit(ACM_Limited, FMath::Lerp(Ease[I].From[2], Ease[I].To[2], T));
                        }
                if ((!Mesh || *Step >= Steps) && World.IsValid()) World->GetTimerManager().ClearTimer(*Handle);
            }), 1.f / 30.f, true);
        }
    }
    if (!Push.IsNearlyZero())
    {
        // the push lands on the body part that carries the struck bone
        int32 Body = PA->FindControllingBodyIndex(M->GetSkeletalMeshAsset(), M->GetBoneIndex(PushBone));
        if (Body == INDEX_NONE) Body = FBBodyImpl::PartNamed(TEXT("chest"));
        if (PA->SkeletalBodySetups.IsValidIndex(Body)) M->AddImpulse(Push, PA->SkeletalBodySetups[Body]->BoneName, true);
    }
    static bool bSaid = false;
    if (!bSaid)   // once: how big and heavy the parts really came out, to catch a wrong scale
    {
        bSaid = true;
        for (const FBodyInstance* Body : M->Bodies)
            if (Body && Body->IsValidBodyInstance())
                UE_LOG(LogFirebird, Display, TEXT("FB_BODY part %s: %.1f kg, %.0f cm across, turning weight %s kg cm2, scale %s"), *Body->BodySetup->BoneName.ToString(), Body->GetBodyMass(), Body->GetBodyBounds().GetSize().GetMax(), *Body->GetBodyInertiaTensor().ToCompactString(), *Body->Scale3D.ToCompactString());
    }
    return true;
}

float FBBody::Flex(const USkeletalMeshComponent* M, const FJoint& J)
{
    const int32 Bone = M->GetBoneIndex(J.Bone), Parent = M->GetBoneIndex(J.ParentBone);
    if (Bone == INDEX_NONE || Parent == INDEX_NONE) return 0.f;
    const FTransform P = M->GetBoneTransform(Parent);
    const FVector N = P.TransformVectorNoScale(J.NeutralInParent), Axis = P.TransformVectorNoScale(J.FlexAxisInParent);
    const FVector C = M->GetBoneTransform(Bone).TransformVectorNoScale(J.EndInBone);
    return FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(N, C), Axis), FVector::DotProduct(N, C)));
}

FBBody::FWorst FBBody::Measure(const USkeletalMeshComponent* M, ERange Range)
{
    FWorst W;
    if (!M || !M->GetSkeletalMeshAsset()) return W;
    const FBuilt& B = For(M->GetSkeletalMeshAsset(), Range);
    for (const FJoint& J : B.Joints)
    {
        const int32 Bone = M->GetBoneIndex(J.Bone), Parent = M->GetBoneIndex(J.ParentBone);
        if (Bone == INDEX_NONE || Parent == INDEX_NONE) continue;
        if (J.bHinge)
        {
            const float F = Flex(M, J), Over = FMath::Max3(0.f, J.Flex[0] - F, F - J.Flex[1]);
            if (Over > W.HingeOverDeg) { W.HingeOverDeg = Over; W.Hinge = J.Name; }
        }
        const float Stretch = FVector::Dist(M->GetBoneTransform(Bone).GetLocation(), M->GetBoneTransform(Parent).TransformPositionNoScale(J.PivotInParent));
        if (Stretch > W.StretchCm) { W.StretchCm = Stretch; W.Stretched = J.Name; }
    }
    for (const FConstraintInstance* C : M->Constraints)
    {
        if (!C) continue;
        const FJoint* J = B.Joints.FindByPredicate([&](const FJoint& X) { return X.Bone == C->ConstraintBone1; });
        if (!J) continue;
        const float Over = FMath::Max3(
            FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentSwing1())) - C->GetAngularSwing1Limit(),
            FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentSwing2())) - C->GetAngularSwing2Limit(),
            FMath::Abs(FMath::RadiansToDegrees(C->GetCurrentTwist())) - C->GetAngularTwistLimit());
        if (Over > W.LimitOverDeg) { W.LimitOverDeg = Over; W.Limit = J->Name; }
    }
    for (const FBodyInstance* Body : M->Bodies)
        if (Body && Body->IsValidBodyInstance()) W.SpeedCmS = FMath::Max(W.SpeedCmS, float(Body->GetUnrealWorldVelocity().Size()));
    return W;
}
