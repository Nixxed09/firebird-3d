// The Firebird's weapons, part 2: how they look in your hands and on a teammate's figure.
// Part 1, what they do, is FirebirdWeapons.cpp. The poses are numbers in FBWeapons.cpp.
#include "FirebirdCharacter.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBFx.h"
#include "FBWeaponModel.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

static constexpr float ViewFov = 72.f;              // degrees across, for the gun only
static const FVector GripAt(37.f, 15.5f, -22.5f);   // where the pivot starts; PoseWeapon moves it every frame
static const FVector MuzzleLocal(25.4f, 0.f, 6.2f);

// The sixgun is a period single-action revolver (docs/SETTING_BRIEF.md section 5), built from parts
// so the cylinder, the hammer and the six rounds can move. It is a stand-in until a modelled one
// replaces it. Everything else in the table brings a rigged model.
void AFirebirdCharacter::BuildViewModel()
{
    Camera->SetEnableFirstPersonScale(true);
    Camera->SetFirstPersonScale(.45f);
    // The gun keeps its own steady field of view. The world's is 100 degrees and zooms down the
    // sights, which stretched the weapon at the hip and ballooned it when aiming.
    Camera->SetEnableFirstPersonFieldOfView(true);
    Camera->SetFirstPersonFieldOfView(ViewFov);
    TArray<UStaticMeshComponent*> Parts;
    UMaterialInterface* Brass = FBArt::Surface(this,TEXT("M_FB_GoldEdge"),FLinearColor(.94f,.61f,.22f));
    UMaterialInterface* Frame = FBArt::Surface(this,TEXT("M_FB_Bronze"),FLinearColor(.44f,.22f,.085f));
    UMaterialInterface* Steel = FBArt::Surface(this,TEXT("M_FB_Obsidian"),FLinearColor(.075f,.13f,.19f));
    auto* Aether = FB::MakeGlow(this,FB::Aether,3.f);
    UMaterialInterface* Enamel = FBArt::Material(TEXT("M_FB_FeatherEnamel"));
    UMaterialInterface* Bore = FB::MakeSurface(this, FLinearColor(0.005f, 0.005f, 0.005f), 0.f, 0.9f, 0.f);
    ChamberLitMat = Aether;
    ChamberSpentMat = FB::MakeSurface(this, FLinearColor(0.01f, 0.01f, 0.01f), 0.f, 0.9f, 0.f);             // an empty chamber
    UStaticMesh* Cyl = FB::Cylinder();
    const FRotator AlongX(-90.f, 0.f, 0.f);   // engine cylinders stand on Z; lay them along the barrel
    auto Part = [&](USceneComponent* Parent, const TCHAR* Name, const FVector& Size, const FVector& At, UMaterialInterface* Mat, UStaticMesh* PartMesh = nullptr, const FRotator& Rot = FRotator::ZeroRotator)
    {
        UStaticMeshComponent* C = FB::AddPart(this, Parent, Name, Size, At, Mat, PartMesh);
        C->SetRelativeRotation(Rot);
        Parts.Add(C);
        return C;
    };

    GunPivot = NewObject<USceneComponent>(this, TEXT("GunPivot"));
    GunPivot->SetupAttachment(ViewRig);
    GunPivot->SetRelativeLocation(GripAt);
    GunPivot->RegisterComponent();
    // every weapon hangs its model on the same pivot; this one is the sixgun's
    USceneComponent* Sixgun = NewObject<USceneComponent>(this, TEXT("SixgunRoot"));
    Sixgun->SetupAttachment(GunPivot);
    Sixgun->RegisterComponent();
    ViewRoots.Add(uint8(EFBWeapon::Sixgun), Sixgun);

    // frame and barrel (x forward from the grip, z up)
    GunBody = Part(Sixgun, TEXT("RevolverFrame"), FVector(10.5f, 2.4f, 4.f), FVector(5.3f, 0.f, 3.1f), Frame);
    Part(Sixgun, TEXT("RevolverTopStrap"), FVector(8.6f, 1.9f, 0.8f), FVector(5.2f, 0.f, 5.6f), Frame);
    Part(Sixgun, TEXT("RevolverBarrel"), FVector(2.f, 2.f, 14.4f), FVector(17.6f, 0.f, 6.2f), Steel, Cyl, AlongX);
    Part(Sixgun, TEXT("RevolverRodHousing"), FVector(1.2f, 1.2f, 8.5f), FVector(15.f, 0.f, 4.7f), Steel, Cyl, AlongX);
    Part(Sixgun, TEXT("RevolverRodHead"), FVector(1.5f, 1.5f, 0.7f), FVector(19.3f, 0.f, 4.7f), Steel, Cyl, AlongX);
    Part(Sixgun, TEXT("RevolverBore"), FVector(1.f, 1.f, 0.2f), FVector(24.85f, 0.f, 6.2f), Bore, Cyl, AlongX);
    Part(Sixgun, TEXT("RevolverSight"), FVector(1.2f, 0.35f, 1.1f), FVector(23.f, 0.f, 8.1f), Steel);
    Part(Sixgun, TEXT("RevolverRearSight"), FVector(0.8f, 1.6f, 0.6f), FVector(1.6f, 0.f, 6.2f), Frame);
    Part(Sixgun, TEXT("RevolverBasePin"), FVector(0.6f, 0.6f, 1.2f), FVector(11.2f, 0.f, 4.4f), Steel, Cyl, AlongX);

    // the cylinder: six rounds around the axis, turning one place per shot
    DrumPivot = NewObject<USceneComponent>(this, TEXT("DrumPivot"));
    DrumPivot->SetupAttachment(Sixgun);
    DrumPivot->SetRelativeLocation(FVector(6.f, 0.f, 4.4f));
    DrumPivot->RegisterComponent();
    // Gilded cuffs and luminous enamel echo the waystone, visible even in the darker aisles.
    Part(Sixgun,TEXT("SunCuff"),FVector(2.38,2.38,1.1),FVector(21,0,6.2),Brass,Cyl,AlongX);
    Part(Sixgun,TEXT("SunInlay"),FVector(2.4,2.4,.35),FVector(21,0,6.2),Aether,Cyl,AlongX);
    Part(DrumPivot,TEXT("Crown"),FVector(5.25,5.25,.68),FVector(-2.1,0,0),Brass,Cyl,AlongX);
    Part(DrumPivot,TEXT("CrownLight"),FVector(5.29,5.29,.22),FVector(-2.1,0,0),Aether,Cyl,AlongX);
    Part(Sixgun,TEXT("Crest"),FVector(.5,1.4,1.4),FVector(-.05,0,3.4),Aether,nullptr,FRotator(0,0,45));
    // Paired obsidian feathers with gold tips frame the aether crest.
    for (int Side : {-1,1})
    {
        for (int Row=0; Row<3; ++Row)
        {
            const FVector Edge(-.18,Side*(1.05+.22*Row),3.7-.63*Row);
            const FRotator Tilt(0,0,-Side*32.f);
            Part(Sixgun,*FString::Printf(TEXT("Feather%d_%d"),Side,Row),FVector(.46,1.4,.42),Edge,Steel,nullptr,Tilt);
            Part(Sixgun,*FString::Printf(TEXT("Filigree%d_%d"),Side,Row),FVector(.48,.48,.44),Edge+FVector(0,Side*.62,.4),Brass,nullptr,Tilt);
        }
    }
    for (int Row=0; Row<3; ++Row)
        CrestLights.Add(Part(Sixgun,*FString::Printf(TEXT("Rune%d"),Row),FVector(.22,.48,.48),
            FVector(-.4,0,2.05-.85*Row),Aether,nullptr,FRotator(0,0,45)));
    if (auto* BellMesh = FBArt::Mesh(TEXT("SM_FB_Bell")))
    {
        const float Height = FMath::Max(1.f,2.f*float(BellMesh->GetBounds().BoxExtent.Z));
        HandBell = Part(ViewRig,TEXT("DawnBell"),FVector(1400.f/Height),FVector(34,-18,-18),Enamel,BellMesh);
        HandBell->SetVisibility(false);
    }
    Part(DrumPivot, TEXT("RevolverCylinder"), FVector(5.f, 5.f, 5.4f), FVector::ZeroVector, Enamel, Cyl, AlongX);
    Chambers.Reset();
    for (int32 i = 0; i < 6; ++i)
    {
        const float Ang = FMath::DegreesToRadians(60.f * i + 30.f);
        const FVector Ring(0.f, FMath::Cos(Ang), FMath::Sin(Ang));
        // the flute between chambers, and the round's nose showing at the cylinder's front face
        Part(DrumPivot, *FString::Printf(TEXT("RevolverFlute%d"), i), FVector(0.9f, 0.9f, 4.f), FVector(0.f, 0.f, 0.f) + FRotator(0.f, 0.f, 30.f).RotateVector(Ring) * 2.45f, Bore, Cyl, AlongX);
        Chambers.Add(Part(DrumPivot, *FString::Printf(TEXT("RevolverRound%d"), i), FVector(1.05f, 1.05f, 0.5f), FVector(2.62f, 0.f, 0.f) + Ring * 1.55f, ChamberLitMat, Cyl, AlongX));
    }

    // hammer (cocks back on its pin), trigger and guard
    HammerPivot = NewObject<USceneComponent>(this, TEXT("HammerPivot"));
    HammerPivot->SetupAttachment(Sixgun);
    HammerPivot->SetRelativeLocation(FVector(0.2f, 0.f, 4.6f));
    HammerPivot->RegisterComponent();
    Part(HammerPivot, TEXT("RevolverHammer"), FVector(1.2f, 1.1f, 2.0f), FVector(-0.3f, 0.f, 0.9f), Steel);
    Part(HammerPivot, TEXT("RevolverHammerSpur"), FVector(2.f, 1.3f, 0.7f), FVector(-1.3f, 0.f, 1.6f), Steel);
    Part(Sixgun, TEXT("RevolverTrigger"), FVector(0.6f, 0.5f, 2.4f), FVector(4.2f, 0.f, -0.2f), Steel, nullptr, FRotator(-20.f, 0.f, 0.f));
    Part(Sixgun, TEXT("RevolverGuardFront"), FVector(0.6f, 0.8f, 3.2f), FVector(7.4f, 0.f, -0.2f), Brass, nullptr, FRotator(-15.f, 0.f, 0.f));
    Part(Sixgun, TEXT("RevolverGuardBottom"), FVector(5.4f, 0.8f, 0.6f), FVector(4.8f, 0.f, -1.7f), Brass);

    // the walnut grip, swept back like a plough handle, with brass backstrap and butt
    Part(Sixgun, TEXT("RevolverGrip"), FVector(3.2f, 2.8f, 9.f), FVector(-1.6f, 0.f, -2.4f), Enamel, nullptr, FRotator(-22.f, 0.f, 0.f));
    Part(Sixgun, TEXT("RevolverGripCap"), FVector(3.6f, 3.f, 0.9f), FVector(-3.4f, 0.f, -6.6f), Brass, nullptr, FRotator(-22.f, 0.f, 0.f));
    Part(Sixgun, TEXT("RevolverBackstrap"), FVector(0.7f, 1.6f, 7.f), FVector(-3.1f, 0.f, -1.8f), Brass, nullptr, FRotator(-22.f, 0.f, 0.f));

    MuzzlePoint = NewObject<USceneComponent>(this, TEXT("MuzzlePoint"));
    MuzzlePoint->SetupAttachment(GunPivot);
    MuzzlePoint->SetRelativeLocation(MuzzleLocal);
    MuzzlePoint->RegisterComponent();
    MuzzleLight->AttachToComponent(MuzzlePoint, FAttachmentTransformRules::KeepRelativeTransform);
    MuzzleLight->SetRelativeLocation(FVector(3.f, 0.f, 0.f));

    // A closed gauntlet wraps the grip and moves with the gun.
    Parts.Add(FBArt::Attach(this, Sixgun, TEXT("SM_FB_EmberGauntlet"), FVector(-1.5f, 0.6f, -4.5f), FRotator(-70, -90, 0), FVector(.6f)));
    Fist = FBArt::Attach(this, ViewRig, TEXT("SM_FB_EmberGauntlet"), FVector(22, -18, -22), FRotator(0, -90, 0), FVector(1.2f)); Parts.Add(Fist);
    Fist->SetVisibility(false);
    InHandSlot = -1;   // TickWeapon loads it and brings it up
    TArray<UPrimitiveComponent*> Irons;
    BuildSights(uint8(EFBWeapon::Sixgun), Sixgun, Irons);
    for (UPrimitiveComponent* C : Irons) Parts.Add(Cast<UStaticMeshComponent>(C));
    for (UStaticMeshComponent* C : Parts)
    {
        C->SetCastShadow(false);
        C->SetOnlyOwnerSee(true);
        C->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    }
    // a soft warm fill on the weapon, so it never reads as a black block in shadow
    UPointLightComponent* Fill = NewObject<UPointLightComponent>(this, TEXT("ViewFill"));
    ViewFill = Fill;
    Fill->SetupAttachment(ViewRig);
    Fill->SetRelativeLocation(FVector(25.f, 0.f, 5.f));
    Fill->SetIntensityUnits(ELightUnits::Candelas);
    Fill->SetIntensity(0.28f);
    ViewFillFull = 0.28f;
    Fill->SetAttenuationRadius(90.f);
    Fill->SetLightColor(FLinearColor(1.f, 0.75f, 0.5f));
    Fill->SetCastShadows(false);
    Fill->RegisterComponent();
}

// The iron sights a weapon's numbers ask for: a leaf behind, folded flat until you aim, and a lit post in front.
void AFirebirdCharacter::BuildSights(uint8 Kind, USceneComponent* Root, TArray<UPrimitiveComponent*>& Out)
{
    const FFBWeaponDef& D = FBWeapons::Get(Kind);
    UMaterialInterface* Dark = FB::MakeSurface(this, FLinearColor(.02f, .018f, .016f), 0.f, .6f, .6f);
    int32 N = 0;
    auto Bit = [&](USceneComponent* To, const FVector& Size, const FVector& At, float Roll, UMaterialInterface* Mat, UStaticMesh* Shape = nullptr)
    {
        UStaticMeshComponent* C = FB::AddPart(this, To, *FString::Printf(TEXT("Sight%d_%d"), Kind, N++), Size, At, Mat, Shape);
        C->SetRelativeRotation(FRotator(0, 0, Roll));
        Out.Add(C);
    };
    if (D.SightPost > 0.f)
    {
        USceneComponent* Front = NewObject<USceneComponent>(this, *FString::Printf(TEXT("SightFront%d"), Kind));
        Front->SetupAttachment(Root);
        Front->RegisterComponent();
        SightFronts.Add(Kind, Front);
        Bit(Front, FVector(.6f, .2f, D.SightPost), D.Sight - FVector(0, 0, D.SightPost * .5f + .2f), 0, Dark);
        Bit(Front, FVector(.42f), D.Sight, 0, FB::MakeGlow(this, D.Glow, 2.2f), FB::Sphere());
    }
    if (D.SightRing == 0.f) return;
    const float Stem = 4.6f, R = FMath::Abs(D.SightRing);
    USceneComponent* Leaf = NewObject<USceneComponent>(this, *FString::Printf(TEXT("SightLeaf%d"), Kind));
    Leaf->SetupAttachment(Root);
    Leaf->SetRelativeLocation(D.SightRear - FVector(0, 0, Stem));
    Leaf->RegisterComponent();
    SightLeaves.Add(Kind, Leaf);
    if (D.SightRing > 0.f)
    {
        for (int32 k = 0; k < 20; ++k)
        {
            const float A = k * 18.f, Rad = FMath::DegreesToRadians(A);
            Bit(Leaf, FVector(.2f, R * .34f, .11f), FVector(0, FMath::Sin(Rad) * R, Stem + FMath::Cos(Rad) * R), A, Dark);
        }
        Bit(Leaf, FVector(.2f, .13f, Stem - R), FVector(0, 0, (Stem - R) * .5f), 0, Dark);
    }
    else
    {
        for (int32 Side : { -1, 1 }) Bit(Leaf, FVector(.25f, .3f, .8f), FVector(0, Side * (R + .15f), Stem - .4f), 0, Dark);
        Bit(Leaf, FVector(.25f, 2 * R + .6f, .3f), FVector(0, 0, Stem - .95f), 0, Dark);
        Bit(Leaf, FVector(.25f, .3f, Stem - 1.f), FVector(0, 0, (Stem - 1.f) * .5f), 0, Dark);
    }
}

FVector2D AFirebirdCharacter::SightError() const
{
    const FFBWeaponDef& D = Weapon();
    const FTransform Cam = Camera->GetComponentTransform(), Gun = GunPivot->GetComponentTransform();
    auto Off = [&](const FVector& P) { const FVector V = Cam.InverseTransformPosition(Gun.TransformPosition(P)); return float(FMath::RadiansToDegrees(FMath::Atan2(FVector2D(V.Y, V.Z).Size(), V.X))); };
    return FVector2D(Off(D.SightRear), Off(D.Sight));
}

// the model for a weapon in your own hands: built the first time you hold one
USceneComponent* AFirebirdCharacter::ViewWeapon(uint8 Kind)
{
    if (USceneComponent** Found = ViewRoots.Find(Kind)) return *Found;
    const FFBWeaponDef& D = FBWeapons::Get(Kind);
    FBWeaponModel::FParts Model = FBWeaponModel::Build(this, GunPivot, Kind, true);
    ViewRoots.Add(Kind, Model.Root);
    ViewRigs.Add(Kind, Model.Rig);
    // the gauntlets: one closed round the grip, one under the forend
    TArray<UPrimitiveComponent*> Mine;
    if (Model.Rig) Mine.Add(Model.Rig);
    Mine.Add(FBArt::Attach(this, Model.Root, TEXT("SM_FB_EmberGauntlet"), FVector(-2.5f, .6f, -5.5f), FRotator(-58, -90, 0), FVector(.52f)));
    if (!D.Support.IsZero())
    {
        UStaticMeshComponent* Hand = FBArt::Attach(this, Model.Root, TEXT("SM_FB_EmberGauntlet"), D.Support + FVector(-4.f, -1.f, -5.5f), FRotator(-24, -62, 0), FVector(.52f));
        Mine.Add(Hand);
        if (Hand && Hand->GetStaticMesh())
        {
            // a sleeve behind the cuff (the glove's knuckles are its +Y end), or you look into an empty glove
            const FBox Box = Hand->GetStaticMesh()->GetBoundingBox();
            const FVector Mid = Box.GetCenter(), Half = Box.GetExtent();
            const float Wide = FMath::Min(Half.X, Half.Z) * 1.25f, Long = 70.f;
            UStaticMeshComponent* Sleeve = FB::AddPart(this, Hand, TEXT("Sleeve"), FVector(Wide, Wide, Long),
                FVector(Mid.X, Box.Min.Y - Long * .5f + Half.Y * .35f, Mid.Z), FB::MakeSurface(this, FLinearColor(.055f, .03f, .02f), 0.f, .85f), FB::Cylinder());
            Sleeve->SetRelativeRotation(FRotator(0, 0, 90));
            Mine.Add(Sleeve);
        }
    }
    BuildSights(Kind, Model.Root, Mine);
    for (UPrimitiveComponent* C : Mine)
    {
        C->SetCastShadow(false);
        C->SetOnlyOwnerSee(true);
        C->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    }
    return Model.Root;
}

// Where the muzzle is DRAWN on this player's screen. First-person parts are pulled toward the eye
// (the scale) and drawn with their own field of view, so a world-space flash or streak has to start
// at the point in the world that lands on the same pixel.
FVector AFirebirdCharacter::DrawnMuzzle() const
{
    const FTransform Cam = Camera->GetComponentTransform();
    FVector At = MuzzlePoint ? Cam.InverseTransformPosition(MuzzlePoint->GetComponentLocation()) : FVector(60.f, 13.f, -12.f);
    const float Widen = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView * .5f)) / FMath::Tan(FMath::DegreesToRadians(ViewFov * .5f));
    At.Y *= Widen;
    At.Z *= Widen;
    return Cam.TransformPosition(At * Camera->FirstPersonScale);
}

// All on springs, so it settles with a little life instead of sliding back.
static void Spring(float& X, float& V, float Target, float Stiff, float Damp, float Dt)
{
    // semi-implicit, sub-stepped so a low frame rate never blows up
    const int32 Steps = FMath::Clamp(FMath::CeilToInt(Dt / (1.f / 240.f)), 1, 8);
    const float H = Dt / Steps;
    for (int32 i = 0; i < Steps; ++i) { V += (-(X - Target) * Stiff - V * Damp) * H; X += V * H; }
}


void AFirebirdCharacter::UpdateWeapon(float DeltaSeconds)
{
    if (!GunPivot) return;
    const uint8 Kind = WeaponKind();
    if (ShownView != Kind)
    {
        // built before it is shown, so the swap never shows an empty hand
        ViewWeapon(Kind);
        for (auto& Root : ViewRoots) Root.Value->SetVisibility(Root.Key == Kind, true);
        ShownView = Kind;
        MuzzlePoint->SetRelativeLocation(Weapon().Muzzle);
        ShownBlessings = Kind == 0 ? -1 : ShownBlessings;   // the crest lights come back as earned
        bScopeHidden = false;
    }
    // through a scope you see the scope, not the gun around it
    const bool bHide = Weapon().bScope && AimBlend > .82f;
    if (bHide != bScopeHidden)
    {
        bScopeHidden = bHide;
        ViewRoots[Kind]->SetVisibility(!bHide, true);
    }
    PoseWeapon(FMath::Min(DeltaSeconds, 0.05f));
}

void AFirebirdCharacter::PoseWeapon(float Dt)
{
    const FFBWeaponDef& D = Weapon();
    Spring(KickPitch, KickPitchV, 0.f, 260.f, 22.f, Dt);   // a touch under-damped: kicks, overshoots a hair, settles
    Spring(KickBack, KickBackV, 0.f, 320.f, 30.f, Dt);
    // sway: the gun lags the look a little (clamped), plus a lean into strafes
    const FVector2D LookNow = LookForView * (.01667 / FMath::Max(.005f, Dt));
    const FVector2D SwayTarget(FMath::Clamp(-LookNow.X * 0.9f, -5.f, 5.f), FMath::Clamp(-LookNow.Y * 0.9f, -4.f, 4.f));
    Spring(Sway.X, SwayV.X, SwayTarget.X * (1.f - 0.85f * AimBlend), 140.f, 18.f, Dt);
    Spring(Sway.Y, SwayV.Y, SwayTarget.Y * (1.f - 0.85f * AimBlend), 140.f, 18.f, Dt);
    const float Strafe = FVector::DotProduct(GetVelocity(), FRotationMatrix(GetControlRotation()).GetScaledAxis(EAxis::Y)) / RunSpeed;

    DrawT = FMath::Min(1.f, DrawT + Dt / FMath::Max(.2f, D.Equip));
    const float Draw = 1.f - FMath::Pow(1.f - DrawT, 3.f);
    HammerT = FMath::Min(1.f, HammerT + Dt / 0.11f);
    DrumAngle = FMath::FInterpTo(DrumAngle, DrumTarget, Dt, 30.f);
    const float Breathe = FMath::Sin(GetWorld()->GetTimeSeconds() * 1.6f) * 0.35f * (1.f - AimBlend);
    const float Dash = DashT > 0.f ? 1.f : 0.f;
    const float A = FMath::SmoothStep(0.f, 1.f, AimBlend);

    // loading: tip it in to where you can see the work, do the work, flick it back
    float Tip = 0.f, Work = 0.f;
    if (ReloadT > 0.f)
    {
        const float P = 1.f - ReloadT / LoadLength;
        Tip = P < 0.18f ? FMath::SmoothStep(0.f, 0.18f, P) : P < 0.84f ? 1.f : 1.f - FMath::SmoothStep(0.84f, 1.f, P);
        Work = FMath::Clamp((P - .12f) / .74f, 0.f, 1.f);
    }
    // between shots of a lever or bolt gun the muzzle dips and rolls with the hand that works it
    const float Cycle = CycleT >= 0.f ? FMath::Clamp(CycleT / (D.Interval * .94f), 0.f, 1.f) : 0.f;
    const float Working = FMath::Sin(Cycle * PI) * (1.f - .55f * A);

    const bool bSixgun = WeaponKind() == 0;
    // aimed: either posed by hand, or with the sight's own point brought onto the crosshair
    const bool bIrons = !D.SightRear.IsZero();
    const FVector Line = D.Sight - D.SightRear;
    const float AimPitch = bIrons ? FMath::RadiansToDegrees(FMath::Atan2(-Line.Z, Line.X)) : D.AimAt.IsZero() ? 0.f : 1.5f;
    const FVector Aimed = bIrons ? FVector(D.Relief, 0, 0) - FRotator(AimPitch, 0, 0).RotateVector(D.SightRear)
        : D.AimAt.IsZero() ? FVector(D.AimAhead, -D.Sight.Y, -D.Sight.Z) : D.AimAt;
    // the rear leaf flips up as the gun comes to the eye
    // and neither sight is there at the hip, where they would only be clutter
    if (USceneComponent** Leaf = SightLeaves.Find(WeaponKind()))
    {
        (*Leaf)->SetRelativeRotation(FRotator(86.f * (1.f - FMath::SmoothStep(.25f, .9f, AimBlend)), 0, 0));
        if ((*Leaf)->IsVisible() != AimBlend > .2f) (*Leaf)->SetVisibility(AimBlend > .2f, true);
    }
    if (USceneComponent** Front = SightFronts.Find(WeaponKind()))
        if ((*Front)->IsVisible() != AimBlend > .2f) (*Front)->SetVisibility(AimBlend > .2f, true);
    FVector At = FMath::Lerp(D.Hip, Aimed, A);
    At += FVector(-KickBack * 0.25f, Sway.X * 0.25f, Sway.Y * 0.2f + Breathe - (1.f - Draw) * 18.f - Dash * 3.f);
    FRotator Rot(AimPitch * A + KickPitch * (bSixgun ? .35f : FMath::Lerp(.3f, .12f, A)) + Sway.Y * 0.8f - (1.f - Draw) * 35.f - Dash * 8.f,
        Sway.X * 0.9f, -Strafe * 3.f * (1.f - AimBlend));
    if (bSixgun)
    {
        At += FVector(-2.f, -6.f, 3.f) * Tip;
        Rot += FRotator(18.f * Tip, -6.f * Tip, -55.f * Tip);
    }
    else
    {
        At += FVector(-1.f, -4.f, 2.5f) * Tip + FVector(-1.5f, 0.f, -1.2f) * Working;
        Rot += FRotator(13.f * Tip - 4.f * Working, -14.f * Tip, -24.f * Tip - 7.f * Working);
    }
    GunPivot->SetRelativeLocationAndRotation(At, Rot);
    // the fill light hangs where the gun rests; raised to the eye, brass would burn out white
    if (ViewFill) ViewFill->SetIntensity(ViewFillFull * FMath::Lerp(1.f, bSixgun ? .45f : .1f, FMath::Max(A, bSixgun ? 0.f : Tip)));

    if (bSixgun)
    {
        if (DrumPivot) DrumPivot->SetRelativeRotation(FRotator(0.f, 0.f, DrumAngle + Work * 900.f));
        if (HammerPivot) HammerPivot->SetRelativeRotation(FRotator(-30.f * FMath::SmoothStep(0.2f, 1.f, HammerT), 0.f, 0.f));
    }
    else if (USkeletalMeshComponent** Rig = ViewRigs.Find(WeaponKind()))
        // a lever or bolt gun with nothing of its own to open works its action to finish the reload
        FBWeaponModel::Pose(*Rig, D.bCycleShot ? (ReloadT > 0.f ? FMath::Clamp((Work - .55f) / .45f, 0.f, 1.f) : Cycle) : D.bCycleReload && ReloadT > 0.f ? Work : 0.f);
}

// ---- the gun in a figure's right hand (teammates see it) ----------------------------------------

void AFirebirdCharacter::BuildBodyGun()
{
    USkeletalMeshComponent* Visual = GetMesh();
    if (!Visual || !Visual->GetSkeletalMeshAsset() || Visual->GetBoneIndex(TEXT("hand_R")) == INDEX_NONE)
    {
        UE_LOG(LogFirebird, Error, TEXT("FB_BODY_GUN_MISSING no hand_R bone on the figure"));
        return;
    }
    BodyGun = NewObject<USceneComponent>(this, TEXT("BodyGun"));
    BodyGun->SetupAttachment(Visual, TEXT("hand_R"));
    BodyGun->SetUsingAbsoluteLocation(true);   // UpdateBodyGun places the grip in the fist
    BodyGun->SetUsingAbsoluteRotation(true);   // and aims it along the forearm
    BodyGun->SetUsingAbsoluteScale(true);      // the imported rig's bones carry a scale; without this the gun fills the room
    BodyGun->SetRelativeScale3D(FVector(1.6f));    // sized to the chunky gauntlet so it reads across the arena
    BodyGun->RegisterComponent();
    BodyMuzzle = NewObject<USceneComponent>(this, TEXT("BodyMuzzle"));
    BodyMuzzle->SetupAttachment(BodyGun);
    BodyMuzzle->RegisterComponent();
    // the figure moves and bends after this actor's own tick: place the gun again once the bones are
    // final, or it trails a frame behind the hand (a third of a metre at a dash)
    Visual->RegisterOnBoneTransformsFinalizedDelegate(FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this, &AFirebirdCharacter::UpdateBodyGun));
}

USceneComponent* AFirebirdCharacter::BodyWeapon(uint8 Kind)
{
    if (USceneComponent** Found = BodyRoots.Find(Kind)) return *Found;
    FBWeaponModel::FParts Model = FBWeaponModel::Build(this, BodyGun, Kind, false);
    TArray<USceneComponent*> All;
    Model.Root->GetChildrenComponents(true, All);
    for (USceneComponent* C : All)
        if (auto* Prim = Cast<UPrimitiveComponent>(C)) Prim->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
    // a long gun is already the right size beside a figure; the revolver needs the help
    if (Kind != 0) Model.Root->SetRelativeScale3D(FVector(.72f));
    BodyRoots.Add(Kind, Model.Root);
    return Model.Root;
}

void AFirebirdCharacter::UpdateBodyGun()
{
    if (!BodyGun) return;
    const uint8 Kind = Held[Slot].IsEmpty() ? 0 : Held[Slot].Kind;
    // put away while down; otherwise held, pointing the way the forearm points (low at rest, level when the Fire clip raises the arm)
    if (ShownBody != Kind || BodyGun->IsVisible() == bDead)
    {
        BodyWeapon(Kind);
        ShownBody = Kind;
        BodyGun->SetVisibility(!bDead);
        for (auto& Root : BodyRoots) Root.Value->SetVisibility(!bDead && Root.Key == Kind, true);
        BodyMuzzle->SetRelativeLocation(FBWeapons::Get(Kind).Muzzle * (Kind ? .72f : 1.f) + FVector(1, 0, 0));
    }
    const USkeletalMeshComponent* Visual = GetMesh();
    const FVector Hand = Visual->GetBoneLocation(TEXT("hand_R"));
    FVector Dir = Hand - Visual->GetBoneLocation(TEXT("forearm_R"));
    if (!Dir.Normalize()) Dir = GetActorForwardVector();
    // keep the sights up: the gun's top faces the figure's up, or its back when the arm hangs straight down
    FVector Up = GetActorUpVector();
    if (FMath::Abs(Dir | Up) > 0.95f) Up = -GetActorForwardVector() * FMath::Sign(Dir | GetActorUpVector());
    const FRotator Aim = FRotationMatrix::MakeFromXZ(Dir, Up).Rotator();
    // hand_R starts at the wrist and runs 16 cm into the gauntlet: the grip sits mid-fist, not at the wrist
    BodyGun->SetWorldLocationAndRotation(Hand + Dir * 8.f - Aim.RotateVector(FVector::UpVector) * 2.f, Aim);
}

void AFirebirdCharacter::SetChamberLit(int32 Index, bool bLit)
{
    if (!Chambers.IsValidIndex(Index) || !Chambers[Index]) return;
    Chambers[Index]->SetMaterial(0, bLit ? (UMaterialInterface*)ChamberLitMat : (UMaterialInterface*)ChamberSpentMat);
}
