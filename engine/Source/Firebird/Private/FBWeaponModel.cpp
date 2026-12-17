#include "FBWeaponModel.h"
#include "FBWeapons.h"
#include "Firebird.h"
#include "FBArt.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
    template <class T> T* Asset(const TCHAR* Path)
    {
        static TMap<FString, T*> Cache;
        if (!Path || !*Path) return nullptr;
        if (T** Found = Cache.Find(Path)) return *Found;
        T* A = LoadObject<T>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
        if (A) A->AddToRoot();
        else UE_LOG(LogFirebird, Warning, TEXT("FB_WEAPON_MODEL_MISSING %s"), Path);
        Cache.Add(Path, A);
        return A;
    }

    // the sixgun for a figure across the room or on a pickup: the first-person one, simplified
    void BuildSixgun(AActor* Owner, FBWeaponModel::FParts& Out)
    {
        UMaterialInterface* Brass = FBArt::Surface(Owner, TEXT("M_FB_GoldEdge"), FLinearColor(.94f, .61f, .22f));
        UMaterialInterface* Frame = FBArt::Surface(Owner, TEXT("M_FB_Bronze"), FLinearColor(.44f, .22f, .085f));
        // a lighter gunmetal than the first-person one: at arena distance near-black steel vanishes against the armour
        UMaterialInterface* Steel = FB::MakeSurface(Owner, FLinearColor(0.16f, 0.17f, 0.19f), 0.f, 0.3f, 1.f);
        UMaterialInterface* Enamel = FBArt::Material(TEXT("M_FB_FeatherEnamel"));
        UStaticMesh* Cyl = FB::Cylinder();
        const FRotator AlongX(-90.f, 0.f, 0.f);
        auto Part = [&](const FVector& Size, const FVector& At, UMaterialInterface* Mat, UStaticMesh* Mesh = nullptr, const FRotator& Rot = FRotator::ZeroRotator)
        {
            UStaticMeshComponent* C = FB::AddPart(Owner, Out.Root, NAME_None, Size, At, Mat, Mesh);
            C->SetRelativeRotation(Rot);
            Out.Solid.Add(C);
        };
        Part(FVector(10.5f, 2.4f, 4.f), FVector(5.3f, 0.f, 3.1f), Frame);
        Part(FVector(2.f, 2.f, 14.4f), FVector(17.6f, 0.f, 6.2f), Steel, Cyl, AlongX);
        Part(FVector(1.2f, 1.2f, 8.5f), FVector(15.f, 0.f, 4.7f), Steel, Cyl, AlongX);
        Part(FVector(1.2f, 0.4f, 1.1f), FVector(23.f, 0.f, 8.1f), Steel);
        Part(FVector(5.f, 5.f, 5.4f), FVector(6.f, 0.f, 4.4f), Enamel, Cyl, AlongX);
        Part(FVector(2.f, 1.2f, 1.6f), FVector(-0.6f, 0.f, 6.f), Steel);
        Part(FVector(5.4f, 0.8f, 0.6f), FVector(4.8f, 0.f, -1.7f), Brass);
        Part(FVector(3.2f, 2.8f, 9.f), FVector(-1.6f, 0.f, -2.4f), Enamel, nullptr, FRotator(-22.f, 0.f, 0.f));
        Part(FVector(3.6f, 3.f, 0.9f), FVector(-3.4f, 0.f, -6.6f), Brass, nullptr, FRotator(-22.f, 0.f, 0.f));
    }
}

FBWeaponModel::FParts FBWeaponModel::Build(AActor* Owner, USceneComponent* Parent, uint8 Kind, bool bClose)
{
    FParts Out;
    Out.Root = NewObject<USceneComponent>(Owner);
    Out.Root->SetupAttachment(Parent);
    Out.Root->RegisterComponent();
    const FFBWeaponDef& D = FBWeapons::Get(Kind);
    if (!*D.Mesh) { if (!bClose) BuildSixgun(Owner, Out); return Out; }

    USkeletalMesh* Mesh = Asset<USkeletalMesh>(D.Mesh);
    UAnimSequence* Anim = Asset<UAnimSequence>(D.Anim);
    if (!Mesh)
    {
        // never an empty hand: stand in with the lever rifle until the model is imported
        const FFBWeaponDef& Spare = FBWeapons::Get(uint8(EFBWeapon::Repeater));
        Mesh = Asset<USkeletalMesh>(Spare.Mesh);
        Anim = Asset<UAnimSequence>(Spare.Anim);
    }
    if (!Mesh) return Out;
    USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(Owner);
    C->SetupAttachment(Out.Root);
    C->SetSkeletalMesh(Mesh);
    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    C->SetCanEverAffectNavigation(false);
    C->SetCastShadow(!bClose);
    C->RegisterComponent();
    const int32 GlowSlot = C->GetMaterialIndex(TEXT("M_AetherGlow"));
    if (GlowSlot != INDEX_NONE) C->SetMaterial(GlowSlot, FB::MakeSurface(Owner, D.Glow, 0.f, .3f, .9f));
    if (Anim)
    {
        C->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        C->SetAnimation(Anim);
        C->SetPlayRate(0.f);
        C->SetPosition(0.f, false);
    }
    Out.Rig = C;
    return Out;
}

void FBWeaponModel::Pose(USkeletalMeshComponent* Rig, float Cycle)
{
    if (!Rig) return;
    UAnimSingleNodeInstance* Node = Rig->GetSingleNodeInstance();
    if (const UAnimSequence* Anim = Node ? Cast<UAnimSequence>(Node->GetAnimationAsset()) : nullptr)
        Rig->SetPosition(FMath::Clamp(Cycle, 0.f, 1.f) * Anim->GetPlayLength(), false);
}
