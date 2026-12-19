#include "FBHeroes.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FBArt.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
    inline FLinearColor RGB(uint8 R, uint8 G, uint8 B)
    {
        return FLinearColor::FromSRGBColor(FColor(R, G, B));
    }

    const TArray<FFBHeroDef>& HeroTable()
    {
        static const TArray<FFBHeroDef> T = {
            // ---- HEROES & FAMILY (1-5) ----------------------------------------------------
            {
                TEXT("nix"), TEXT("NIX"), TEXT("HERO"), TEXT("The Firebird"),
                TEXT("The flame no reset can put out. Swept golden flight feathers and an ashgate coat."),
                TEXT("+10 Max HP  •  Swift Dash Recharge"),
                RGB(204, 114, 34), RGB(192, 46, 36), RGB(226, 182, 76), EFBHeroCrest::FirebirdWings,
                10.f, 1.0f, 1.0f, 0.f, 0.f, 1.12f, 0
            },
            {
                TEXT("phoenix"), TEXT("PHOENIX"), TEXT("HERO"), TEXT("Ashgate Marshal"),
                TEXT("Leads the charge through the burning square with twin sunlit plumes and a steady trigger."),
                TEXT("10% Faster Reload  •  +5 Max HP"),
                RGB(186, 86, 26), RGB(236, 194, 86), RGB(214, 166, 84), EFBHeroCrest::StarCrest,
                5.f, 1.0f, 0.90f, 0.f, 0.f, 1.0f, 0
            },
            {
                TEXT("riley"), TEXT("RILEY"), TEXT("HERO"), TEXT("Aether Scout"),
                TEXT("Ashgate's field tactician in copper-patina cloth and brass telemetry goggles."),
                TEXT("Bell Blaster -1.0 s Cooldown  •  +5% Speed"),
                RGB(74, 116, 110), RGB(224, 212, 184), RGB(196, 158, 92), EFBHeroCrest::AviatorGoggles,
                0.f, 1.05f, 1.0f, 1.0f, 0.f, 1.0f, 0
            },
            {
                TEXT("odo"), TEXT("ODO"), TEXT("HERO"), TEXT("Master Bellwright"),
                TEXT("Keeper of Ashgate's belfry grid. Wears a forged bronze apron and miniature bell crown."),
                TEXT("+25 Max HP  •  +5 Rescue Heal"),
                RGB(118, 78, 44), RGB(196, 152, 78), RGB(210, 164, 72), EFBHeroCrest::BellCrown,
                25.f, 0.96f, 1.0f, 0.f, 5.f, 1.0f, 0
            },
            {
                TEXT("cinder"), TEXT("CINDER"), TEXT("HERO"), TEXT("Lantern Runner"),
                TEXT("Dashes across roofs and arcades relighting Ashgate's street lamps ahead of the fire."),
                TEXT("+8% Move Speed  •  +20% Dash Recharge"),
                RGB(152, 56, 32), RGB(236, 216, 178), RGB(214, 146, 56), EFBHeroCrest::LanternHood,
                0.f, 1.08f, 1.0f, 0.f, 0.f, 1.20f, 0
            },

            // ---- ANIMAL KIN (6-13) --------------------------------------------------------
            {
                TEXT("bramble"), TEXT("BRAMBLE"), TEXT("ANIMAL"), TEXT("Timber Wolf"),
                TEXT("Grey-pelted mountain wolf in a stitched leather hunting coat. Relentless in the streets."),
                TEXT("+10% Move Speed  •  Fast Dash"),
                RGB(96, 98, 102), RGB(168, 128, 84), RGB(178, 162, 134), EFBHeroCrest::WolfEars,
                0.f, 1.10f, 1.0f, 0.f, 0.f, 1.14f, 0
            },
            {
                TEXT("aurelia"), TEXT("AURELIA"), TEXT("ANIMAL"), TEXT("Golden Lion"),
                TEXT("Crowned in hammered golden mane plates and crimson cloth. Stands firm against Giants."),
                TEXT("+20 Max HP  •  +8 Rescue Heal"),
                RGB(206, 152, 54), RGB(166, 40, 34), RGB(238, 196, 82), EFBHeroCrest::LionMane,
                20.f, 1.0f, 1.0f, 0.f, 8.f, 1.0f, 0
            },
            {
                TEXT("vesper"), TEXT("VESPER"), TEXT("ANIMAL"), TEXT("Barn Owl"),
                TEXT("Silent parchment-feathered marksman with gilded night-lenses perched high on the galleries."),
                TEXT("12% Faster Reload  •  +15 Starting Sparks"),
                RGB(214, 198, 166), RGB(132, 92, 58), RGB(204, 166, 92), EFBHeroCrest::OwlTufts,
                0.f, 1.02f, 0.88f, 0.f, 0.f, 1.0f, 15
            },
            {
                TEXT("kodiak"), TEXT("KODIAK"), TEXT("ANIMAL"), TEXT("Iron Bear"),
                TEXT("Broad-shouldered chestnut bruiser armored in riveted iron pauldrons. Built to tank Titans."),
                TEXT("+35 Max HP  •  Heavy Vanguard"),
                RGB(102, 62, 38), RGB(74, 70, 66), RGB(164, 132, 86), EFBHeroCrest::BearHood,
                35.f, 0.94f, 1.0f, 0.f, 0.f, 1.0f, 0
            },
            {
                TEXT("russet"), TEXT("RUSSET"), TEXT("ANIMAL"), TEXT("Red Fox"),
                TEXT("Quick-footed copper fox wrapped in a cream scarf. Flanks every barricade before crews turn."),
                TEXT("+10% Move Speed  •  +22% Dash Recharge"),
                RGB(192, 84, 34), RGB(238, 224, 198), RGB(194, 148, 86), EFBHeroCrest::FoxEars,
                -5.f, 1.10f, 0.95f, 0.f, 0.f, 1.22f, 0
            },
            {
                TEXT("corvus"), TEXT("CORVUS"), TEXT("ANIMAL"), TEXT("Bell Tower Raven"),
                TEXT("Soot-plumed watcher of Ashgate's spire in a beaked bronze cowl and swept wing cloak."),
                TEXT("Bell Blaster -1.2 s  •  8% Faster Reload"),
                RGB(42, 42, 48), RGB(138, 118, 92), RGB(196, 158, 92), EFBHeroCrest::RavenCowl,
                0.f, 1.03f, 0.92f, 1.2f, 0.f, 1.0f, 0
            },
            {
                TEXT("sylvan"), TEXT("SYLVAN"), TEXT("ANIMAL"), TEXT("Great Stag"),
                TEXT("Forest-moss guardian bearing tall brass-tipped antlers. Heals the whole squad on rescues."),
                TEXT("+15 Max HP  •  +12 Rescue Heal"),
                RGB(64, 102, 56), RGB(182, 154, 106), RGB(214, 176, 98), EFBHeroCrest::StagAntlers,
                15.f, 1.02f, 1.0f, 0.f, 12.f, 1.0f, 0
            },
            {
                TEXT("drake"), TEXT("DRAKE"), TEXT("ANIMAL"), TEXT("Ember Wyrmling"),
                TEXT("Horned dragon-kin of the Old Earth forges, scaled in burnished bronze and oxblood cloak."),
                TEXT("+20 Max HP  •  Bell Blaster -0.8 s"),
                RGB(148, 42, 32), RGB(194, 134, 54), RGB(224, 168, 66), EFBHeroCrest::DragonHorns,
                20.f, 1.0f, 1.0f, 0.8f, 0.f, 1.05f, 0
            },

            // ---- 1890s ASHGATE PEOPLE (14-17) ---------------------------------------------
            {
                TEXT("vane"), TEXT("CAPTAIN VANE"), TEXT("PEOPLE"), TEXT("Fire-Brigade Chief"),
                TEXT("Commands Ashgate's steam-pumper crew in an oxblood turnout coat and gleaming brass helmet."),
                TEXT("+20 Max HP  •  10% Faster Reload"),
                RGB(154, 34, 30), RGB(44, 38, 34), RGB(232, 190, 82), EFBHeroCrest::FireHelmet,
                20.f, 1.0f, 0.90f, 0.f, 0.f, 1.0f, 0
            },
            {
                TEXT("ada"), TEXT("ADA SPARK"), TEXT("PEOPLE"), TEXT("Coil Engineer"),
                TEXT("Rebuilds lost Tartarian induction arms from her workshop. Carries a copper coil pack."),
                TEXT("+25 Starting Sparks  •  Bell -1.0 s"),
                RGB(58, 92, 124), RGB(178, 102, 58), RGB(204, 162, 92), EFBHeroCrest::CoilPack,
                0.f, 1.0f, 1.0f, 1.0f, 0.f, 1.0f, 25
            },
            {
                TEXT("silas"), TEXT("SILAS REED"), TEXT("PEOPLE"), TEXT("Frontier Sharpshooter"),
                TEXT("Dusty walnut duster, wide-brimmed cavalry hat, and lightning-fast lever-rifle hands."),
                TEXT("15% Faster Reload  •  +10 Starting Sparks"),
                RGB(122, 88, 56), RGB(186, 152, 104), RGB(174, 140, 84), EFBHeroCrest::CavalryHat,
                0.f, 1.0f, 0.85f, 0.f, 0.f, 1.0f, 10
            },
            {
                TEXT("mara"), TEXT("MARA CHIME"), TEXT("PEOPLE"), TEXT("Street Acrobat"),
                TEXT("Vaults across Ashgate's market awnings in a plum velvet jacket and plumed cap."),
                TEXT("+12% Move Speed  •  +18% Dash Recharge"),
                RGB(116, 48, 106), RGB(232, 196, 118), RGB(214, 174, 88), EFBHeroCrest::PlumeCap,
                -5.f, 1.12f, 1.0f, 0.f, 0.f, 1.18f, 0
            },

            // ---- OLD-EARTH ARCHETYPES (18-20) ---------------------------------------------
            {
                TEXT("sol"), TEXT("WARDEN SOL"), TEXT("ARCHETYPE"), TEXT("Tartarian Knight"),
                TEXT("Armored defender of the star-fort walls in pale limestone plate and a crested brass helm."),
                TEXT("+30 Max HP  •  +5 Rescue Heal"),
                RGB(186, 174, 150), RGB(196, 154, 78), RGB(224, 186, 92), EFBHeroCrest::KnightHelm,
                30.f, 0.96f, 1.0f, 0.f, 5.f, 1.0f, 0
            },
            {
                TEXT("clockwork"), TEXT("CLOCKWORK"), TEXT("ARCHETYPE"), TEXT("Brass Automaton"),
                TEXT("A ticking brass-and-copper construct wound by Odo himself, crowned with a turning gear halo."),
                TEXT("+20 Max HP  •  +25 Starting Sparks"),
                RGB(178, 134, 64), RGB(96, 128, 116), RGB(228, 188, 86), EFBHeroCrest::ClockworkHalo,
                20.f, 0.98f, 0.94f, 0.f, 0.f, 1.0f, 25
            },
            {
                TEXT("solaris"), TEXT("SOLARIS"), TEXT("ARCHETYPE"), TEXT("Alchemist Sage"),
                TEXT("Keeper of the sun-dial astrolabe crown and old-world flame resonance."),
                TEXT("Bell Blaster -1.2 s  •  +10 Rescue Heal"),
                RGB(88, 44, 92), RGB(226, 184, 82), RGB(238, 202, 102), EFBHeroCrest::AstrolabeCrown,
                10.f, 1.0f, 1.0f, 1.2f, 10.f, 1.0f, 0
            }
        };
        return T;
    }

    UStaticMesh* Shape(const TCHAR* Name)
    {
        return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"), Name, Name));
    }
}

namespace FBHeroes
{
    int32 ClampIndex(int32 Index)
    {
        return FMath::Clamp(Index, 0, Count - 1);
    }

    const FFBHeroDef& Get(int32 Index)
    {
        return HeroTable()[ClampIndex(Index)];
    }

    void Dress(AActor* Owner, USkeletalMeshComponent* Visual, int32 HeroIndex, TArray<TObjectPtr<UStaticMeshComponent>>& OutProps)
    {
        if (!Owner || !Visual) return;
        for (UStaticMeshComponent* Old : OutProps)
            if (IsValid(Old)) Old->DestroyComponent();
        OutProps.Reset();

        const FFBHeroDef& H = Get(HeroIndex);

        // Apply authentic dyed-cloth and period metallic materials to the skeletal body (zero neon).
        const int32 SuitSlot = Visual->GetMaterialIndex(TEXT("M_FB_Bronze"));
        if (SuitSlot != INDEX_NONE)
            Visual->SetMaterial(SuitSlot, FBArt::Surface(Owner, TEXT("M_FB_Bronze"), H.Coat * 0.78f + FLinearColor(.12f, .10f, .08f)));
        const int32 GlowSlot = Visual->GetMaterialIndex(TEXT("M_FB_Amber"));
        if (GlowSlot != INDEX_NONE)
            Visual->SetMaterial(GlowSlot, FB::MakeSurface(Owner, H.Trim, 0.f, 0.62f, 0.15f));

        if (Owner->GetNetMode() == NM_DedicatedServer) return;

        UMaterialInterface* CoatMat  = FB::MakeSurface(Owner, H.Coat,  0.f, 0.72f, 0.05f);
        UMaterialInterface* TrimMat  = FB::MakeSurface(Owner, H.Trim,  0.f, 0.62f, 0.15f);
        UMaterialInterface* MetalMat = FB::MakeSurface(Owner, H.Metal, 0.f, 0.30f, 0.88f);
        UMaterialInterface* DarkMat  = FB::MakeSurface(Owner, FLinearColor(0.05f, 0.04f, 0.035f), 0.f, 0.55f, 0.65f);

        UStaticMesh* Cone   = Shape(TEXT("Cone"));
        UStaticMesh* Sphere = Shape(TEXT("Sphere"));
        UStaticMesh* Cyl    = Shape(TEXT("Cylinder"));
        UStaticMesh* Cube   = Shape(TEXT("Cube"));
        UStaticMesh* Wing   = FBArt::Mesh(TEXT("SM_FB_FeatherWing"));
        UStaticMesh* Bell   = FBArt::Mesh(TEXT("SM_FB_Bell"));
        UStaticMesh* Ring   = FBArt::Mesh(TEXT("SM_FB_ResonanceRing"));
        UStaticMesh* Shard  = FBArt::Mesh(TEXT("SM_FB_AshShard"));

        const bool bIsPlayerPawn = Cast<AFirebirdCharacter>(Owner) != nullptr;
        // Attach a clean 3D prop on a bone socket (WorldSpaceRepresentation on players so teammates see it without blocking 1st-person aim).
        auto Add = [&](FName Bone, UStaticMesh* Mesh, FVector Loc, FRotator Rot, FVector Scale, UMaterialInterface* Mat)
        {
            if (!Mesh || Visual->GetBoneIndex(Bone) == INDEX_NONE) return;
            UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
            C->SetStaticMesh(Mesh);
            if (Mat) C->SetMaterial(0, Mat);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetCastShadow(false);
            if (bIsPlayerPawn) C->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
            C->SetupAttachment(Visual, Bone);
            C->SetRelativeLocation(Loc);
            C->SetRelativeRotation(Rot);
            C->SetRelativeScale3D(Scale);
            C->RegisterComponent();
            OutProps.Add(C);
        };

        const FName Head(TEXT("head"));
        const FName Chest(TEXT("chest"));

        switch (H.Crest)
        {
        case EFBHeroCrest::FirebirdWings:
            // Nix: swept golden Firebird flight wings on the back + central feather crest
            Add(Chest, Wing ? Wing : Cone, FVector(-14, -10, 6), FRotator(15, -145, 10), FVector(0.55f), MetalMat);
            Add(Chest, Wing ? Wing : Cone, FVector(-14,  10, 6), FRotator(15,  145, -10), FVector(0.55f), MetalMat);
            Add(Head,  Shard ? Shard : Cone, FVector(0, 0, 16), FRotator(-18, 0, 0), FVector(0.14f, 0.08f, 0.28f), TrimMat);
            break;

        case EFBHeroCrest::StarCrest:
            // Phoenix: twin swept brass plumes + star badge
            Add(Head, Shard ? Shard : Cone, FVector(0, -7, 15), FRotator(-12, 0, -24), FVector(0.11f, 0.07f, 0.25f), MetalMat);
            Add(Head, Shard ? Shard : Cone, FVector(0,  7, 15), FRotator(-12, 0,  24), FVector(0.11f, 0.07f, 0.25f), MetalMat);
            Add(Chest, Wing ? Wing : Cone, FVector(-12, 0, 8), FRotator(0, 180, 0), FVector(0.42f), TrimMat);
            break;

        case EFBHeroCrest::AviatorGoggles:
            // Riley: twin brass aviator goggles + side telemetry antenna
            Add(Head, Cyl, FVector(12, -5.5f, 3), FRotator(90, 0, 0), FVector(0.08f, 0.08f, 0.04f), MetalMat);
            Add(Head, Cyl, FVector(12,  5.5f, 3), FRotator(90, 0, 0), FVector(0.08f, 0.08f, 0.04f), MetalMat);
            Add(Head, Cyl, FVector(13, -5.5f, 3), FRotator(90, 0, 0), FVector(0.06f, 0.06f, 0.045f), TrimMat);
            Add(Head, Cyl, FVector(13,  5.5f, 3), FRotator(90, 0, 0), FVector(0.06f, 0.06f, 0.045f), TrimMat);
            break;

        case EFBHeroCrest::BellCrown:
            // Odo: miniature Tartarian bronze bell on the shoulder + iron collar
            Add(Chest, Bell ? Bell : Cone, FVector(-14, 14, 14), FRotator(-15, 0, 10), FVector(0.28f), MetalMat);
            Add(Head, Ring ? Ring : Cyl, FVector(0, 0, 13), FRotator::ZeroRotator, FVector(0.22f, 0.22f, 0.05f), MetalMat);
            break;

        case EFBHeroCrest::LanternHood:
            // Cinder: hooded brow cowl + brass lantern crest
            Add(Head, Cone, FVector(-4, 0, 15), FRotator(-28, 0, 0), FVector(0.22f, 0.22f, 0.26f), CoatMat);
            Add(Chest, Cyl, FVector(-14, 0, 6), FRotator::ZeroRotator, FVector(0.11f, 0.11f, 0.18f), MetalMat);
            break;

        case EFBHeroCrest::WolfEars:
            // Bramble (Timber Wolf): tall pointed wolf ears + snout guard
            Add(Head, Cone, FVector(2, -8, 16), FRotator(10, 0, -14), FVector(0.09f, 0.09f, 0.22f), CoatMat);
            Add(Head, Cone, FVector(2,  8, 16), FRotator(10, 0,  14), FVector(0.09f, 0.09f, 0.22f), CoatMat);
            Add(Head, Cone, FVector(13, 0, -1), FRotator(-80, 0, 0), FVector(0.10f, 0.10f, 0.16f), TrimMat);
            break;

        case EFBHeroCrest::LionMane:
            // Aurelia (Golden Lion): radiant radial brass mane + rounded lion ears
            for (int32 k = 0; k < 8; ++k)
            {
                const float Ang = k * 45.f;
                const float Rad = FMath::DegreesToRadians(Ang);
                Add(Head, Cone, FVector(-2, FMath::Sin(Rad) * 12.f, 4.f + FMath::Cos(Rad) * 12.f),
                    FRotator(-10, 0, Ang), FVector(0.09f, 0.09f, 0.18f), MetalMat);
            }
            Add(Head, Sphere, FVector(2, -9, 13), FRotator::ZeroRotator, FVector(0.08f), CoatMat);
            Add(Head, Sphere, FVector(2,  9, 13), FRotator::ZeroRotator, FVector(0.08f), CoatMat);
            break;

        case EFBHeroCrest::OwlTufts:
            // Vesper (Barn Owl): swept owl ear-tufts + twin gilded owl lenses + beak
            Add(Head, Cone, FVector(3, -10, 15), FRotator(-15, 0, -35), FVector(0.07f, 0.07f, 0.22f), TrimMat);
            Add(Head, Cone, FVector(3,  10, 15), FRotator(-15, 0,  35), FVector(0.07f, 0.07f, 0.22f), TrimMat);
            Add(Head, Cyl,  FVector(12, -5.5f, 3), FRotator(90, 0, 0), FVector(0.095f, 0.095f, 0.03f), MetalMat);
            Add(Head, Cyl,  FVector(12,  5.5f, 3), FRotator(90, 0, 0), FVector(0.095f, 0.095f, 0.03f), MetalMat);
            Add(Head, Cone, FVector(14, 0, -1), FRotator(-110, 0, 0), FVector(0.06f, 0.06f, 0.10f), MetalMat);
            break;

        case EFBHeroCrest::BearHood:
            // Kodiak (Iron Bear): rounded bear ears + heavy riveted iron shoulder pauldrons
            Add(Head, Sphere, FVector(1, -9, 14), FRotator::ZeroRotator, FVector(0.10f), CoatMat);
            Add(Head, Sphere, FVector(1,  9, 14), FRotator::ZeroRotator, FVector(0.10f), CoatMat);
            Add(Chest, Sphere, FVector(0, -20, 12), FRotator::ZeroRotator, FVector(0.24f, 0.20f, 0.18f), DarkMat);
            Add(Chest, Sphere, FVector(0,  20, 12), FRotator::ZeroRotator, FVector(0.24f, 0.20f, 0.18f), DarkMat);
            break;

        case EFBHeroCrest::FoxEars:
            // Russet (Red Fox): extra-tall pointed fox ears with cream tips
            Add(Head, Cone, FVector(3, -8, 17), FRotator(8, 0, -18), FVector(0.085f, 0.085f, 0.28f), CoatMat);
            Add(Head, Cone, FVector(3,  8, 17), FRotator(8, 0,  18), FVector(0.085f, 0.085f, 0.28f), CoatMat);
            Add(Head, Cone, FVector(13, 0, -2), FRotator(-85, 0, 0), FVector(0.08f, 0.08f, 0.18f), TrimMat);
            break;

        case EFBHeroCrest::RavenCowl:
            // Corvus (Bell Tower Raven): long bronze raven beak + dark swept feather wings
            Add(Head, Cone, FVector(16, 0, 0), FRotator(-95, 0, 0), FVector(0.075f, 0.075f, 0.26f), MetalMat);
            Add(Chest, Wing ? Wing : Cone, FVector(-14, -9, 6), FRotator(10, -150, 8), FVector(0.50f), DarkMat);
            Add(Chest, Wing ? Wing : Cone, FVector(-14,  9, 6), FRotator(10,  150, -8), FVector(0.50f), DarkMat);
            break;

        case EFBHeroCrest::StagAntlers:
            // Sylvan (Great Stag): towering branching brass-tipped stag antlers!
            for (float Side : { -1.f, 1.f })
            {
                Add(Head, Cyl, FVector(0, Side * 11, 20), FRotator(-10, 0, Side * 28), FVector(0.045f, 0.045f, 0.34f), MetalMat);
                Add(Head, Cyl, FVector(3, Side * 19, 32), FRotator(12,  0, Side * 44), FVector(0.035f, 0.035f, 0.24f), MetalMat);
                Add(Head, Cyl, FVector(-3, Side * 16, 30), FRotator(-24, 0, Side * 12), FVector(0.032f, 0.032f, 0.22f), TrimMat);
            }
            break;

        case EFBHeroCrest::DragonHorns:
            // Drake (Ember Wyrmling): swept-back dragon horns + dorsal fin ridge
            Add(Head, Cone, FVector(-6, -8, 17), FRotator(-42, 0, -18), FVector(0.08f, 0.08f, 0.34f), MetalMat);
            Add(Head, Cone, FVector(-6,  8, 17), FRotator(-42, 0,  18), FVector(0.08f, 0.08f, 0.34f), MetalMat);
            Add(Chest, Shard ? Shard : Cone, FVector(-15, 0, 10), FRotator(-35, 0, 0), FVector(0.12f, 0.06f, 0.28f), TrimMat);
            break;

        case EFBHeroCrest::FireHelmet:
            // Captain Vane: iconic 1890s high-comb brass fire-brigade helmet!
            Add(Head, Sphere, FVector(0, 0, 10), FRotator::ZeroRotator, FVector(0.26f, 0.24f, 0.18f), MetalMat);
            Add(Head, Cyl,    FVector(-2, 0, 6), FRotator(-8, 0, 0),    FVector(0.34f, 0.30f, 0.025f), DarkMat);
            Add(Head, Cube,   FVector(0, 0, 17), FRotator::ZeroRotator, FVector(0.24f, 0.04f, 0.12f), MetalMat);
            break;

        case EFBHeroCrest::CoilPack:
            // Ada Spark: brass goggles + twin copper Tesla coil backpack
            Add(Head, Cyl, FVector(12, -5.5f, 3), FRotator(90, 0, 0), FVector(0.08f, 0.08f, 0.04f), MetalMat);
            Add(Head, Cyl, FVector(12,  5.5f, 3), FRotator(90, 0, 0), FVector(0.08f, 0.08f, 0.04f), MetalMat);
            Add(Chest, Cyl, FVector(-16, -7, 4), FRotator::ZeroRotator, FVector(0.10f, 0.10f, 0.32f), TrimMat);
            Add(Chest, Cyl, FVector(-16,  7, 4), FRotator::ZeroRotator, FVector(0.10f, 0.10f, 0.32f), TrimMat);
            Add(Chest, Sphere, FVector(-16, -7, 21), FRotator::ZeroRotator, FVector(0.11f), MetalMat);
            Add(Chest, Sphere, FVector(-16,  7, 21), FRotator::ZeroRotator, FVector(0.11f), MetalMat);
            break;

        case EFBHeroCrest::CavalryHat:
            // Silas Reed: wide-brimmed 1880s frontier cavalry hat
            Add(Head, Cyl, FVector(0, 0, 10), FRotator(-4, 0, 0), FVector(0.42f, 0.38f, 0.02f), CoatMat);
            Add(Head, Cyl, FVector(0, 0, 16), FRotator(-4, 0, 0), FVector(0.21f, 0.20f, 0.13f), CoatMat);
            Add(Head, Cyl, FVector(0, 0, 12), FRotator(-4, 0, 0), FVector(0.22f, 0.21f, 0.03f), MetalMat);
            break;

        case EFBHeroCrest::PlumeCap:
            // Mara Chime: plum velvet beret cap with tall sweeping gold feather plume
            Add(Head, Sphere, FVector(-1, 2, 11), FRotator(0, 0, 12), FVector(0.28f, 0.26f, 0.10f), CoatMat);
            Add(Head, Shard ? Shard : Cone, FVector(-4, 11, 18), FRotator(-24, 15, 22), FVector(0.09f, 0.06f, 0.30f), MetalMat);
            break;

        case EFBHeroCrest::KnightHelm:
            // Warden Sol: crested Tartarian knight helm + vertical brass visor bar
            Add(Head, Cyl,  FVector(0, 0, 9), FRotator::ZeroRotator, FVector(0.24f, 0.24f, 0.24f), CoatMat);
            Add(Head, Cube, FVector(12, 0, 4), FRotator::ZeroRotator, FVector(0.04f, 0.04f, 0.18f), MetalMat);
            Add(Head, Cube, FVector(-1, 0, 21), FRotator::ZeroRotator, FVector(0.26f, 0.04f, 0.11f), MetalMat);
            break;

        case EFBHeroCrest::ClockworkHalo:
            // Clockwork: brass gear-ring halo behind the head + copper monocle lens
            Add(Head, Ring ? Ring : Cyl, FVector(-10, 0, 14), FRotator(90, 0, 0), FVector(0.28f, 0.28f, 0.04f), MetalMat);
            Add(Head, Cyl, FVector(12, 5.5f, 3), FRotator(90, 0, 0), FVector(0.095f, 0.095f, 0.04f), MetalMat);
            break;

        case EFBHeroCrest::AstrolabeCrown:
            // Solaris: crossed gilded sun-dial astrolabe rings crowning the head
            Add(Head, Ring ? Ring : Cyl, FVector(0, 0, 15), FRotator(12, 0, 0), FVector(0.26f, 0.26f, 0.03f), MetalMat);
            Add(Head, Ring ? Ring : Cyl, FVector(0, 0, 15), FRotator(75, 0, 20), FVector(0.26f, 0.26f, 0.03f), MetalMat);
            break;
        }
    }
}
