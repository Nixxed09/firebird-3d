#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FBHollowAnim.generated.h"

class UAnimSequence;

// What a bad guy's whole body is doing. Moving about is the base; everything else blends over it.
UENUM()
enum class EFBAct : uint8 { Move, Brace, Windup, Throw, Slam, Impact, Cracked, Release, Fall, Count };

// One clip laid over everything before it in the list.
struct FFBClipLayer { const UAnimSequence* Clip = nullptr; float Time = 0.f; float Alpha = 1.f; };

struct FFBHollowPose
{
    FName GuardUpper, GuardLower;
    float GuardBend = 0.f, GuardRoll = 0.f;
    TArray<FFBClipLayer, TInlineAllocator<8>> Layers;
    FVector2f Look = FVector2f::ZeroVector;   // degrees: yaw, pitch. It turns its trunk and head to what it hunts
    FVector2f Lean = FVector2f::ZeroVector;   // degrees, along the body's own x and y: hits, starts and stops
    FVector2f HeadSnap = FVector2f::ZeroVector; // degrees: directional head/neck snap-back on headshots
    float TwistYaw = 0.f;                       // degrees: shoulder/torso twist on arm hits
    float LegBuckle = 0.f;                      // degrees: forward stumble dip on leg shots
};

struct FFBHollowProxy : public FAnimInstanceProxy
{
    FFBHollowProxy() {}
    FFBHollowProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}
    virtual void PreUpdate(UAnimInstance* In, float Dt) override;
    virtual bool Evaluate(FPoseContext& Output) override;
    FFBHollowPose Pose;
};

// Plays the Blender clips of AHollow and its kinds. The walk is driven by ground covered, not
// by time, so a planted foot stays planted. Looking, flinching and leaning are added on top.
UCLASS(Transient)
class FIREBIRD_API UFBHollowAnim : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual void NativeUpdateAnimation(float Dt) override;
    // Clips are A_<Who>_<Name>. Strides in metres per whole cycle: forward, and sideways.
    void Wear(const TCHAR* Folder, const TCHAR* Who, float FwdMetres, float SideMetres);
    void Kick(const FVector& WorldDir, float Degrees);
    void KickZone(const FVector& WorldDir, FName Part, float Degrees, float Torque = 0.f);
    float Length(EFBAct Act) const;
    FFBHollowPose Pose;
    float Stepped = 0.f;   // whole footfalls so far (two a cycle), for sounds

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FFBHollowProxy(this); }
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }

private:
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Walks;   // Idle, Fwd, Back, Left, Right
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Acts;    // by EFBAct
    float Weight[int32(EFBAct::Count)] = {};
    float Clock[int32(EFBAct::Count)] = {};
    FVector2f Way = FVector2f(1, 0);        // smoothed heading: forward and right, -1..1
    float Going = 0.f, Phase = 0.f, IdleT = 0.f, FwdCycle = 200.f, SideCycle = 125.f;
    FVector2f Lean = FVector2f::ZeroVector, LeanSpeed = FVector2f::ZeroVector;
    FVector2f HeadSnap = FVector2f::ZeroVector, HeadSnapSpeed = FVector2f::ZeroVector;
    float TwistYaw = 0.f, TwistSpeed = 0.f;
    float LegBuckle = 0.f, BuckleSpeed = 0.f;
    FVector LastVelocity = FVector::ZeroVector;
};
