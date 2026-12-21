#include "ForgeTitan.h"
#include "FBGiant.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FirebirdCharacter.h"
#include "EmberProjectile.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"

FFBBody AForgeTitan::Body() const
{
    // Practical 1890s Tartarian Heavy Bell-Rigger / Foreman Boss (layered stitched leather, crimson sash, verdigris bell & foundry sledge — zero metal robots).
    if (BossKind == EFBGiantBoss::BellGiant && FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Foreman")))
    {
        FFBBody B;
        B.Mesh = TEXT("SK_FB_Foreman");
        B.Clips = TEXT("Foreman");
        B.Glow = FLinearColor(1.f, .86f, .62f);
        B.FwdMetres = 2.27f;
        B.SideMetres = 2.13f;
        B.Folder = TEXT("/Game/FirebirdMen");
        B.bMan = true;
        return B;
    }
    // the stoker in riveted boiler plate, coals behind his chest grate (art/source/people)
    if (BossKind == EFBGiantBoss::ForgeTitan && PeopleMade()) return { TEXT("SK_FB_Titan"), TEXT("Titan"), FLinearColor(1.f, .2f, .03f), 2.25f, 2.3f, TEXT("/Game/FirebirdMen"), true, 1.1f };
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
    return FFBBody{ TEXT("SK_FB_Titan"), TEXT("Titan"), FLinearColor(1.f, .2f, .03f), 1.32f, .82f };
}

AForgeTitan::AForgeTitan()
{
    MaxHp = Hp = 840.f;
    CrackBelow = 0.f;
    CrackTime = 9999.f;
    WindupTime = .72f;
    Speed = 145.f;
    ZoneBulk = 1.3f;
    ShellTint = FLinearColor(.10f, .078f, .062f);
    CoatTint = FLinearColor(0.58f, 0.36f, 0.28f);   // deep charred-walnut Arson Captain greatcoat
    SetActorScale3D(FVector(1.85f));
}

const TCHAR* AForgeTitan::BossTitle() const
{
    switch (BossKind)
    {
    case EFBGiantBoss::IronColossus: return TEXT("IRON COLOSSUS");
    case EFBGiantBoss::BellGiant:    return TEXT("BELFRY GIANT");
    default:                         return TEXT("FORGE TITAN");
    }
}

void AForgeTitan::ConfigureBoss(EFBGiantBoss Kind, int32 Players)
{
    BossKind = Kind;
    bForgeCountered = false;
    PlayerCount = FMath::Max(1, Players);
    const int32 Extra = PlayerCount - 1;
    const bool bBespokeHuman = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_HeavyGiant"));
    switch (Kind)
    {
    case EFBGiantBoss::IronColossus:
        MaxHp = Hp = 1120.f + 600.f * Extra;
        Speed = 132.f;
        WindupTime = 0.78f;
        ShellTint = FLinearColor(0.072f, 0.068f, 0.064f);
        CoatTint = bBespokeHuman ? FLinearColor(0.84f, 0.90f, 1.02f) : FLinearColor(0.46f, 0.54f, 0.68f);
        SetActorScale3D(FVector(2.15f));
        break;
    case EFBGiantBoss::BellGiant:
        MaxHp = Hp = 1050.f + 550.f * Extra;
        Speed = 162.f;
        WindupTime = 0.70f;
        ShellTint = FLinearColor(0.135f, 0.095f, 0.056f);
        CoatTint = FPackageName::DoesPackageExist(TEXT("/Game/FirebirdMen/SK_FB_Foreman"))
            ? FLinearColor(1.f, 1.f, 1.f)
            : (bBespokeHuman ? FLinearColor(1.08f, 0.94f, 0.88f) : FLinearColor(1.65f, 0.44f, 0.36f));
        SetActorScale3D(FVector(2.25f));
        break;
    default:
        MaxHp = Hp = 840.f + 500.f * Extra;
        Speed = 145.f;
        WindupTime = 0.72f;
        ShellTint = FLinearColor(0.10f, 0.078f, 0.062f);
        CoatTint = bBespokeHuman ? FLinearColor(1.f, 1.f, 1.f) : FLinearColor(0.58f, 0.36f, 0.28f);
        SetActorScale3D(FVector(1.95f));
        break;
    }
    if (GetCharacterMovement()) GetCharacterMovement()->MaxWalkSpeed = Speed;
    LifeFraction = 1.f;
    for (UMaterialInstanceDynamic* M : Coats) if (M) M->SetVectorParameterValue(TEXT("Tint"), CoatTint);
    ApplyBossLook();
    ForceNetUpdate();
}

void AForgeTitan::OnRep_BossKind()
{
    ApplyBossLook();
}

void AForgeTitan::ApplyBossLook()
{
    USceneComponent* Base = GetRootComponent();
    if (!Base || GetNetMode() == NM_DedicatedServer) return;
    for (UStaticMeshComponent* P : BossArmor)
        if (IsValid(P)) P->DestroyComponent();
    BossArmor.Reset();

    auto AddArmor = [&](const TCHAR* Name, const FVector& Size, const FVector& At, const FRotator& Rot, UMaterialInterface* Mat, UStaticMesh* ShapeMesh = nullptr)
    {
        UStaticMeshComponent* C = FB::AddPart(this, Base, Name, Size, At, Mat, ShapeMesh);
        C->SetRelativeRotation(Rot);
        C->SetCastShadow(false);
        BossArmor.Add(C);
    };

    UMaterialInterface* ForgedIron = FB::MakeSurface(this, FLinearColor(0.068f, 0.062f, 0.058f), 0.f, 0.44f, 0.88f);
    UMaterialInterface* BurnishedBrass = FB::MakeSurface(this, FB::Brass * 0.82f, 0.f, 0.30f, 0.96f);
    UMaterialInterface* AgedCopper = FB::MakeSurface(this, FLinearColor(0.46f, 0.22f, 0.11f), 0.f, 0.36f, 0.90f);
    UStaticMesh* Bell = FBArt::Mesh(TEXT("SM_FB_Bell"));

    // Grounded human Rebuilder Overseer wears draped waxed leather/wool greatcoat cleanly (zero metal robot blocks or back bells).
    if (bMan) return;

    // Shared Tartarian furnace-grate breastplate ribs (fallback for old stone mesh)
    AddArmor(TEXT("BossCuirass"), FVector(28.f, 52.f, 40.f), FVector(16.f, 0.f, 18.f), FRotator::ZeroRotator, ForgedIron);
    for (int32 r = 0; r < 3; ++r)
        AddArmor(*FString::Printf(TEXT("BossRib%d"), r), FVector(32.f, 56.f, 4.5f), FVector(18.f, 0.f, 6.f + r * 12.f), FRotator::ZeroRotator, BurnishedBrass);

    if (BossKind == EFBGiantBoss::BellGiant)
    {
        // Belfry Giant: colossal Tartarian bronze bell suspended in an arched iron belfry frame behind its shoulders
        if (Bell)
            AddArmor(TEXT("BossGreatBell"), FVector(68.f), FVector(-30.f, 0.f, 62.f), FRotator(-14.f, 0.f, 0.f), BurnishedBrass, Bell);
        for (int32 s : { -1, 1 })
        {
            AddArmor(s < 0 ? TEXT("BelfryPostL") : TEXT("BelfryPostR"), FVector(9.f, 9.f, 76.f), FVector(-28.f, s * 34.f, 56.f), FRotator(-10.f, 0.f, 0.f), ForgedIron, FB::Cylinder());
            if (Bell)
                AddArmor(s < 0 ? TEXT("BelfryPaL") : TEXT("BelfryPaR"), FVector(28.f), FVector(2.f, s * 38.f, 40.f), FRotator(0.f, 0.f, s * 52.f), AgedCopper, Bell);
        }
        AddArmor(TEXT("BelfryCrossbeam"), FVector(11.f, 78.f, 10.f), FVector(-34.f, 0.f, 94.f), FRotator::ZeroRotator, BurnishedBrass);
        AddArmor(TEXT("BelfryMitre"), FVector(24.f), FVector(2.f, 0.f, 82.f), FRotator::ZeroRotator, BurnishedBrass, Bell ? Bell : FB::Cylinder());
    }
    else if (BossKind == EFBGiantBoss::IronColossus)
    {
        // Iron Colossus: heavy siege-dome pauldrons, twin furnace smokestacks, and a crested iron war-helm
        for (int32 s : { -1, 1 })
        {
            if (Bell)
                AddArmor(s < 0 ? TEXT("ColossusShoulderL") : TEXT("ColossusShoulderR"), FVector(38.f), FVector(0.f, s * 40.f, 44.f), FRotator(0.f, 0.f, s * 58.f), ForgedIron, Bell);
            AddArmor(s < 0 ? TEXT("ColossusStackL") : TEXT("ColossusStackR"), FVector(11.f, 11.f, 48.f), FVector(-22.f, s * 22.f, 68.f), FRotator(-14.f, 0.f, s * 8.f), ForgedIron, FB::Cylinder());
            AddArmor(s < 0 ? TEXT("ColossusStackRimL") : TEXT("ColossusStackRimR"), FVector(14.f, 14.f, 5.f), FVector(-27.f, s * 25.f, 90.f), FRotator(-14.f, 0.f, s * 8.f), BurnishedBrass, FB::Cylinder());
        }
        AddArmor(TEXT("ColossusVisor"), FVector(24.f, 30.f, 18.f), FVector(12.f, 0.f, 66.f), FRotator::ZeroRotator, ForgedIron);
        AddArmor(TEXT("ColossusCrest"), FVector(26.f, 6.f, 22.f), FVector(4.f, 0.f, 82.f), FRotator::ZeroRotator, BurnishedBrass);
    }
    else
    {
        // Forge Titan: copper-banded furnace pauldrons and forged solar helm visor
        for (int32 s : { -1, 1 })
        {
            if (Bell)
                AddArmor(s < 0 ? TEXT("TitanPauldronL") : TEXT("TitanPauldronR"), FVector(30.f), FVector(0.f, s * 36.f, 40.f), FRotator(0.f, 0.f, s * 55.f), AgedCopper, Bell);
        }
        AddArmor(TEXT("TitanCrown"), FVector(26.f, 26.f, 9.f), FVector(2.f, 0.f, 76.f), FRotator::ZeroRotator, BurnishedBrass, FB::Cylinder());
    }
}

void AForgeTitan::BeginPlay()
{
    Super::BeginPlay();
    State = HasAuthority() ? EHollowState::Chase : State;
    GetCharacterMovement()->MaxWalkSpeed = Speed;
    // Grounded human Rebuilder Overseer (STYLE_GUIDE 2026-12-16): skip floating sci-fi halo/shards when bMan is active!
    USceneComponent* Base = GetRootComponent();
    UStaticMesh* RingMesh = FBArt::Mesh(TEXT("SM_FB_ResonanceRing"));
    if (!RingMesh) return;
    RingUnit = FMath::Max(1.f, float(RingMesh->GetBounds().BoxExtent.X));
    if (!bMan)
    {
        HaloMaterial = FB::MakeSurface(this, FB::Brass * .55f, 0.f, .42f, 1.f);
        Halo = FB::AddPart(this, Base, TEXT("Corona"), FVector(8500.f / RingUnit),
            FVector(-26,0,52), HaloMaterial, RingMesh);
        Halo->SetRelativeRotation(FRotator(90,0,0));
        Halo->SetCastShadow(false);
        for (int32 i = -4; i <= 4; ++i)
        {
            const float Angle = FMath::DegreesToRadians(21.f*i);
            const FVector Axis(0,FMath::Sin(Angle),FMath::Cos(Angle));
            const FName Part(*FString::Printf(TEXT("SunShard%d"),i+4));
            auto* Shard = FB::AddPart(this,Base,Part,FVector(14,17, i%2 ? 32 : 54),
                FVector(-24,0,52) + 92*Axis,HaloMaterial,FBArt::Mesh(TEXT("SM_FB_AshShard")));
            Shard->SetRelativeRotation(FRotator(0,0,21.f*i));
            Shard->SetCastShadow(false);
        }
    }
    WaveMesh = FB::AddPart(this,Base,TEXT("Shockwave"),FVector(1),FVector(0,0,-85),
        FB::MakeGlow(this,FB::Orange,3.f),RingMesh);
    WaveMesh->SetCastShadow(false);
    WaveMesh->SetVisibility(false);
    ApplyBossLook();
    FB::Sound(this,TEXT("crack"),GetActorLocation());
}

void AForgeTitan::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AForgeTitan, BossKind);
    DOREPLIFETIME(AForgeTitan, LifeFraction);
    DOREPLIFETIME(AForgeTitan, MarkedSeat);
    DOREPLIFETIME(AForgeTitan, bPulse);
    DOREPLIFETIME(AForgeTitan, PulseAt);
    DOREPLIFETIME(AForgeTitan, Fans);
    DOREPLIFETIME(AForgeTitan, bForgeCountered);
    DOREPLIFETIME(AForgeTitan, Pulses);
}

float AForgeTitan::Clock() const
{
    const auto* GS = GetWorld()->GetGameState();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

float AForgeTitan::Radius() const
{
    return PulseAt < 0.f ? 0.f : FMath::Max(0.f, (Clock() - PulseAt) * ActivePulseSpeed());
}

void AForgeTitan::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!WaveMesh || !IsAlive()) return;
    const float R = Radius();
    WaveMesh->SetVisibility(R > 0 && R < 3000.f);
    if (R > 0) WaveMesh->SetWorldScale3D(FVector(R / RingUnit,R / RingUnit,.45f));
    const bool Warn = State == EHollowState::Windup;
    if (Halo) Halo->AddLocalRotation(FRotator(0,Dt*(Warn ? 100.f : 15.f),0));
}

void AForgeTitan::SummonEscorts()
{
    if (!HasAuthority() || bCalledEscorts) return;
    bCalledEscorts = true;
    FB::Sound(this, TEXT("release"), GetActorLocation(), 1.0f, 0.58f);   // deep bronze bell toll
    const int32 Count = PlayerCount >= 2 ? 2 : 1;
    for (int32 i = 0; i < Count; ++i)
    {
        const FVector Side = GetActorRightVector() * (i == 0 ? 420.f : -420.f);
        const FVector At = GetActorLocation() + Side + FVector(0.f, 0.f, 40.f);
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        // Co-op gets a towering Giant Brute escort; solo gets a Rebuilder Torchman escort.
        UClass* EscortClass = (PlayerCount >= 2 && i == 0) ? AFBGiant::StaticClass() : AHollow::StaticClass();
        if (AHollow* E = GetWorld()->SpawnActor<AHollow>(EscortClass, At, GetActorRotation(), Args))
        {
            E->Skill = 1;
            E->Alert();
            AFBFx::Burst(GetWorld(), At - FVector(0, 0, 70), 6, FB::Limestone, 140.f, .5f, 5.f, 300.f, 0.f);
        }
    }
}

bool AForgeTitan::TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By)
{
    if (!HasAuthority() || !By || !IsAlive()) return false;
    if (IsCracked())
    {
        if (!bMelee) return false;
        Break(true);
        if (auto* Hall = AFBHall::Get(GetWorld())) Hall->Credit(By);
        UE_LOG(LogFirebird,Display,TEXT("FB_TITAN %s released by P%d"), BossTitle(), By->PlayerIndex+1);
        return true;
    }
    // however strong the guns, you see both its attacks: no second half before the first fan, no fall before the first ring
    // A heavy blast after an early stomp used to skip the entire second phase.
    // Hold the existing last 15% through the Forge's first five-shot response.
    const bool ForgeGuard = BossKind == EFBGiantBoss::ForgeTitan && !bForgeCountered;
    const float Floor = MaxHp * (!Fans ? .55f : !Pulses || ForgeGuard ? .15f : 0.f);
    const bool FirstHalf = LifeFraction > .5f;
    Hp = FMath::Max(FMath::Min(Hp, Floor), Hp - Damage);
    LifeFraction = Hp/MaxHp;
    if (FirstHalf && ForgeCounterDue())
    {
        UE_LOG(LogFirebird,Display,TEXT("FB_TITAN forge phase II players=%d fans=%d rings=%d"),PlayerCount,Fans,Pulses);
        if (Pulses && State != EHollowState::Windup && PulseAt < 0.f)
        {
            bNextRing = false;
            Cooldown = .6f;
        }
    }
    Worn = uint8((1.f - LifeFraction) * 255.f);
    const FVector DirNorm = FromDir.IsNearlyZero() ? -GetActorForwardVector() : FromDir.GetSafeNormal();
    LastHitDir = DirNorm;
    LastHitForce = bMelee ? 920.f : 560.f;
    Multi_Hit(bMelee, HitAt.IsZero() ? GetActorLocation() - DirNorm.GetSafeNormal2D() * 90.f : HitAt, DirNorm, HitPart);
    if (Hp <= 0)
    {
        State = EHollowState::Cracked;
        PulseAt = -1.f;
        WindupT = 0;
        Multi_Cracked();
    }
    else if (LifeFraction <= .5f)
    {
        // An early slam against someone at its feet must not skip the bell toll.
        if (BossKind == EFBGiantBoss::BellGiant) SummonEscorts();
        if (!Pulses && !bPulse)
        {
            State = EHollowState::Chase;
            WindupT = 0;
            bNextRing = true;
            Cooldown = .6f;
            bPulse = true;
        }
    }
    ForceNetUpdate();
    return false;
}

void AForgeTitan::BeginAttack(bool bRing)
{
    bPulse = bRing;
    State = EHollowState::Windup;
    WindupT = 0;
    GetCharacterMovement()->StopMovementImmediately();
    ForceNetUpdate();
}

EFBAct AForgeTitan::CurrentAct(float& Pinned) const
{
    const EFBAct Act = Super::CurrentAct(Pinned);
    if (!bPulse || bMan) return Act;
    return Act == EFBAct::Windup ? EFBAct::Slam : Act == EFBAct::Throw ? EFBAct::Impact : Act;
}

void AForgeTitan::SweepPulse()
{
    const float R = Radius();
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        if (It->bDead || Passed.Contains(*It)) continue;
        const float D = FVector::Dist2D(GetActorLocation(),It->GetActorLocation());
        if (D > R || D < PrevRadius - 100.f) continue;
        Passed.Add(*It);
        const bool Jumped = It->GetCharacterMovement()->IsFalling() &&
            It->GetActorLocation().Z > GetActorLocation().Z - 184.f + 130.f;
        if (!Jumped) It->Hurt(BossKind == EFBGiantBoss::IronColossus ? 28.f : 24.f, GetActorLocation());
        UE_LOG(LogFirebird,Display,TEXT("FB_TITAN pulse P%d %s"), It->PlayerIndex+1, Jumped ? TEXT("jumped") : TEXT("hit"));
    }
    PrevRadius = R;
    if (R > 3000.f)
    {
        PulseAt = -1.f;
        bPulse = false;
        bNextRing = bEchoPending;
        Cooldown = bEchoPending ? .12f : .32f;
    }
}

void AForgeTitan::Think(float Dt)
{
    if (IsCracked()) return;
    if (PulseAt >= 0) { SweepPulse(); return; }
    if (State == EHollowState::Windup)
    {
        WindupT += Dt;
        if (WindupT < WindupTime) return;
        if (bPulse)
        {
            Passed.Reset();
            PrevRadius = 0;
            PulseAt = Clock();
            ++Pulses;
            // A pair starts only on a new phase-two slam. Never chain off the echo itself.
            bEchoPending = BossKind == EFBGiantBoss::IronColossus && LifeFraction <= .5f && !bEchoPending;
            bNextRing = false;
            if (BossKind == EFBGiantBoss::BellGiant) FB::Sound(this, TEXT("hollow_break"), GetActorLocation(), 1.f, 0.55f);
        }
        else
        {
            const FVector Origin = GetActorLocation() + GetActorForwardVector() * 102.f + FVector(0, 0, 56);
            const FVector Dir = (AimPoint - Origin).GetSafeNormal();
            if (BossKind == EFBGiantBoss::IronColossus)
            {
                // Wide 5-projectile arcing siege barrage: bouncing copper ArcCharges on flanks, heavy IronCobbles center
                for (int32 i = -2; i <= 2; ++i)
                {
                    const EFBProjectileKind PK = (FMath::Abs(i) == 2) ? EFBProjectileKind::ArcCharge : EFBProjectileKind::IronCobble;
                    const FVector V = AEmberProjectile::BallisticVelocity(Origin, AimPoint, 1120.f, PK).RotateAngleAxis(14.f * i, FVector::UpVector);
                    AEmberProjectile::LaunchKind(GetWorld(), Origin, V, this, 16.f, PK, false);
                }
            }
            else if (BossKind == EFBGiantBoss::BellGiant)
            {
                // Twin arcing Aether Flasks at marked player + bouncing ArcCharge at a second co-op teammate
                const FVector BaseV = AEmberProjectile::BallisticVelocity(Origin, AimPoint, 1280.f, EFBProjectileKind::AetherFlask);
                for (float Off : { -5.f, 5.f })
                    AEmberProjectile::LaunchKind(GetWorld(), Origin, BaseV.RotateAngleAxis(Off, FVector::UpVector), this, 16.f, EFBProjectileKind::AetherFlask, false);
                // A slower bouncing charge follows between the flasks. Keep moving after the first dodge.
                if (LifeFraction <= .5f)
                {
                    const FVector Charge = AEmberProjectile::BallisticVelocity(Origin, AimPoint, 940.f, EFBProjectileKind::ArcCharge);
                    AEmberProjectile::LaunchKind(GetWorld(), Origin, Charge, this, 14.f, EFBProjectileKind::ArcCharge, false);
                }
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                    if (!It->bDead && It->GetController() && It->PlayerIndex != MarkedSeat && Sees(*It))
                    {
                        const FVector V2 = AEmberProjectile::BallisticVelocity(Origin, It->GetActorLocation(), 1160.f, EFBProjectileKind::ArcCharge);
                        AEmberProjectile::LaunchKind(GetWorld(), Origin, V2, this, 14.f, EFBProjectileKind::ArcCharge, false);
                        break;
                    }
            }
            else
            {
                // Fill the gaps at half health, keeping the same outer dodge lanes.
                const FVector BaseV = AEmberProjectile::BallisticVelocity(Origin, AimPoint, 1120.f, EFBProjectileKind::Brand);
                const int32 EachSide = LifeFraction <= .5f ? 2 : 1;
                if (ForgeCounterDue())
                {
                    bForgeCountered = true;
                    UE_LOG(LogFirebird,Display,TEXT("FB_TITAN forge counter P%d shots=5"),MarkedSeat+1);
                }
                for (int32 i = -EachSide; i <= EachSide; ++i)
                    AEmberProjectile::LaunchKind(GetWorld(), Origin, BaseV.RotateAngleAxis(19.f * i / EachSide, FVector::UpVector), this, 15.f, EFBProjectileKind::Brand, false);
            }
            ++Fans;
            // A longer fight should still be winnable after a player runs dry.
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                if (!It->bDead && It->Sparks < 6) It->Sparks = 6;
            bNextRing = LifeFraction <= .5f;
        }
        WindupT = 0;
        State = EHollowState::Chase;
        Cooldown = BossKind == EFBGiantBoss::BellGiant ? 1.15f : 1.30f;
        ForceNetUpdate();
        return;
    }
    Cooldown -= Dt;
    AFirebirdCharacter* Target = nullptr;
    int32 Best = 100;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        if (It->bDead || !It->GetController()) continue;
        const int32 Rank = (It->PlayerIndex+4-NextSeat)%4 + (Sees(*It) ? 0 : 4);
        if (Rank < Best) { Best = Rank; Target = *It; }
    }
    if (!Target) return;
    const FVector To = Target->GetActorLocation()-GetActorLocation();
    const bool bGoing = To.Size2D() > 1350.f || Best >= 4;
    if (bGoing) Go(Target->GetActorLocation(), Dt);
    Face(Best >= 4 && bGoing ? Heading.Rotation().Yaw : To.Rotation().Yaw, Dt, 5.f);
    // stand at its feet and it slams sooner: jump the wave
    CrowdT = To.Size2D() < 480.f ? CrowdT + Dt : FMath::Max(0.f, CrowdT - Dt);
    if (CrowdT > (BossKind == EFBGiantBoss::IronColossus ? 1.7f : 2.2f)) { bNextRing = true; CrowdT = -5.f; }
    if (ForgeCounterDue() && Pulses > 0) bNextRing = false;
    if (bHoldFire || Cooldown > 0 || (!bNextRing && Best>=4)) return;
    MarkedSeat = bNextRing ? -1 : Target->PlayerIndex;
    if (!bNextRing) NextSeat = (MarkedSeat+1)%4;
    // it swings at where you are heading, not where you stood
    AimPoint = Target->GetActorLocation() + Target->GetVelocity().GetClampedToMaxSize2D(700.f) * FVector(1, 1, 0) * (LifeFraction <= .5f ? .75f : .45f);
    BeginAttack(bNextRing);
}
