#include "Hollow.h"
#include "FBHall.h"
#include "FBBellkeeper.h"
#include "Firebird.h"
#include "FBFx.h"
#include "FBHound.h"
#include "FBImpactResponse.h"
#include "FirebirdCharacter.h"
#include "EmberProjectile.h"
#include "FBAudio.h"
#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

AHollow::AHollow()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(40.f, 92.f);
    AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
    AIControllerClass = AAIController::StaticClass();
    bUseControllerRotationYaw = false;
    bReplicates = true;
    SetNetUpdateFrequency(30.f);
    UCharacterMovementComponent* M = GetCharacterMovement();
    M->MaxWalkSpeed = Speed;
    M->bOrientRotationToMovement = false;
    M->GravityScale = 1.6f;
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    GetMesh()->SetCanEverAffectNavigation(false);
    // the host tests shots against the moving body, so it must keep moving even when the host cannot see it
    GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Core = CreateDefaultSubobject<UPointLightComponent>(TEXT("Core"));
    Core->SetupAttachment(GetCapsuleComponent());
    Core->SetRelativeLocation(FVector(40.f, 0.f, 20.f));
    Core->SetIntensityUnits(ELightUnits::Candelas);
    Core->SetIntensity(0.f);   // only fire lights it: see Draw
    Core->SetAttenuationRadius(350.f);
    Core->SetLightColor(FLinearColor(1.f, .42f, .13f));
    Core->SetCastShadows(false);
    Core->SetVolumetricScatteringIntensity(0.1f);
}

void AHollow::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHollow, bUndead);
    DOREPLIFETIME(AHollow, Kit);
    DOREPLIFETIME(AHollow, Faction);
    DOREPLIFETIME(AHollow, State);
    DOREPLIFETIME(AHollow, WindupT);
    DOREPLIFETIME(AHollow, Tactic);
    DOREPLIFETIME(AHollow, Worn);
    DOREPLIFETIME(AHollow, ImpactMarks);
}

void AHollow::BeginPlay()
{
    Super::BeginPlay();
    Hp = MaxHp;
    GetCharacterMovement()->MaxWalkSpeed = Speed;
    BuildShell();
    AttackCooldown = FMath::FRandRange(1.2f, 2.2f);
    if (HasAuthority()) if (UFBTactics* T = UFBTactics::Get(this)) T->Join(this);
}

void AHollow::EndPlay(const EEndPlayReason::Type Reason)
{
    if (UFBTactics* T = UFBTactics::Get(this)) T->Leave(this);
    Super::EndPlay(Reason);
}

void AHollow::Alert()
{
    if (State != EHollowState::Idle) return;
    bAwake = true;
    State = EHollowState::Chase;
}

// ---------------------------------------------------------------- the body
FFBBody AHollow::Body() const
{
    if (!MenMade())
    {
        if (bUndead) return { TEXT("SK_FB_Risen"), TEXT("Risen"), FLinearColor(1.f, .27f, .05f), 1.6f, .99f };
        return {};
    }
    // Practical 1870-1910 human Rebuilder crews in weathered leather, wool, hats, aprons & goggles (zero robots).
    FFBBody B;
    B.Glow = FLinearColor(1.f, .86f, .62f);   // only ever sunlight, caught in his goggles
    B.Folder = TEXT("/Game/FirebirdMen");
    B.bMan = true;

    const uint32 Pick = GetTypeHash(GetFName());
    if (!bUndead && Kit == EFBKit::Rifle)
    {
        static const bool bSurveyor = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Surveyor"));
        const bool bUseSurveyor = bSurveyor && (Pick % 2 == 1);
        B.Mesh = bUseSurveyor ? TEXT("SK_FB_Surveyor") : TEXT("SK_FB_Warden");
        B.Clips = bUseSurveyor ? TEXT("Surveyor") : TEXT("Warden");
        B.FwdMetres = 2.07f;
        B.SideMetres = 1.95f;
        return B;
    }
    if (!bUndead)
    {
        static const bool bSapper = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Sapper"));
        static const bool bForeman = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Foreman"));
        static const bool bCaptain = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_BrigadeCaptain"));
        static const bool bLamp = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Lamplighter"));
        static const bool bAlch = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Alchemist"));

        const FString MapName = GetWorld() ? GetWorld()->GetMapName() : FString();
        auto PickCrew = [&](const TCHAR* MeshA, const TCHAR* ClipsA, bool bA,
                            const TCHAR* MeshB, const TCHAR* ClipsB, bool bB,
                            const TCHAR* MeshC, const TCHAR* ClipsC, bool bC)
        {
            const uint32 S = Pick % 3;
            if (S == 0 && bA) { B.Mesh = MeshA; B.Clips = ClipsA; return; }
            if (S == 1 && bB) { B.Mesh = MeshB; B.Clips = ClipsB; return; }
            if (S == 2 && bC) { B.Mesh = MeshC; B.Clips = ClipsC; return; }
            if (bA) { B.Mesh = MeshA; B.Clips = ClipsA; return; }
            if (bB) { B.Mesh = MeshB; B.Clips = ClipsB; return; }
            if (bC) { B.Mesh = MeshC; B.Clips = ClipsC; return; }
        };

        // Match each cultural quarter's Rebuilder stripping crew (docs/ASHGATE_BIOMES_AND_CULTURES.md)
        if (MapName.Contains(TEXT("Canton")))
            PickCrew(TEXT("SK_FB_Alchemist"), TEXT("Alchemist"), bAlch, TEXT("SK_FB_Lamplighter"), TEXT("Lamplighter"), bLamp, TEXT("SK_FB_Torchman"), TEXT("Torchman"), true);
        else if (MapName.Contains(TEXT("Subway")) || MapName.Contains(TEXT("Vault")))
            PickCrew(TEXT("SK_FB_Sapper"), TEXT("Sapper"), bSapper, TEXT("SK_FB_Alchemist"), TEXT("Alchemist"), bAlch, TEXT("SK_FB_Foreman"), TEXT("Foreman"), bForeman);
        else if (MapName.Contains(TEXT("Twin")))
            PickCrew(TEXT("SK_FB_Foreman"), TEXT("Foreman"), bForeman, TEXT("SK_FB_Sapper"), TEXT("Sapper"), bSapper, TEXT("SK_FB_BrigadeCaptain"), TEXT("BrigadeCaptain"), bCaptain);
        else if (MapName.Contains(TEXT("Dusk")))
            PickCrew(TEXT("SK_FB_Lamplighter"), TEXT("Lamplighter"), bLamp, TEXT("SK_FB_Sapper"), TEXT("Sapper"), bSapper, TEXT("SK_FB_Alchemist"), TEXT("Alchemist"), bAlch);
        else if (MapName.Contains(TEXT("Fire")))
            PickCrew(TEXT("SK_FB_BrigadeCaptain"), TEXT("BrigadeCaptain"), bCaptain, TEXT("SK_FB_Foreman"), TEXT("Foreman"), bForeman, TEXT("SK_FB_Torchman"), TEXT("Torchman"), true);
        else
            PickCrew(TEXT("SK_FB_Torchman"), TEXT("Torchman"), true, TEXT("SK_FB_Sapper"), TEXT("Sapper"), bSapper, TEXT("SK_FB_Foreman"), TEXT("Foreman"), bForeman);
        if (!B.Mesh || FCString::Strcmp(B.Mesh, TEXT("SK_FB_Husk")) == 0)
        {
            B.Mesh = TEXT("SK_FB_Torchman");
            B.Clips = TEXT("Torchman");
        }
    }
    else
    {
        static const bool bRisenMan = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Risen"));
        B.Mesh = bRisenMan ? TEXT("SK_FB_Risen") : TEXT("SK_FB_Torchman");
        B.Clips = bRisenMan ? TEXT("Risen") : TEXT("Torchman");
    }
    B.FwdMetres = 2.27f;
    B.SideMetres = 2.13f;
    return B;
}

bool AHollow::MenMade()
{
    static const bool bMade = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Torchman")) && FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Warden"));
    return bMade;
}

bool AHollow::PeopleMade()
{
    static const bool bMade = []
    {
        for (const TCHAR* Who : { TEXT("Firebird"), TEXT("Titan"), TEXT("Officer"), TEXT("Risen") })
            if (!FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/FirebirdMen/SK_FB_%s"), Who))) return false;
        return true;
    }();
    return bMade;
}

void AHollow::Arm(EFBKit With)
{
    if (!HasAuthority() || bUndead || !MenMade()) return;
    Kit = With;
    if (Kit == EFBKit::Rifle) EmberSpeed = 2300.f;
    BuildShell();
}

void AHollow::SetFaction(EFBFaction NewFaction)
{
    Faction = NewFaction;
    switch (Faction)
    {
    case EFBFaction::StreetCrew:
        CoatTint = FLinearColor(0.42f, 0.56f, 0.74f);   // weathered indigo-slate alley crew coat
        break;
    case EFBFaction::Syndicate:
        CoatTint = FLinearColor(0.84f, 0.30f, 0.28f);   // tailored oxblood-burgundy syndicate coat
        break;
    case EFBFaction::AntKin:
        CoatTint = FLinearColor(0.92f, 0.62f, 0.20f);   // subterranean amber-bronze chitin & cloak
        ShellTint = FLinearColor(0.16f, 0.12f, 0.05f);
        break;
    default:
        CoatTint = FLinearColor(1.f, 1.f, 1.f);
        break;
    }
    BuildShell();
}

bool AHollow::IsRivalOf(const AHollow* Other) const
{
    return Other && Other != this && Other->IsAlive() && Other->Faction != Faction;
}

// cracked stone plates over sinew, an eye slit and a burning heart (concepts/firebird-art-direction-v01.png)
void AHollow::BuildShell()
{
    const FFBBody B = Body();
    bDressedUndead = bUndead;
    DressedKit = Kit;
    DressedFaction = Faction;
    bMan = B.bMan;
    if (bMan && Kit == EFBKit::Rifle) WindupTime = .85f;   // his shot is quick, so his aim is slow
    USkeletalMeshComponent* Visual = GetMesh();
    USkeletalMesh* Art = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("%s/%s.%s"), B.Folder, B.Mesh, B.Mesh));
    if (!Art) { UE_LOG(LogFirebird, Error, TEXT("FB_ART missing %s: run tools/ue-import-bad-guys.ps1"), B.Mesh); return; }
    Visual->SetSkeletalMesh(Art);
    Visual->SetRelativeLocation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));
    Visual->SetRelativeRotation(FRotator(0, -90, 0));
    // Character cached its pose before the mesh was fitted; network smoothing needs the feet at the capsule's base
    CacheInitialMeshOffset(Visual->GetRelativeLocation(), Visual->GetRelativeRotation());
    Visual->SetBoundsScale(1.6f);   // raised arms and lunges reach past the standing pose
    Visual->SetAnimInstanceClass(UFBHollowAnim::StaticClass());
    Anim = Cast<UFBHollowAnim>(Visual->GetAnimInstance());
    if (Anim) Anim->Wear(B.Folder, B.Clips, B.FwdMetres, B.SideMetres);

    Coats.Reset();
    GlowCoat = nullptr;
    const TArray<FName> Slots = Visual->GetMaterialSlotNames();
    const float Shade = FMath::FRandRange(.88f, 1.14f);   // no two quite the same stone
    for (int32 I = 0; I < Slots.Num(); ++I)
    {
        // from the mesh's own material: changing bodies must not stack one copy on another
        UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Art->GetMaterials()[I].MaterialInterface, this);
        if (!M) continue;
        Visual->SetMaterial(I, M);
        M->SetVectorParameterValue(TEXT("GlowColor"), B.Glow);
        if (Slots[I] == TEXT("M_BG_Stone")) M->SetVectorParameterValue(TEXT("Tint"), ShellTint * Shade);
        if (Slots[I] == TEXT("M_BG_Man"))
        {
            const FLinearColor Dyed = bUndead ? FLinearColor(0.36f, 0.30f, 0.28f) : CoatTint;
            M->SetVectorParameterValue(TEXT("Tint"), Dyed * Shade);
            if (bUndead || CoatScorch > 0.f) M->SetScalarParameterValue(TEXT("Damage"), bUndead ? 0.68f : CoatScorch);
        }
        if (Slots[I] == TEXT("M_BG_Glow")) GlowCoat = M;
        Coats.Add(M);
    }
    if (!ImpactMarks.IsEmpty()) ApplyImpactMarks();
    // fire: always on a torch, and in any other throwing hand only while it is about to throw
    if (!Flame)
        if (UNiagaraSystem* Fire = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Small_Simple.NS_Fire_Small_Simple"), nullptr, LOAD_NoWarn | LOAD_Quiet))
        {
            Flame = UNiagaraFunctionLibrary::SpawnSystemAttached(Fire, GetCapsuleComponent(), NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false, false);
            if (Flame) { Flame->SetUsingAbsoluteRotation(true); Flame->SetUsingAbsoluteScale(true); Flame->SetCastShadow(false); Flame->SetCustomTimeDilation(2.2f); }   // quick flames stay on a moving torch
        }
    UE_LOG(LogFirebird, Display, TEXT("FB_ART %s coats=%d anim=%d"), B.Mesh, Coats.Num(), Anim != nullptr);
}

void AHollow::SetSeams(const FLinearColor& Color, float Emissive)
{
    for (UMaterialInstanceDynamic* M : Coats) M->SetVectorParameterValue(TEXT("GlowColor"), Color);
    if (GlowCoat) GlowCoat->SetScalarParameterValue(TEXT("Emissive"), Emissive);
}

EFBAct AHollow::CurrentAct(float& Pinned) const
{
    Pinned = -1.f;
    switch (State)
    {
    case EHollowState::Gone: return bReleasedLook && !bMan ? EFBAct::Release : EFBAct::Fall;   // a man falls; only the old-world things rise
    case EHollowState::Cracked: return EFBAct::Cracked;
    case EHollowState::Windup: Pinned = FMath::Clamp(WindupT / WindupTime, 0.f, 1.f); return EFBAct::Windup;
    default: break;
    }
    if (ThrowT > 0.f) return EFBAct::Throw;
    const bool bStill = GetVelocity().Size2D() < 45.f;
    return State == EHollowState::Chase && bStill && (Tactic == EFBTactic::Cover || Tactic == EFBTactic::Guard) ? EFBAct::Brace : EFBAct::Move;
}

FVector2f AHollow::LookAngles() const
{
    if (State == EHollowState::Gone || State == EHollowState::Cracked || State == EHollowState::Idle) return FVector2f::ZeroVector;
    float Dist = 0.f;
    const AFirebirdCharacter* P = NearestPlayer(Dist);
    if (!P || Dist > 4000.f) return FVector2f::ZeroVector;
    const FVector Eye = GetActorLocation() + FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * .75f);
    const FRotator R = (P->GetActorLocation() + FVector(0, 0, 50) - Eye).Rotation();
    const float Yaw = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, R.Yaw);
    if (FMath::Abs(Yaw) > 130.f) return FVector2f::ZeroVector;   // behind it: eyes front
    return FVector2f(FMath::Clamp(Yaw, -80.f, 80.f), FMath::Clamp(FRotator::NormalizeAxis(R.Pitch), -40.f, 40.f));
}

AFirebirdCharacter* AHollow::NearestPlayer(float& OutDist) const
{
    AFirebirdCharacter* Best = nullptr;
    OutDist = BIG_NUMBER;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        if (It->bDead) continue;
        const float D = FVector::Dist2D(It->GetActorLocation(), GetActorLocation());
        if (D < OutDist) { OutDist = D; Best = *It; }
    }
    return Best;
}

bool AHollow::Sees(const AFirebirdCharacter* P) const
{
    return SeesActor(P);
}

bool AHollow::SeesActor(const AActor* Other) const
{
    if (!Other) return false;
    FHitResult Hit;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HollowSight), false, this);
    Q.AddIgnoredActor(Other);
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
    const FVector Eye = GetActorLocation() + FVector(0, 0, 60);
    return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Other->GetActorLocation() + FVector(0, 0, 50), ECC_WorldStatic, Q);
}

AHollow* AHollow::NearestRival(float& OutDist) const
{
    AHollow* Best = nullptr;
    OutDist = BIG_NUMBER;
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        if (!IsRivalOf(*It)) continue;
        const float D = FVector::Dist2D(It->GetActorLocation(), GetActorLocation());
        if (D < OutDist && D < 1600.f && FMath::Abs(It->GetActorLocation().Z - GetActorLocation().Z) < 350.f && SeesActor(*It))
        {
            OutDist = D;
            Best = *It;
        }
    }
    return Best;
}

void AHollow::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bUndead != bDressedUndead || Kit != DressedKit || Faction != DressedFaction) SetFaction(Faction);   // told what it is just after it is spawned
    Bob += DeltaSeconds;
    ThrowT = FMath::Max(0.f, ThrowT - DeltaSeconds);
    if (State == EHollowState::Gone)
    {
        // let go: the light lifts it and burns it away. Shot: it drops, then falls to ash.
        GoneT += DeltaSeconds;
        const float From = bMan ? 2.2f : bReleasedLook ? .12f : .38f, Over = bMan ? .9f : bReleasedLook ? .5f : .6f;
        for (UMaterialInstanceDynamic* M : Coats) M->SetScalarParameterValue(TEXT("Dissolve"), FMath::Clamp((GoneT - From) / Over, 0.f, 1.f));
        Core->SetIntensity(Core->Intensity * FMath::Max(0.f, 1.f - 4.f * DeltaSeconds));
        if (Flame && Flame->IsActive()) Flame->Deactivate();
        if (GoneT > From + Over) SetActorHiddenInGame(true);
        if (HasAuthority() && GoneT > From + Over + .2f) Destroy();
        return;
    }
    if (HasAuthority()) { LimpT = FMath::Max(0.f, LimpT - DeltaSeconds); Think(DeltaSeconds); }
    Draw(DeltaSeconds);
    DrawHitZones();
}

// ---------------------------------------------------------------- thinking
bool AHollow::Sense(FFBSense& S, float Dt)
{
    UFBTactics* T = UFBTactics::Get(this);
    S.Known = T ? T->Quarry(this) : nullptr;
    if (!S.Known) return false;
    S.P = S.Known->Who.Get();
    const double Now = GetWorld()->GetTimeSeconds();
    const FVector Real = S.P->GetActorLocation() - GetActorLocation();
    S.bSees = Sees(S.P);
    if (S.bSees && !bAwake)
    {
        // asleep on its feet it only notices what is in front of it, close by, or loud
        const bool bAhead = FVector::DotProduct(Real.GetSafeNormal2D(), GetActorForwardVector()) > .25f;
        S.bSees = bAhead || Real.Size() < 450.f || Now - S.Known->HeardAt < .5;
    }
    if (S.bSees) { if (bAwake) T->Saw(S.P); SeeT += Dt; }
    else SeeT = FMath::Max(0.f, SeeT - 2.f * Dt);
    S.Lost = float(Now - S.Known->SeenAt);
    if (bAwake && Now - FMath::Max(S.Known->SeenAt, S.Known->HeardAt) > 7.)
    {
        // it cannot stay lost for ever: the mercury in it feels your heat
        S.Known->At = S.P->GetActorLocation();
        S.Known->HeardAt = Now;
    }
    S.To = S.bSees ? Real : S.Known->At - GetActorLocation();
    S.Dir = S.To.GetSafeNormal2D();
    S.Dist = S.To.Size2D();
    return true;
}

void AHollow::Face(float Yaw, float Dt, float Quick)
{
    SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0, Yaw, 0), Dt, Quick));
}

bool AHollow::Go(const FVector& Goal, float Dt, float Pace)
{
    UFBTactics* T = UFBTactics::Get(this);
    const FVector Me = GetActorLocation();
    RouteT -= Dt;
    if (RouteT <= 0.f || FVector::DistSquared2D(Goal, PathGoal) > FMath::Square(140.f))
    {
        RouteT = FMath::FRandRange(.45f, .7f);
        PathGoal = Goal;
        PathAt = 1;
        if (!T || !T->Route(Me, Goal, Path)) Path.Reset();
    }
    while (PathAt < Path.Num() && FVector::Dist2D(Path[PathAt], Me) < 55.f) ++PathAt;
    const bool bDone = Path.IsEmpty() ? FVector::Dist2D(Goal, Me) < 70.f : PathAt >= Path.Num();
    if (bDone) { StuckT = 0.f; return true; }
    FVector Way = ((PathAt < Path.Num() ? Path[PathAt] : Goal) - Me).GetSafeNormal2D();
    // elbow room
    if (T) for (const auto& M : T->Squad())
    {
        if (M.Get() == this) continue;
        const FVector Off = Me - M->GetActorLocation();
        const float Room = 70.f + GetCapsuleComponent()->GetScaledCapsuleRadius() + M->GetCapsuleComponent()->GetScaledCapsuleRadius(), D = Off.Size2D();
        if (D < Room && FMath::Abs(Off.Z) < 200.f) Way += Off.GetSafeNormal2D() * (1.f - D / Room) * 1.1f;
    }
    // wedged on something the path did not know about: slide off it and look again
    StuckT = GetVelocity().Size2D() < 35.f ? StuckT + Dt : 0.f;
    if (StuckT > .5f) { StuckT = 0.f; SlipT = .45f; SlipSide = FMath::RandBool() ? 1.f : -1.f; RouteT = 0.f; }
    if (SlipT > 0.f) { SlipT -= Dt; Way = Way.RotateAngleAxis(75.f * SlipSide, FVector::UpVector); }
    Way = Way.GetSafeNormal2D();
    Heading = Way;
    AddMovementInput(Way, Pace * (LimpT > 0.f ? .5f : 1.f));
    return false;
}

bool AHollow::Sidle(const FVector& Way, float Pace)
{
    const FVector Dir = Way.GetSafeNormal2D();
    const UFBTactics* T = UFBTactics::Get(this);
    FVector Here = GetActorLocation(), Next = Here + Dir * 110.f;
    const FVector Want = Next;
    // only where there is a map of the ground to ask
    if (T && T->Ground(Here, 60.f) && (!T->Ground(Next, 45.f) || FVector::Dist2D(Next, Want) > 40.f)) return false;
    Heading = Dir;
    AddMovementInput(Dir, Pace * (LimpT > 0.f ? .5f : 1.f));
    return true;
}

bool AHollow::ClearThrow(const FFBSense& S) const
{
    const FVector From = GetActorLocation() + FVector(0, 0, 60), To = From + S.To;
    if (UFBTactics* T = UFBTactics::Get(this))
    {
        // you must be able to see the tell: both shoulders in the open, not one eye round a pillar
        const FVector Side = FVector::CrossProduct(S.Dir, FVector::UpVector) * 48.f;
        if (T->Blocked(From + Side, To) || T->Blocked(From - Side, To)) return false;
        for (const auto& M : T->Squad())
            if (M.Get() != this && FMath::PointDistToSegment(M->GetActorLocation() + FVector(0, 0, 40), From, To) < 75.f) return false;
    }
    return true;
}

bool AHollow::UnderAim(const FFBSense& S) const
{
    if (!S.bSees || GetWorld()->GetTimeSeconds() - S.Known->HeardAt > .3) return false;   // only once you are really shooting
    const FVector Eye = S.P->GetActorLocation() + FVector(0, 0, 60);
    return FMath::PointDistToLine(GetActorLocation() + FVector(0, 0, 20), S.P->GetBaseAimRotation().Vector(), Eye) < 85.f;
}

// a short hop out of the line of fire. It cannot do it while throwing or cracked, and not twice in a row.
void AHollow::TryDodge(const FFBSense& S, float Dt)
{
    DodgeT -= Dt;
    if (Skill < 1 || DodgeT > 0.f || bHoldFire || S.Dist < 380.f || !GetCharacterMovement()->IsMovingOnGround() || !UnderAim(S)) return;
    const UFBTactics* T = UFBTactics::Get(this);
    float Way = FMath::RandBool() ? 1.f : -1.f;
    for (int32 Try = 0; Try < 2; ++Try, Way = -Way)
    {
        const FVector Side = FVector::CrossProduct(S.Dir, FVector::UpVector) * Way;
        FVector Land = GetActorLocation() + Side * 260.f;
        const FVector Want = Land;
        if (!T->Ground(Land, 60.f) || FVector::Dist2D(Land, Want) > 50.f || !T->Straight(GetActorLocation(), Land)) continue;
        LaunchCharacter(Side * 620.f + FVector(0, 0, 210.f), true, true);
        FB::Sound(this, TEXT("dash"), GetActorLocation(), .7f, .6f);
        ++Dodges;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT dodge"));
        break;
    }
    DodgeT = FMath::FRandRange(3.8f, 6.f) - .8f * Skill;
}

void AHollow::BeginWindup()
{
    State = EHollowState::Windup;
    WindupT = 0.f;
    GetCharacterMovement()->StopMovementImmediately();   // it plants its feet, so it does not slide out of sight
}

// what to do next, every couple of seconds or when something changes
void AHollow::Choose(const FFBSense& S)
{
    UFBTactics* T = UFBTactics::Get(this);
    TacticT = FMath::FRandRange(1.6f, 2.6f);
    Shielded.Reset();
    const EFBTactic Was = Tactic;
    Tactic = EFBTactic::Press;
    const int32 Friends = T->Fighters() - 1;
    if (!S.bSees && S.Lost > 2.5f && S.Dist < 260.f) { Tactic = EFBTactic::Search; TacticT = 2.2f; Spot = GetActorLocation(); return; }
    if (Skill < 1 || !T->Ready()) return;

    // stand over a friend that has cracked open, so you have to get past to free it
    if (Friends > 0 && !T->Doing(EFBTactic::Guard, this))
        for (const auto& M : T->Squad())
            if (M.Get() != this && M->IsCracked() && FVector::Dist2D(M->GetActorLocation(), GetActorLocation()) < 900.f)
            {
                Shielded = M;
                Tactic = EFBTactic::Guard;
                Spot = M->GetActorLocation();
                return;
            }
    // hurt, or not its turn: break your line of sight, then come out and throw
    const bool bHurt = Hp < MaxHp * .62f;
    if (CoverRestT <= 0.f && Friends > 0 && S.Lost < 3.f && (bHurt || (T->Doing(EFBTactic::Cover, this) == 0 && FMath::FRand() < .5f)) && T->FindCover(this, S.Known->At, Spot))
    {
        Tactic = EFBTactic::Cover;
        TacticT = 6.f;
        HideT = bHurt ? 1.5f : FMath::FRandRange(.5f, 1.1f);
        CoverRestT = bHurt ? 7.f : 4.5f;
        ++CoversTaken;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT cover hurt=%d"), bHurt);
        return;
    }
    if (Friends > 0 && T->Doing(EFBTactic::Flank, this) < FMath::Min(2, (Friends + 1) / 2) && Was != EFBTactic::Flank
        && T->FindFlank(this, S.Known->At, S.P->GetBaseAimRotation().Vector(), Spot))
    {
        Tactic = EFBTactic::Flank;
        TacticT = 5.f;
        ++Flanks;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT flank"));
    }
}

void AHollow::Fight(const FFBSense& S, float Dt)
{
    UFBTactics* T = UFBTactics::Get(this);
    const FVector Me = GetActorLocation();
    const FVector Side = FVector::CrossProduct(S.Dir, FVector::UpVector);
    const bool bAlone = T->Fighters() <= 1;
    TacticT -= Dt;
    CoverRestT -= Dt;
    if (TacticT <= 0.f) Choose(S);
    StrafeT -= Dt;
    if (StrafeT <= 0.f) { StrafeT = FMath::FRandRange(1.f, 2.f); StrafeDir = FMath::RandBool() ? 1.f : -1.f; }
    TryDodge(S, Dt);

    bool bEyesOnYou = S.bSees;
    switch (Tactic)
    {
    case EFBTactic::Cover:
        if (Go(Spot, Dt))
        {
            HideT -= Dt;
            if (S.bSees && S.Dist < 420.f) HideT = 0.f;                  // rushed: no use hiding
            if (HideT <= 0.f) { Tactic = EFBTactic::Press; TacticT = 2.6f; AttackCooldown = FMath::Min(AttackCooldown, .15f); }
        }
        else bEyesOnYou = S.bSees && FVector::Dist2D(Spot, Me) < 130.f;  // turns and runs for it
        break;

    case EFBTactic::Flank:
        // you turned, or left: that side is not your side any more
        if (FVector::Dist2D(Spot, S.Known->At) > 1300.f || Go(Spot, Dt)) { Tactic = EFBTactic::Press; TacticT = 2.4f; AttackCooldown = FMath::Min(AttackCooldown, .2f); }
        else bEyesOnYou = S.bSees && (S.Dist < 700.f || AttackCooldown <= 0.f);
        break;

    case EFBTactic::Guard:
        if (!Shielded.IsValid() || !Shielded->IsCracked()) { TacticT = 0.f; break; }
        Spot = Shielded->GetActorLocation() - (Shielded->GetActorLocation() - S.Known->At).GetSafeNormal2D() * 130.f;
        Go(Spot, Dt);
        break;

    case EFBTactic::Search:
        // it has reached where you were: look about nearby
        if (Go(Spot, Dt, .6f))
        {
            Spot = S.Known->At + FRotator(0, FMath::FRand() * 360.f, 0).Vector() * FMath::FRandRange(250.f, 700.f);
            T->Ground(Spot, 200.f);
        }
        if (S.bSees) TacticT = 0.f;
        break;

    default:
        if (!S.bSees || S.Dist > (bAlone ? 900.f : 1100.f)) Go(S.Known->At, Dt);
        else if (S.Dist < 520.f) { if (!Sidle(-S.Dir + Side * StrafeDir * .4f, 1.f)) Sidle(Side * StrafeDir, 1.f); }
        else if (!Sidle(Side * StrafeDir + S.Dir * FMath::Clamp((S.Dist - 780.f) / 500.f, -.5f, .5f), .8f)) StrafeDir = -StrafeDir;
        break;
    }
    Face(bEyesOnYou ? S.Dir.Rotation().Yaw : Heading.Rotation().Yaw, Dt, 8.f);

    AttackCooldown -= Dt * (bAlone ? 1.25f : 1.f);
    if (AttackCooldown > 0.f || bHoldFire || S.Dist > 2400.f || (Tactic == EFBTactic::Cover && !S.bSees)) return;
    const float React = .45f - .13f * Skill;
    const bool bPin = !S.bSees && Skill >= 2 && S.Lost > .35f && S.Lost < 2.2f && Tactic == EFBTactic::Press;   // keeps your head down
    if (S.bSees ? SeeT > React && ClearThrow(S) : bPin)
        if (T->Claim(this, WindupTime + .2f)) { bBlind = bPin; BeginWindup(); }
}

// the Horde does not hang back: it finds a way to you, and comes from all round
void AHollow::Swarm(const FFBSense& S, float Dt)
{
    UFBTactics* T = UFBTactics::Get(this);
    FVector Goal = S.Known->At;
    if (S.Dist < 700.f && S.Dist > 150.f && S.bSees)
    {
        const int32 Nth = T->Squad().IndexOfByKey(this);
        FVector Round = Goal + FRotator(0, 137.5f * Nth, 0).Vector() * FMath::Min(200.f, S.Dist * .4f);
        if (T->Ground(Round, 60.f)) Goal = Round;
    }
    if (S.Dist > 105.f || !S.bSees) Go(Goal, Dt);
    Face(S.Dist < 260.f && S.bSees ? S.Dir.Rotation().Yaw : Heading.Rotation().Yaw, Dt, 7.f);
    AttackCooldown -= Dt;
    if (AttackCooldown <= 0.f && !bHoldFire && S.bSees && S.Dist < 165.f && FMath::Abs(S.To.Z) < 120.f && T->Claim(this, WindupTime)) BeginWindup();
}

// host: who to fight, where to stand, when to throw, when the crack closes
void AHollow::Think(float Dt)
{
    FFBSense S;
    if (!Sense(S, Dt)) return;
    switch (State)
    {
    case EHollowState::Idle:
        if (S.Dist < WakeRange && S.bSees) Alert();
        break;

    case EHollowState::Chase:
        if (!bUndead)
        {
            float RivalD = BIG_NUMBER;
            if (AHollow* Rival = NearestRival(RivalD); Rival && (bMercenaryAlly || RivalD < S.Dist * 0.90f))
            {
                const FVector RDir = (Rival->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
                if (RivalD > 850.f) Go(Rival->GetActorLocation(), Dt);
                Face(RDir.Rotation().Yaw, Dt, 8.f);
                AttackCooldown -= Dt;
                if (AttackCooldown <= 0.f && !bHoldFire && RivalD < 1700.f)
                {
                    BeginWindup();
                    UE_LOG(LogFirebird, Verbose, TEXT("FB_FACTION_CLASH %d_vs_%d dist=%.0f"), (int32)Faction, (int32)Rival->Faction, RivalD);
                }
                break;
            }
            if (bMercenaryAlly)
            {
                // No rival in sight yet: shadow near the player peacefully
                if (S.Dist > 520.f) Go(S.Known->At, Dt, 0.75f);
                Face(S.Dir.Rotation().Yaw, Dt, 5.f);
                break;
            }
        }
        if (bUndead) Swarm(S, Dt); else Fight(S, Dt);
        break;

    case EHollowState::Windup:
    {
        float RivalD = BIG_NUMBER;
        AHollow* Rival = !bUndead ? NearestRival(RivalD) : nullptr;
        const bool bHitRival = Rival && (bMercenaryAlly || RivalD < S.Dist * 0.95f);
        const FVector AimDir = bHitRival ? (Rival->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : S.Dir;
        Face(AimDir.Rotation().Yaw, Dt, 8.f);
        WindupT += Dt;
        if (WindupT >= WindupTime)
        {
            if (bHitRival) ThrowAtActor(Rival);
            else if (bMercenaryAlly) {} // never fires on players
            else if (!bUndead) Throw(S.P);
            else if (S.bSees && S.Dist < 195.f && FMath::Abs(S.To.Z) < 125.f) S.P->Hurt(14.f, GetActorLocation());
            AttackCooldown = FMath::FRandRange(1.8f, 2.8f) / Aggression;
            State = EHollowState::Chase;
            WindupT = 0.f;
            bBlind = false;
        }
        break;
    }

    case EHollowState::Cracked:
        Face(S.Dir.Rotation().Yaw, Dt, 1.f);
        CrackT -= Dt;
        if (CrackT <= 0.f)
        {
            // it reseals and fights on; any hit while it's this weak cracks it again
            State = EHollowState::Chase;
            TacticT = 0.f;
            AttackCooldown = .8f;
        }
        break;
    default: break;
    }
}

void AHollow::ThrowAtActor(AActor* Target)
{
    if (!Target) return;
    UFBTactics* T = UFBTactics::Get(this);
    const FVector Chest = GetActorLocation() + FVector(0, 0, 60.f);
    FVector From = EmberHand();
    if (T && T->Blocked(Chest, From)) From = Chest + GetActorForwardVector() * 50.f;
    const FVector Aim = Target->GetActorLocation() + FVector(0, 0, 35.f);
    const EFBProjectileKind ProjKind = (Kit == EFBKit::Rifle) ? EFBProjectileKind::Bullet : (Faction == EFBFaction::AntKin ? EFBProjectileKind::ArcCharge : EFBProjectileKind::Brand);
    const FVector LaunchVel = AEmberProjectile::BallisticVelocity(From, Aim, EmberSpeed, ProjKind);
    AEmberProjectile::LaunchKind(GetWorld(), From, LaunchVel, this, FMath::FRandRange(10.f, 18.f), ProjKind, false);
}

void AHollow::Throw(AFirebirdCharacter* Target)
{
    UFBTactics* T = UFBTactics::Get(this);
    const FVector Chest = GetActorLocation() + FVector(0, 0, 60.f);
    FVector From = EmberHand();
    if (T && T->Blocked(Chest, From)) From = Chest + GetActorForwardVector() * 50.f;   // never through a wall its arm is in
    FVector Aim = Target->GetActorLocation() + FVector(0, 0, 30.f);
    LastLead = 0.f;
    if (bBlind && T)
    {
        Aim = T->Know(Target)->At + FVector(0, 0, 45.f);
        ++BlindThrows;
    }
    else if (Skill > 0)
    {
        // it throws ahead of you. Stop, turn or dash during the tell and it lands where you are not.
        const float Ahead = (Skill > 1 ? .85f : .55f) * FMath::FRandRange(.75f, 1.05f);
        FVector Run = Target->GetVelocity();
        Run.Z = 0.f;
        Run = (Run * (FVector::Dist(From, Aim) / EmberSpeed) * Ahead).GetClampedToMaxSize(380.f);
        Aim += Run;
        LastLead = Run.Size();
    }
    const FString MapName = GetWorld() ? GetWorld()->GetMapName() : FString();
    EFBProjectileKind ProjKind = EFBProjectileKind::Brand;
    if (Kit == EFBKit::Rifle) ProjKind = EFBProjectileKind::Bullet;
    else if ((MapName.Contains(TEXT("Subway")) || MapName.Contains(TEXT("Vault")) || MapName.Contains(TEXT("Twin"))) && FMath::FRand() < 0.45f)
        ProjKind = EFBProjectileKind::ArcCharge;
    else if ((MapName.Contains(TEXT("Canton")) || MapName.Contains(TEXT("Dusk"))) && FMath::FRand() < 0.45f)
        ProjKind = EFBProjectileKind::AetherFlask;
    else if (Skill >= 2 && FMath::FRand() < 0.35f) ProjKind = EFBProjectileKind::ArcCharge;
    else if (Skill >= 1 && FMath::FRand() < 0.30f) ProjKind = EFBProjectileKind::AetherFlask;
    const FVector LaunchVel = AEmberProjectile::BallisticVelocity(From, Aim, EmberSpeed, ProjKind);
    AEmberProjectile::LaunchKind(GetWorld(), From, LaunchVel, this, FMath::FRandRange(8.f, 20.f), ProjKind, false);
}

bool AHollow::TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By)
{
    if (!HasAuthority() || State == EHollowState::Gone) return false;
    bAwake = true;
    const FVector DirNorm = FromDir.IsNearlyZero() ? -GetActorForwardVector() : FromDir.GetSafeNormal();
    LastHitDir = DirNorm;
    LastHitForce = bMelee ? 1050.f : FMath::Clamp(320.f + Damage * 14.f, 340.f, 880.f);
    if (UFBTactics* T = UFBTactics::Get(this); T && By)
    {
        // being hit tells it, and so the others, where you are
        FFBKnown* K = T->Know(By);
        K->At = By->GetActorLocation();
        K->HeardAt = GetWorld()->GetTimeSeconds();
        if (Skill > 0 && Tactic != EFBTactic::Cover && FMath::FRand() < .45f) TacticT = 0.f;   // think again
    }
    if (State == EHollowState::Cracked && bMelee)
    {
        Break(true);   // the release
        if (auto* Hall = AFBHall::Get(GetWorld())) Hall->Credit(By);
        return true;
    }
    // A Bellkeeper's ward turns sparks aside; one Ember Fist cracks the ward open.
    if (const float Ward = AFBBellkeeper::WardScale(this); Ward < 1.f)
    {
        if (bMelee) AFBBellkeeper::BreakWard(this);
        else Damage *= Ward;
    }
    Hp -= Damage;
    Worn = uint8(FMath::Clamp(1.f - Hp / FMath::Max(1.f, MaxHp), 0.f, 1.f) * 255.f);
    Multi_Hit(bMelee, HitAt.IsZero() ? GetActorLocation() + FVector(0, 0, 30) - DirNorm.GetSafeNormal2D() * 30.f : HitAt, DirNorm, HitPart);
    // knockback: the fist shoves hard, sparks nudge based on damage/zone
    const float Shove = bMelee ? 680.f : (HitPart == TEXT("head") ? 220.f : 140.f);
    LaunchCharacter(DirNorm.GetSafeNormal2D() * Shove + FVector(0, 0, bMelee ? 175.f : 0.f), true, false);
    if (Hp <= 0.f)
    {
        Break(false);
        if (auto* Hall = AFBHall::Get(GetWorld())) Hall->Credit(By);
        return true;
    }
    if (Hp <= CrackBelow)
    {
        // the shell cracks: a window for the Ember Fist
        if (State != EHollowState::Cracked) Multi_Cracked();
        State = EHollowState::Cracked;
        CrackT = CrackTime;
        WindupT = 0.f;
    }
    else if (State == EHollowState::Windup && bMelee)
    {
        State = EHollowState::Chase;   // a punch interrupts the throw
        AttackCooldown = 1.0f;
        WindupT = 0.f;
    }
    else if (State == EHollowState::Idle) State = EHollowState::Chase;
    return false;
}

bool AHollow::TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By)
{
    if (!HasAuthority() || State == EHollowState::Gone) return false;
    if (Hit.BoneName == TEXT("ember") && HoldsEmber())
    {
        // the ember bursts in its own hand: the throw is lost and the blast does the work
        // Multi_Hit draws the burst on the host and on each observing client.
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT ember_burst"));
        State = EHollowState::Chase;
        WindupT = 0.f;
        AttackCooldown = 1.6f;
        Damage = FMath::Max(Damage, 22.f);
    }
    else if (Hit.BoneName == TEXT("arm")) Damage *= .7f;
    else if (Hit.BoneName == TEXT("leg")) { Damage *= .75f; LimpT = 1.4f; }
    HitAt = Hit.ImpactPoint;
    HitPart = Hit.BoneName;
    const float Before = Hp;
    const bool bBroke = TakeHit(Damage, Dir, false, By);
    if (Hp < Before && IsAlive() && (bMan || IsA<AFBHound>()) && FBImpact::Record(ImpactMarks, *GetMesh(), Hit))
        ApplyImpactMarks();
    HitAt = FVector::ZeroVector;
    HitPart = NAME_None;
    return bBroke;
}

void AHollow::PlayWindupTell()
{
    const FVector At = GetActorLocation();
    if (bMan && Kit == EFBKit::Rifle)
    {
        // Warden rifleman: sharp metallic bolt-action clack before his fast shot
        FB::Sound(this, TEXT("caster_open"), At, 0.9f, 1.45f);
        FB::Sound(this, TEXT("caster_close"), At, 0.95f, 1.78f);
    }
    else
    {
        // Torchman: roaring oil-rag flare + rising rasp
        FB::Sound(this, TEXT("hollow_windup"), At, 0.9f, 1.0f);
        FB::Sound(this, TEXT("dash"), At, 0.55f, 0.68f);
    }
}

// ---------------------------------------------------------------- drawing
// everyone: the body, its glow and its cracks read straight from the replicated state
void AHollow::Draw(float Dt)
{
    // signature audio tell per enemy kind so you can read threats by ear (contract E4)
    if (State == EHollowState::Windup && LastDrawnState != EHollowState::Windup) PlayWindupTell();
    if (State == EHollowState::Chase && LastDrawnState == EHollowState::Windup && LastWindupT > WindupTime * .7f) ThrowT = Anim ? Anim->Length(EFBAct::Throw) : 0.f;
    if (State == EHollowState::Windup) LastWindupT = WindupT;
    LastDrawnState = State;

    const FLinearColor Own = Body().Glow;
    const float K = State == EHollowState::Windup ? FMath::Clamp(WindupT / WindupTime, 0.f, 1.f) : 0.f;
    // No light comes out of a body. A man's goggles catch the sun when his rifle is on you; the old-world
    // things have a dull coal behind the mask that draws air before they strike.
    const float Coals = Body().Coals;
    if (bMan) SetSeams(Own, Coals > 0.f ? Coals * (State == EHollowState::Cracked ? .25f : 1.f + 2.f * K) : Kit == EFBKit::Rifle ? 14.f * FMath::SmoothStep(.55f, .8f, K) : 0.f);
    else SetSeams(FLinearColor(1.f, .27f, .05f), State == EHollowState::Cracked ? .1f : .35f + 1.6f * K);
    for (UMaterialInstanceDynamic* M : Coats) M->SetScalarParameterValue(TEXT("Damage"), State == EHollowState::Cracked ? 1.f : .7f * Worn / 255.f);   // scorched and torn, not lit

    // fire is the tell: the torch roars up as the arm goes back, and gutters when he is beaten
    const bool bTorch = bMan && Kit == EFBKit::Torch && HoldsEmber(), bBurns = bTorch || (K > .1f && FireInHand());
    const float Size = GetActorScale3D().Z, Roar = State == EHollowState::Cracked ? .35f : 1.f + 1.2f * K * K;
    if (Flame)
    {
        if (bBurns != Flame->IsActive()) { if (bBurns) Flame->Activate(); else Flame->Deactivate(); }
        if (bBurns)
        {
            Flame->SetWorldLocation(EmberHand());
            Flame->SetWorldScale3D(FVector(FlameScale * Size * (bTorch ? Roar : .4f + 1.2f * K)));
        }
    }
    if (bBurns) Core->SetWorldLocation(EmberHand() + FVector(0, 0, 14));
    Core->SetIntensity(bBurns ? (7.f + 9.f * K) * (bTorch ? FMath::Min(1.f, Roar) : K) * (1.f + .16f * FMath::Sin(Bob * 17.f) + .10f * FMath::Sin(Bob * 41.f)) : 0.f);
    if (State == EHollowState::Cracked && (SmoulderT -= Dt) <= 0.f)
    {
        // finished but for the fist: his coat is alight
        SmoulderT = .16f;
        AFBFx::Burst(GetWorld(), GetActorLocation() + FVector(FMath::FRandRange(-16.f, 16.f), FMath::FRandRange(-16.f, 16.f), FMath::FRandRange(0.f, 45.f)) * Size, 2, FB::Orange, 70.f, .8f, 2.2f, -160.f, 9.f);
    }
    // its feet: you can hear one coming round behind you
    if (Anim && int32(Anim->Stepped) != LastStep)
    {
        LastStep = int32(Anim->Stepped);
        const bool bHuge = GetActorScale3D().Z > 1.5f;
        FB::Sound(this, bHuge ? TEXT("land") : LastStep % 2 ? TEXT("footstep_1") : TEXT("footstep_2"), GetActorLocation(), bHuge ? .8f : .45f, bHuge ? .55f : .72f);
    }
}

void AHollow::ApplyImpactMarks()
{
    if (GetNetMode() == NM_DedicatedServer) return;
    for (UMaterialInstanceDynamic* M : Coats)
        if (M && M != GlowCoat) FBImpact::Apply(ImpactMarks, *M);
}

void AHollow::Multi_Hit_Implementation(bool bMelee, FVector_NetQuantize At, FVector_NetQuantizeNormal Dir, FName Part)
{
    const float InvScale = 1.f / FMath::Max(1.f, float(GetActorScale3D().Z));
    if (Anim)
    {
        // Signed moment about the body axis. A shot from behind twists the
        // same shoulder the other way. Scale the lever arm for larger enemies.
        const FVector Arm = FVector(At) - GetActorLocation();
        const float Torque = FMath::Clamp(float(FVector::CrossProduct(Arm, FVector(Dir)).Z) * InvScale / 28.f, -1.f, 1.f);
        const float Deg = (bMelee ? 26.f : (Part == TEXT("head") ? 18.f : 11.f)) * InvScale;
        Anim->KickZone(Dir, Part, Deg, Torque);
    }
    if (bMelee) FB::Sound(this, TEXT("fist_hit"), GetActorLocation());
    const auto BodyType = IsA<AFBHound>() ? FBImpact::EBody::Clockwork :
        bMan ? FBImpact::EBody::Coat : FBImpact::EBody::Shell;
    const auto Response = FBImpact::Resolve(BodyType, Part, bMelee);
    AFBFx::Impact(GetWorld(), FVector(At) - FVector(Dir) * 5.f, -FVector(Dir), Response.Surface, Response.Scale);
    if (!bMelee) FB::Sound(this, Response.Sound, At, .75f, Response.Pitch);
}

void AHollow::Multi_Cracked_Implementation()
{
    FB::Sound(this, TEXT("crack"), GetActorLocation());
    AFBFx::Burst(GetWorld(), GetActorLocation() + FVector(0, 0, 40), 10, FB::Orange, 260.f, .6f, 3.f, 300.f, 8.f);
}

void AHollow::Break(bool bReleased)
{
    Multi_Break(bReleased, LastHitDir, LastHitForce, HitPart);
    State = EHollowState::Gone;
    GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    if (UFBTactics* T = UFBTactics::Get(this)) T->Leave(this);
    const FVector At = GetActorLocation();
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hollow_%s at (%.0f, %.0f)"), bReleased ? TEXT("released") : TEXT("broken"), At.X, At.Y);
}

void AHollow::Multi_Break_Implementation(bool bReleased, FVector_NetQuantizeNormal HitDir, float HitForce, FName Part)
{
    const FVector At = GetActorLocation();
    bReleasedLook = bReleased;
    GetCharacterMovement()->StopMovementImmediately();
    GetCharacterMovement()->DisableMovement();
    GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    FB::Sound(this, bReleased ? TEXT("release") : TEXT("hollow_break"), At);
    if (bReleased)   // let go, not killed: a few warm motes go up from him
        AFBFx::Burst(GetWorld(), At + FVector(0, 0, 20), 12, FB::Amber, 160.f, 1.6f, 2.6f, -260.f, 6.f);
    if (!bMan) AFBFx::Burst(GetWorld(), At, 18, FB::Ash * 3.f, 420.f, 0.9f, 12.f, 900.f, 0.f);   // an old shell crumbles
    SetSeams(FLinearColor::Black, 0.f);

    // Hybrid Bone-Targeted Ragdoll KO: if the skeletal mesh has a valid PhysicsAsset, let UE physics
    // tumble the body naturally across stairs/crates from the exact killing blow!
    USkeletalMeshComponent* M = GetMesh();
    if (M && M->GetSkeletalMeshAsset() && M->GetPhysicsAsset() && !bReleased)
    {
        bRagdolled = true;
        M->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        M->SetCollisionResponseToAllChannels(ECR_Ignore);
        M->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        M->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
        M->SetAllBodiesSimulatePhysics(true);
        M->SetSimulatePhysics(true);
        M->WakeAllRigidBodies();

        const FName TargetBone = (Part == TEXT("head") && M->GetBoneIndex(TEXT("head")) != INDEX_NONE) ? FName(TEXT("head"))
            : (M->GetBoneIndex(TEXT("chest")) != INDEX_NONE ? FName(TEXT("chest")) : FName(TEXT("pelvis")));
        const FVector ImpulseDir = (FVector(HitDir).GetSafeNormal2D() + FVector(0.f, 0.f, 0.34f)).GetSafeNormal();
        const float ClampedVel = FMath::Clamp(HitForce, 320.f, 980.f) / FMath::Max(1.f, float(GetActorScale3D().Z));
        M->AddImpulse(ImpulseDir * ClampedVel, TargetBone, true);   // bVelChange=true -> consistent punchy tumble regardless of mass
    }
    else if (Anim)
    {
        // Clean animated knockback fallback when a mesh has no PhysicsAsset
        Anim->KickZone(HitDir, Part, 28.f / FMath::Max(1.f, float(GetActorScale3D().Z)));
    }
}
