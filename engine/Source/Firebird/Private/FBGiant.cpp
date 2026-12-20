#include "FBGiant.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "EmberProjectile.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"

FFBBody AFBGiant::Body() const
{
    // Practical 1890s Tartarian Heavy Giant (layered stitched leather shoulder mantle, crimson sash, rope-slung verdigris bell & foundry sledge).
    if (FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_HeavyGiant")))
    {
        FFBBody B;
        B.Mesh = TEXT("SK_FB_HeavyGiant");
        B.Clips = TEXT("HeavyGiant");
        B.Glow = FLinearColor(1.f, .86f, .62f);
        B.FwdMetres = 1.65f;
        B.SideMetres = 1.55f;
        B.Folder = TEXT("/Game/FirebirdMen");
        B.bMan = true;
        return B;
    }
    if (MenMade())
    {
        FFBBody B;
        B.Mesh = TEXT("SK_FB_Torchman");
        B.Clips = TEXT("Torchman");
        B.Glow = FLinearColor(1.f, .86f, .62f);
        B.FwdMetres = 2.27f;
        B.SideMetres = 2.13f;
        B.Folder = TEXT("/Game/FirebirdMen");
        B.bMan = true;
        return B;
    }
    return FFBBody{ TEXT("SK_FB_Titan"), TEXT("Titan"), FLinearColor(.95f, .28f, .06f), 1.32f, .82f };
}

AFBGiant::AFBGiant()
{
    // Heavy towering Rebuilder Enforcer: 4x a Torchman's health, generous crack window for co-op finishers,
    // slower intimidating march, and a clear 0.78 s windup before every strike (contract E4).
    MaxHp = Hp = 155.f;
    CrackBelow = 42.f;
    CrackTime = 3.8f;
    WindupTime = 0.78f;
    Speed = 240.f;
    EmberSpeed = 1150.f;
    ZoneBulk = 1.42f;
    ShellTint = FLinearColor(0.11f, 0.085f, 0.062f);
    CoatTint = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_HeavyGiant"))
        ? FLinearColor(1.f, 1.f, 1.f)
        : FLinearColor(0.56f, 0.64f, 0.76f);   // bespoke leather-and-crimson HeavyGiant or slate-blue fallback
    SetActorScale3D(FVector(1.48f));
}

void AFBGiant::BeginPlay()
{
    Super::BeginPlay();
    GetCharacterMovement()->MaxWalkSpeed = Speed;
    if (GetNetMode() == NM_DedicatedServer || bMan) return;   // real Rebuilder human coat wears zero metal robot armor blocks!
    // Sculpted IronGiant / TitanV2 already wear riveted boiler-iron armor, brass pauldrons & furnace grate;
    // keep only the back-mounted trophy bell so Giants read cleanly from behind without blocky overlays.
    static const bool bSculpted = FPackageName::DoesPackageExist(TEXT("/Game/Firebird/BadGuys/SK_FB_IronGiant"))
        || FPackageName::DoesPackageExist(TEXT("/Game/Firebird/BadGuys/SK_FB_TitanV2"));
    USceneComponent* Base = GetRootComponent();
    UMaterialInterface* AgedBrass = FB::MakeSurface(this, FB::Brass * 0.68f, 0.f, 0.36f, 0.90f);
    if (bSculpted)
    {
        if (UStaticMesh* Bell = FBArt::Mesh(TEXT("SM_FB_Bell")))
        {
            UStaticMeshComponent* Trophy = FB::AddPart(this, Base, TEXT("BackBell"),
                FVector(40.f), FVector(-30.f, 0.f, 40.f), AgedBrass, Bell);
            Trophy->SetRelativeRotation(FRotator(-22.f, 0.f, 0.f));
            Trophy->SetCastShadow(false);
        }
        return;
    }
    // Tartarian hammered-iron & aged-brass siege harness (fallback for old stone mesh)
    UMaterialInterface* DarkIron = FB::MakeSurface(this, FLinearColor(0.08f, 0.075f, 0.07f), 0.f, 0.48f, 0.85f);
    if (UStaticMesh* Bell = FBArt::Mesh(TEXT("SM_FB_Bell")))
    {
        UStaticMeshComponent* Trophy = FB::AddPart(this, Base, TEXT("BackBell"),
            FVector(42.f), FVector(-26.f, 0.f, 38.f), AgedBrass, Bell);
        Trophy->SetRelativeRotation(FRotator(-22.f, 0.f, 0.f));
        Trophy->SetCastShadow(false);
        for (int32 s : { -1, 1 })
        {
            UStaticMeshComponent* Pauldron = FB::AddPart(this, Base, s < 0 ? TEXT("GiantPauldronL") : TEXT("GiantPauldronR"),
                FVector(24.f), FVector(0.f, s * 32.f, 34.f), DarkIron, Bell);
            Pauldron->SetRelativeRotation(FRotator(0.f, 0.f, s * 58.f));
            Pauldron->SetCastShadow(false);
        }
    }
    // Riveted furnace gorget + iron belt buckle across the torso
    UStaticMeshComponent* Gorget = FB::AddPart(this, Base, TEXT("GiantGorget"),
        FVector(26.f, 44.f, 10.f), FVector(12.f, 0.f, 32.f), AgedBrass);
    Gorget->SetCastShadow(false);
    UStaticMeshComponent* IronCrest = FB::AddPart(this, Base, TEXT("GiantHelmCrest"),
        FVector(20.f, 5.f, 18.f), FVector(4.f, 0.f, 76.f), AgedBrass);
    IronCrest->SetCastShadow(false);
}

void AFBGiant::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBGiant, bStomp);
}

EFBAct AFBGiant::CurrentAct(float& Pinned) const
{
    const EFBAct Act = Super::CurrentAct(Pinned);
    static const bool bHeavyGiant = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_HeavyGiant"));
    if (!bStomp || (bMan && !bHeavyGiant)) return Act;
    return Act == EFBAct::Windup ? EFBAct::Slam : Act == EFBAct::Throw ? EFBAct::Impact : Act;
}

void AFBGiant::Think(float Dt)
{
    FFBSense S;
    if (!Sense(S, Dt)) return;
    SlamCooldown = FMath::Max(0.f, SlamCooldown - Dt);

    if (State == EHollowState::Windup)
    {
        WindupT += Dt;
        Face(S.Dir.Rotation().Yaw, Dt, 6.f);
        if (WindupT < WindupTime) return;

        if (bStomp)
        {
            // Ground stomp: heavy stone dust ring & thunderous slam; players can jump over or dash clear.
            AFBFx::Impact(GetWorld(), GetActorLocation() - FVector(0, 0, 80.f), FVector::UpVector, EFBImpactSurface::Stone, 2.0f);
            AFBFx::Resonance(GetWorld(), GetActorLocation() - FVector(0, 0, 72.f), FB::Amber, StompRadius * 1.4f, 0.55f);
            FB::Sound(this, TEXT("hollow_break"), GetActorLocation(), 0.9f, 0.65f);
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (It->bDead) continue;
                const float D = FVector::Dist2D(GetActorLocation(), It->GetActorLocation());
                const bool bJumped = It->GetCharacterMovement()->IsFalling() && It->GetActorLocation().Z > GetActorLocation().Z + 35.f;
                if (D <= StompRadius && !bJumped) It->Hurt(16.f, GetActorLocation(), this);
            }
            SlamCooldown = 3.2f;
        }
        else
        {
            // Twin heavy hurled iron cobbles with ballistic gravity arcs!
            const FVector Origin = GetActorLocation() + GetActorForwardVector() * 72.f + FVector(0, 0, 44.f);
            const FVector BaseVel = AEmberProjectile::BallisticVelocity(Origin, AimPoint, EmberSpeed, EFBProjectileKind::IronCobble);
            for (float YawOff : { -7.5f, 7.5f })
                AEmberProjectile::LaunchKind(GetWorld(), Origin, BaseVel.RotateAngleAxis(YawOff, FVector::UpVector), this, 14.f, EFBProjectileKind::IronCobble, false);
            FB::Sound(this, TEXT("ember_throw"), Origin, 0.9f, 0.72f);
        }
        bStomp = false;
        WindupT = 0.f;
        ThrowT = 0.38f;
        State = EHollowState::Chase;
        AttackCooldown = FMath::Max(1.35f, 2.0f / FMath::Max(0.6f, Aggression));
        ForceNetUpdate();
        return;
    }

    AttackCooldown -= Dt;
    const bool bWantClose = !S.bSees || S.Dist > 920.f;
    if (bWantClose) Go(S.P->GetActorLocation(), Dt, 1.f);
    Face(bWantClose && !S.bSees ? Heading.Rotation().Yaw : S.Dir.Rotation().Yaw, Dt, 6.f);

    if (bHoldFire || AttackCooldown > 0.f || !S.bSees) return;

    // Crowd its feet -> heavy ground stomp; otherwise launch a twin-fire volley.
    bStomp = S.Dist < StompRadius * 0.92f && SlamCooldown <= 0.f;
    AimPoint = S.P->GetActorLocation() + S.P->GetVelocity().GetClampedToMaxSize2D(600.f) * FVector(1, 1, 0) * (Skill >= 2 ? 0.45f : 0.25f);
    State = EHollowState::Windup;
    WindupT = 0.f;
    GetCharacterMovement()->StopMovementImmediately();
    FB::Sound(this, TEXT("hollow_windup"), GetActorLocation(), 0.95f, bStomp ? 0.58f : 0.72f);
    ForceNetUpdate();
}
