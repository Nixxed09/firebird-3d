#include "FBWeaponModel.h"
#include "FirebirdCharacter.h"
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

}

void AFirebirdCharacter::RefreshGunFinish()
{
    // The replicated hero drives both surfaces. Keep baked wood, bluing,
    // leather, sight contrast and weapon-specific energy colours intact.
    const FFBHeroDef& Hero = FBHeroes::Get(HeroIndex);
    // Darken the dye over steel. Using the cloth albedo straight clips
    // the amber and ivory finishes in daylight.
    if (GunEnamel) GunEnamel->SetVectorParameterValue(TEXT("Color"),
        FMath::Lerp(Hero.Coat, Hero.Trim, .16f) * FLinearColor(.34f, .34f, .34f, 1.f));
    if (GunMetal) GunMetal->SetVectorParameterValue(TEXT("Color"), Hero.Metal);
}

UMaterialInstanceDynamic* AFirebirdCharacter::GunFinish(bool bMetal)
{
    auto& Finish = bMetal ? GunMetal : GunEnamel;
    if (!Finish)
    {
        Finish = FB::MakeSurface(this, FLinearColor::Black, 0.f, bMetal ? .30f : .36f, bMetal ? .88f : .54f);
        RefreshGunFinish();
    }
    return Finish.Get();
}

FBWeaponModel::FParts FBWeaponModel::Build(AActor* Owner, USceneComponent* Parent, uint8 Kind, bool bClose)
{
    FParts Out;
    Out.Root = NewObject<USceneComponent>(Owner);
    Out.Root->SetupAttachment(Parent);
    Out.Root->RegisterComponent();
    const FFBWeaponDef& D = FBWeapons::Get(Kind);
    if (!*D.Mesh) 
    {
        if (bClose) return Out;   // your own is built by FBSixgun.cpp, which works its parts
        FSixgun Gun;
        BuildSixgun(Owner, Out.Root, Gun);
        Out.Solid.Append(Gun.All);
        return Out;
    }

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
    // Pickups have no holder. Only change a named fittings slot, never
    // material zero on a new model with an unknown layout.
    if (auto* Holder = Cast<AFirebirdCharacter>(Owner))
    {
        for (FName Fitting : {FName(TEXT("M_Brass")), FName(TEXT("M_PolishedBrass")), FName(TEXT("M_SatinSteel"))})
        {
            const int32 Slot = C->GetMaterialIndex(Fitting);
            if (Slot == INDEX_NONE) continue;
            C->SetMaterial(Slot, Holder->GunFinish(true));
            break;
        }
    }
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
