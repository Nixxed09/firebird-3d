// The sixgun in your own hands: a single-action revolver whose parts really work
// (docs/SETTING_BRIEF.md section 5, tools/blender/packs/period_arms/sixgun.brief.md).
//
// A shot: the hammer falls, then your thumb brings it back, and that is what turns the cylinder one place.
// Loading: half cock, the gate opens, the rod pushes each fired case out to fall away, a cartridge goes into
// each empty chamber one by one, the gate shuts and the cylinder is spun home. Only the chambers you fired
// are emptied and filled, so topping up two rounds is quicker than loading six.
//
// Angles: a chamber's angle runs from the top of the cylinder towards the shooter's right, and the cylinder
// turns that way. The chamber that has just fired is at 60, the one before it at 120, and so on. The gate is at 72.
#include "FirebirdCharacter.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBWeaponModel.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
    // where each part's hinge is, in cm (engine/Saved/PackForge/period_arms/sixgun/parts/parts.json)
    const FVector SixgunCylinderAt(5.0456f, 0.f, 3.3349f), SixgunHammerAt(1.0536f, 0.f, .9498f), SixgunTriggerAt(2.7009f, 0.f, -.4452f),
        SixgunGateAt(2.226f, 1.28f, 2.4349f), SixgunRodAt(8.7853f, 1.2459f, 3.7397f);
    constexpr float ChamberRing = 1.31f;            // from the cylinder's axis to a chamber's
    constexpr float ChamberBack = -1.8698f;  // the cylinder's back face, from its middle
    constexpr float GateAngle = 72.f;
    constexpr float FullCock = 42.f, HalfCock = 17.f;
    constexpr float HammerFall = .18f;             // the share of HammerT the hammer lies fallen before the thumb takes it

    UStaticMesh* SixgunPart(const TCHAR* Part)
    {
        return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Firebird/Packs/PeriodArms/Sixgun/SM_sixgun_%s.SM_sixgun_%s"), Part, Part));
    }

    FVector OnChamberRing(float Degrees, float X)
    {
        const float A = FMath::DegreesToRadians(Degrees);
        return FVector(X, FMath::Sin(A) * ChamberRing, FMath::Cos(A) * ChamberRing);
    }

    // The work of a reload laid out over its length: Out cases to push out, In cartridges to push in.
    struct FLoadPlan
    {
        int32 Out = 6, In = 6;
        float Open = .30f, Spin = .10f, Eject = .115f, Load = .14f, Close = .36f;   // seconds at the normal pace
        float First() const { return 360.f - 60.f * (Out - 1); }                    // brings the oldest case to the gate
        float Length() const { return Open + Spin + Out * Eject + Spin + In * Load + Close; }
    };

    struct FLoadPose
    {
        float Tip = 0.f, Up = 0.f, Gate = 0.f, Rod = 0.f, Roll = 0.f, Hammer = HalfCock;
        float Slide = 0.f;       // the cartridge going in: 0 outside, 1 home
        int32 Ejected = 0;       // cases pushed out so far
        int32 Started = 0;       // cartridges at the gate or in
        int32 Loaded = 0;        // cartridges home
    };

    float LoadEase(float A, float B, float X) { return FMath::SmoothStep(A, B, X); }

    FLoadPose PoseAt(const FLoadPlan& Plan, float Share)
    {
        FLoadPose P;
        float T = FMath::Clamp(Share, 0.f, 1.f) * Plan.Length();
        const float Total = Plan.Length(), S = Plan.First();
        P.Tip = LoadEase(0.f, .22f, T) * (1.f - LoadEase(Total - .24f, Total, T));
        const float EjectFrom = Plan.Open + Plan.Spin, EjectTo = EjectFrom + Plan.Out * Plan.Eject;
        const float LoadFrom = EjectTo + Plan.Spin, LoadTo = LoadFrom + Plan.In * Plan.Load;
        P.Up = LoadEase(.08f, Plan.Open, T) * (1.f - LoadEase(EjectTo - .02f, LoadFrom + .06f, T));
        P.Gate = LoadEase(.14f, Plan.Open, T) * (1.f - LoadEase(LoadTo, LoadTo + .10f, T));
        const float Half = GateAngle - 60.f;
        P.Roll = Half * LoadEase(.06f, .2f, T) + S * LoadEase(Plan.Open - .04f, EjectFrom, T);
        if (T >= EjectFrom)
        {
            const float K = FMath::Min((T - EjectFrom) / Plan.Eject, float(Plan.Out));
            const int32 N = FMath::Min(int32(K), Plan.Out - 1);
            const float U = K - N;
            P.Roll += 60.f * (N - (N ? 1.f - LoadEase(0.f, .36f, U) : 0.f));
            P.Rod = T < EjectTo ? FMath::Sin(PI * FMath::Clamp((U - .3f) / .7f, 0.f, 1.f)) : 0.f;
            P.Ejected = N + (U >= .62f ? 1 : 0);
        }
        if (T >= EjectTo)
        {
            P.Roll += S * LoadEase(EjectTo, LoadFrom, T);
            if (T >= LoadFrom && Plan.In > 0)
            {
                const float K = FMath::Min((T - LoadFrom) / Plan.Load, float(Plan.In));
                const int32 N = FMath::Min(int32(K), Plan.In - 1);
                const float U = K - N;
                P.Roll += 60.f * (N - (N ? 1.f - LoadEase(0.f, .32f, U) : 0.f));
                P.Started = N + (U >= .2f ? 1 : 0);
                P.Slide = LoadEase(.2f, .86f, U);
                P.Loaded = N + (U >= .86f ? 1 : 0);
            }
        }
        if (T > LoadTo)
        {
            // shut the gate and spin it home, slowing down, to land exactly a chamber in line with the barrel
            const float U = FMath::Clamp((T - LoadTo) / Plan.Close, 0.f, 1.f), From = P.Roll;
            P.Roll = FMath::Lerp(From, 1080.f, 1.f - FMath::Pow(1.f - U, 2.6f));
            P.Hammer = FMath::Lerp(HalfCock, FullCock, LoadEase(.72f, 1.f, U));
        }
        P.Hammer = FMath::Lerp(FullCock, P.Hammer, LoadEase(0.f, .12f, T));
        return P;
    }
}

// ---- building it -------------------------------------------------------------------------------

void FBWeaponModel::BuildSixgun(AActor* Owner, USceneComponent* Root, FSixgun& Out)
{
    auto Part = [&](USceneComponent* To, const TCHAR* Name, const FVector& At)
    {
        UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
        C->SetStaticMesh(SixgunPart(Name));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetupAttachment(To);
        C->SetRelativeLocation(At);
        C->RegisterComponent();
        Out.All.Add(C);
        return C;
    };
    Out.Body = Part(Root, TEXT("body"), FVector::ZeroVector);
    if (!Out.Body->GetStaticMesh()) UE_LOG(LogFirebird, Error, TEXT("FB_SIXGUN_MISSING run tools/editor/import_sixgun.py"));
    Out.Cylinder = Part(Root, TEXT("cylinder"), SixgunCylinderAt);
    Out.Hammer = Part(Root, TEXT("hammer"), SixgunHammerAt);
    Out.Trigger = Part(Root, TEXT("trigger"), SixgunTriggerAt);
    Out.Gate = Part(Root, TEXT("gate"), SixgunGateAt);
    Out.Rod = Part(Root, TEXT("rod"), SixgunRodAt);
    Out.Hammer->SetRelativeRotation(FRotator(FullCock, 0, 0));
}

void AFirebirdCharacter::BuildSixgunView(USceneComponent* Root, TArray<UStaticMeshComponent*>& Parts)
{
    FBWeaponModel::FSixgun Gun;
    FBWeaponModel::BuildSixgun(this, Root, Gun);
    GunBody = Gun.Body; GunCylinder = Gun.Cylinder; GunHammer = Gun.Hammer; GunTrigger = Gun.Trigger; GunGate = Gun.Gate; GunRod = Gun.Rod;
    Parts.Append(Gun.All);
    RoundMesh = SixgunPart(TEXT("round"));
    CaseMesh = SixgunPart(TEXT("case"));
    auto Brass = [&](USceneComponent* To, UStaticMesh* Shape)
    {
        UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
        C->SetStaticMesh(Shape);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetupAttachment(To);
        C->RegisterComponent();
        Parts.Add(C);
        return C;
    };
    Chambers.Reset();
    for (int32 i = 0; i < 6; ++i)
    {
        Chambers.Add(Brass(GunCylinder, RoundMesh));
        Chambers[i]->SetRelativeLocation(OnChamberRing(60.f * i, ChamberBack));
    }
    // fired cases that have left the gun; they fall through your view and are used again
    LooseCases.Reset();
    Loose.Reset();
    for (int32 i = 0; i < 6; ++i)
    {
        LooseCases.Add(Brass(ViewRig, CaseMesh));
        LooseCases[i]->SetVisibility(false);
        Loose.Add(FFBLooseCase());
    }
    SyncChambers(EFBChamber::Spent);
}

// ---- what is in each chamber -------------------------------------------------------------------

int32 AFirebirdCharacter::ChamberAt(float Degrees) const
{
    // which chamber stands at this angle once the cylinder has come to rest
    const int32 I = FMath::RoundToInt((Degrees - DrumTarget) / 60.f) % 6;
    return I < 0 ? I + 6 : I;
}

void AFirebirdCharacter::SetChamber(int32 Index, EFBChamber What)
{
    if (!Chambers.IsValidIndex(Index) || !Chambers[Index]) return;
    Chambers[Index]->SetStaticMesh(What == EFBChamber::Spent ? CaseMesh : RoundMesh);
    Chambers[Index]->SetVisibility(What != EFBChamber::Empty && ShownView == 0);
    ChamberHas[Index] = What;
}

// Live rounds from the top backwards; Rest is what the others hold.
void AFirebirdCharacter::SyncChambers(EFBChamber Rest)
{
    const int32 Live = FMath::Clamp(Drum, 0, 6);
    for (int32 k = 0; k < 6; ++k) SetChamber(ChamberAt(-60.f * k), k < Live ? EFBChamber::Live : Rest);
    for (int32 i = 0; i < Chambers.Num(); ++i) Chambers[i]->SetRelativeLocation(OnChamberRing(60.f * i, ChamberBack));
    DrumFrom = DrumTarget;
}

void AFirebirdCharacter::SixgunShot()
{
    if (Chambers.Num()) SetChamber(ChamberAt(0.f), Drum >= 6 ? EFBChamber::Live : EFBChamber::Spent);
    DrumFrom = DrumTarget;
    DrumTarget += 60.f;
    HammerT = 0.f;
}

// ---- loading -----------------------------------------------------------------------------------

float AFirebirdCharacter::PlanSixgunLoad()
{
    const int32 Live = FMath::Clamp(Drum, 0, 6), Want = FMath::Clamp(Sparks / Weapon().SparkCost, 0, 6);
    LoadOut = FMath::Max(1, 6 - Live);
    LoadIn = FMath::Clamp(Want - Live, 0, LoadOut);
    LoadDone = LoadEjected = 0;
    HammerT = 1.f;
    const FLoadPlan Full, Mine{ LoadOut, LoadIn };
    return LoadDuration() * Mine.Length() / Full.Length();
}

// The sounds, and the cases leaving and cartridges arriving, each once.
void AFirebirdCharacter::TickSixgunLoad()
{
    const FLoadPose P = PoseAt(FLoadPlan{ LoadOut, LoadIn }, 1.f - ReloadT / LoadLength);
    for (; LoadEjected < P.Ejected; ++LoadEjected)
    {
        const int32 C = ChamberAt(60.f * (LoadOut - LoadEjected));
        if (Chambers.IsValidIndex(C) && ChamberHas[C] == EFBChamber::Spent) DropCase();
        SetChamber(C, EFBChamber::Empty);
        FB::Sound(this, TEXT("caster_chamber"), GetActorLocation(), .3f, 1.35f + .03f * LoadEjected);
    }
    for (; LoadDone < P.Loaded; ++LoadDone)
        FB::Sound(this, TEXT("caster_chamber"), GetActorLocation(), .45f, 1.f + .03f * LoadDone);
    for (int32 k = 0; k < P.Started; ++k)
    {
        const int32 C = ChamberAt(60.f * (LoadOut - k));
        if (!Chambers.IsValidIndex(C)) continue;
        if (ChamberHas[C] != EFBChamber::Live) SetChamber(C, EFBChamber::Live);
        const float In = k < P.Started - 1 ? 1.f : P.Slide;
        Chambers[C]->SetRelativeLocation(OnChamberRing(60.f * C, ChamberBack - 4.2f * (1.f - In)));
    }
}

void AFirebirdCharacter::DropCase()
{
    if (!LooseCases.Num() || ShownView != 0) return;
    const int32 I = NextCase++ % LooseCases.Num();
    const FTransform Gun = GunBody->GetComponentTransform(), View = ViewRig->GetComponentTransform();
    auto ToView = [&](const FVector& V) { return View.InverseTransformVectorNoScale(Gun.TransformVectorNoScale(V)); };
    const FVector From = SixgunCylinderAt + OnChamberRing(GateAngle, ChamberBack - 2.6f);
    Loose[I].At = View.InverseTransformPosition(Gun.TransformPosition(From));
    Loose[I].Speed = ToView(FVector(-85.f, 34.f + 8.f * (I % 3), 12.f + 7.f * (I % 2)));
    Loose[I].Turn = (View.GetRotation().Inverse() * Gun.GetRotation());
    Loose[I].Spin = FVector(.25f * (I % 3 - 1), 1.f, .35f * (I % 2)).GetSafeNormal() * (9.f + 2.f * (I % 3));
    Loose[I].T = 0.f;
    LooseCases[I]->SetVisibility(true);
}

// ---- every frame -------------------------------------------------------------------------------

// Returns how far the gun is tipped for loading (0..1) and how much of that is muzzle up, to drop the cases.
FVector2D AFirebirdCharacter::PoseSixgun(float Dt)
{
    const FVector Down = ViewRig->GetComponentTransform().InverseTransformVectorNoScale(FVector(0, 0, -520.f));
    for (int32 i = 0; i < Loose.Num(); ++i)
    {
        FFBLooseCase& L = Loose[i];
        if (L.T < 0.f) continue;
        L.T += Dt;
        L.Speed += Down * Dt;
        L.At += L.Speed * Dt;
        L.Turn = FQuat(L.Spin.GetSafeNormal(), L.Spin.Size() * Dt) * L.Turn;
        LooseCases[i]->SetRelativeLocationAndRotation(L.At, L.Turn);
        if (L.T > .8f || ShownView != 0)
        {
            L.T = -1.f;
            LooseCases[i]->SetVisibility(false);
            if (ShownView == 0) FB::Sound(this, TEXT("ui_tick"), GetActorLocation() - FVector(0, 0, 80), .12f, 1.8f + .07f * i);
        }
    }
    if (!GunCylinder || WeaponKind() != 0) return FVector2D::ZeroVector;

    FLoadPose P;
    P.Hammer = FullCock * LoadEase(HammerFall, 1.f, HammerT);
    // the hand and the cylinder are one piece of work: as the hammer comes back the cylinder comes round
    P.Roll = DrumFrom + (DrumTarget - DrumFrom) * LoadEase(HammerFall, .92f, HammerT) - DrumTarget;
    if (ReloadT > 0.f) P = PoseAt(FLoadPlan{ LoadOut, LoadIn }, 1.f - ReloadT / LoadLength);
    GunCylinder->SetRelativeRotation(FRotator(0, 0, FRotator::NormalizeAxis(DrumTarget + P.Roll)));
    GunHammer->SetRelativeRotation(FRotator(P.Hammer, 0, 0));
    GunTrigger->SetRelativeRotation(FRotator(-14.f * (1.f - LoadEase(HammerFall, .5f, HammerT)), 0, 0));
    GunGate->SetRelativeRotation(FRotator(0, 0, 80.f * P.Gate));
    GunRod->SetRelativeLocation(SixgunRodAt - FVector(5.4f * P.Rod, 0, 0));
    return FVector2D(P.Tip, P.Up);
}
