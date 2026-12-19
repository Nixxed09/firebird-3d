#pragma once

#include "CoreMinimal.h"

class AFirebirdCharacter;
class USkeletalMeshComponent;
class UStaticMeshComponent;

// Visual headgear / animal crest / mantle silhouette attached to the player's 3D body.
enum class EFBHeroCrest : uint8
{
    FirebirdWings,
    StarCrest,
    AviatorGoggles,
    BellCrown,
    LanternHood,
    WolfEars,
    LionMane,
    OwlTufts,
    BearHood,
    FoxEars,
    RavenCowl,
    StagAntlers,
    DragonHorns,
    FireHelmet,
    CoilPack,
    CavalryHat,
    PlumeCap,
    KnightHelm,
    ClockworkHalo,
    AstrolabeCrown
};

// One playable hero in Firebird's 20-character roster (Nix, Family/Heroes, Animal Kin,
// 1890s Ashgate People, and Old-Earth Archetypes). Zero neon: dyed cloth, leather, brass, bone.
struct FFBHeroDef
{
    const TCHAR* Id;
    const TCHAR* Name;
    const TCHAR* Category;      // HERO, ANIMAL, PEOPLE, ARCHETYPE
    const TCHAR* Title;
    const TCHAR* Bio;
    const TCHAR* TraitText;
    FLinearColor Coat;          // primary dyed cloth / hide
    FLinearColor Trim;          // secondary trim / feathers / sash
    FLinearColor Metal;         // brass / iron / copper accent
    EFBHeroCrest Crest;
    float BonusHp = 0.f;        // added to base 100 HP
    float SpeedMult = 1.f;      // run speed multiplier
    float ReloadMult = 1.f;     // <1 reloads faster
    float BellBonus = 0.f;      // seconds shaved off Bell Blaster cooldown
    float HealBonus = 0.f;      // extra HP on rescue
    float DashMult = 1.f;       // >1 recharges dash faster
    int32 BonusSparks = 0;      // extra starting sparks
};

namespace FBHeroes
{
    constexpr int32 Count = 20;
    FIREBIRD_API const FFBHeroDef& Get(int32 Index);
    FIREBIRD_API int32 ClampIndex(int32 Index);
    // Applies the hero's dyed-cloth materials and builds their 3D headgear/crest on Visual.
    FIREBIRD_API void Dress(AActor* Owner, USkeletalMeshComponent* Visual, int32 HeroIndex, TArray<TObjectPtr<UStaticMeshComponent>>& OutProps);
}
