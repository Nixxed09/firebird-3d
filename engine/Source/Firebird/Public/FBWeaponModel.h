#pragma once

#include "CoreMinimal.h"

class USceneComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class AActor;

// Builds a weapon's model for anyone who shows one: your hands, a teammate's figure, a pickup.
namespace FBWeaponModel
{
    struct FParts
    {
        USceneComponent* Root = nullptr;
        USkeletalMeshComponent* Rig = nullptr;        // null for the sixgun and for a missing model
        TArray<UStaticMeshComponent*> Solid;          // the parts that are plain meshes
    };
    // the sixgun, every working part on its own hinge (FBSixgun.cpp)
    struct FSixgun
    {
        UStaticMeshComponent *Body = nullptr, *Cylinder = nullptr, *Hammer = nullptr, *Trigger = nullptr, *Gate = nullptr, *Rod = nullptr;
        TArray<UStaticMeshComponent*> All;
    };
    void BuildSixgun(AActor* Owner, USceneComponent* Root, FSixgun& Out, bool bClose = false);
    bool HasGlove();   // the jointed period glove is imported (tools/editor/import_glove.py): the sixgun wears it
    // bClose: the one in your own hands (first person, never casts a shadow)
    FParts Build(AActor* Owner, USceneComponent* Parent, uint8 Kind, bool bClose);
    // hold the working parts at a point of their cycle, 0..1
    void Pose(USkeletalMeshComponent* Rig, float Cycle);
}
