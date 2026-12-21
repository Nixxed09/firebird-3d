// The shared GamesOS human body, in Unreal. One description (GamesOSBodySpec.gen.h, made from
// ProductOS GamesOS/toolkit/body/human_body.json) gives every human skeleton its body parts, their weight
// and how far each joint really bends. Nothing is set up per character: the parts are fitted to the
// skeleton the first time a mesh needs them. A mesh that is not a person (a hound, a machine) is refused
// and keeps whatever it did before.
#pragma once
#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"

class USkeletalMesh;
class USkeletalMeshComponent;
class UPhysicsAsset;

namespace FBBody
{
    // How far the joints go: anyone, or a trained gymnast (splits, back bends).
    enum class ERange : uint8 { Person, Gymnast };

    struct FJoint
    {
        FName Name;                 // "knee_l", "shoulder_r"
        FName Bone, ParentBone;     // the bones the two body parts ride on
        int32 Part = 0;             // row in GOSBody::Parts
        FVector NeutralInParent = FVector::ForwardVector;   // where the part points at 0 degrees, in the parent bone
        FVector FlexAxisInParent = FVector::UpVector;       // turning about this bends the joint the flex way
        FVector EndInBone = FVector::ForwardVector;         // where the part points, in its own bone
        FVector PivotInParent = FVector::ZeroVector;        // where the joint sits, in the parent bone
        float Flex[2] = { 0.f, 0.f }, Abduct[2] = { 0.f, 0.f }, Twist = 0.f;   // the limits in use, degrees
        bool bHinge = false;        // a knee or an elbow: one way only
    };

    struct FBuilt
    {
        TStrongObjectPtr<UPhysicsAsset> Asset;
        TArray<FJoint> Joints;
        float HeightCm = 0.f, MassKg = 0.f;
        bool bOk = false;
        FString Why;                // when not ok: what the skeleton lacks
    };

    // The body for this mesh, fitted once and kept. Never null; check bOk.
    const FBuilt& For(USkeletalMesh* Mesh, ERange Range = ERange::Person);

    // Let the body fall. Velocity is what it was doing; Push is a change of speed given to the part on
    // PushBone (or the nearest part above it). False when the mesh is not a person: nothing was changed.
    bool Knockout(USkeletalMeshComponent* M, const FVector& Velocity, const FVector& Push, FName PushBone, ERange Range = ERange::Person);

    // Degrees the joint is bent the flex way right now (a knee: 0 straight, 140 folded).
    float Flex(const USkeletalMeshComponent* M, const FJoint& J);

    // The worst thing true of a falling body this frame, for tests.
    struct FWorst
    {
        float HingeOverDeg = 0.f; FName Hinge;      // a knee or elbow past its range (backwards counts)
        float LimitOverDeg = 0.f; FName Limit;      // any joint past its cone or twist
        float StretchCm = 0.f; FName Stretched;     // a joint pulled apart
        float SpeedCmS = 0.f;                       // the fastest part
    };
    FWorst Measure(const USkeletalMeshComponent* M, ERange Range = ERange::Person);
}
