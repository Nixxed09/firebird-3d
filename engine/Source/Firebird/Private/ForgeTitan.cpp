#include "ForgeTitan.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FBHall.h"
#include "FBArt.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "EmberProjectile.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

AForgeTitan::AForgeTitan()
{
    ShellTint = FLinearColor(.045f, .036f, .031f);   // near basalt, so the furnace and the gold read
    Skill = 1;
    ZoneBulk = 1.35f;
    WindupTime = 1.25f;
    bAlwaysRelevant = true;
}

void AForgeTitan::BeginPlay()
{
    Super::BeginPlay();
    State = HasAuthority() ? EHollowState::Chase : State;
    GetCharacterMovement()->MaxWalkSpeed = 145.f;
    // its red core light sits on the floor in front of its feet: the pool on the ground is the warning,
    // and the body keeps its basalt instead of being lit pink from inside
    if (Core) Core->SetRelativeLocation(FVector(GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 90.f, 0.f, 25.f - GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));
    // A broken solar crown and orbiting shards distinguish the Titan even in silhouette.
    USceneComponent* Base = GetRootComponent();
    UStaticMesh* Ring = FBArt::Mesh(TEXT("SM_FB_ResonanceRing"));
    if (!Ring) return;
    RingUnit = FMath::Max(1.f, float(Ring->GetBounds().BoxExtent.X));
    HaloMaterial = FB::MakeGlow(this, FB::Orange, 3.f);
    Halo = FB::AddPart(this, Base, TEXT("Corona"), FVector(8500.f / RingUnit),
        FVector(-26,0,52), HaloMaterial, Ring);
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
    WaveMesh = FB::AddPart(this,Base,TEXT("Shockwave"),FVector(1),FVector(0,0,-85),
        FB::MakeGlow(this,FB::Crimson,5.f),Ring);
    WaveMesh->SetCastShadow(false);
    WaveMesh->SetVisibility(false);
    FB::Sound(this,TEXT("crack"),GetActorLocation());
}

void AForgeTitan::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AForgeTitan, LifeFraction);
    DOREPLIFETIME(AForgeTitan, MarkedSeat);
    DOREPLIFETIME(AForgeTitan, bPulse);
    DOREPLIFETIME(AForgeTitan, PulseAt);
    DOREPLIFETIME(AForgeTitan, Fans);
    DOREPLIFETIME(AForgeTitan, Pulses);
}

float AForgeTitan::Clock() const
{
    const auto* GS = GetWorld()->GetGameState();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

float AForgeTitan::Radius() const
{
    return PulseAt < 0.f ? 0.f : FMath::Max(0.f,(Clock()-PulseAt)*PulseSpeed);
}

void AForgeTitan::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!WaveMesh || !IsAlive()) return;
    const float R = Radius();
    WaveMesh->SetVisibility(R > 0 && R < 3000.f);
    if (R > 0) WaveMesh->SetWorldScale3D(FVector(R / RingUnit,R / RingUnit,.45f));
    const bool Warn = State == EHollowState::Windup;
    HaloMaterial->SetVectorParameterValue(TEXT("Color"), IsCracked() ? FB::Amber : bPulse ? FB::Crimson : FB::Orange);
    HaloMaterial->SetScalarParameterValue(TEXT("Emissive"), Warn ? 2.f + 6.f*WindupT/WindupTime : 1.7f);
    Halo->AddLocalRotation(FRotator(0,Dt*(Warn ? 100.f : 15.f),0));
    if (Core) Core->SetIntensity(Core->Intensity * .4f);   // Draw sets it each frame for a man-sized Hollow; the Titan's is a floor glow
}

bool AForgeTitan::TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By)
{
    if (!HasAuthority() || !By || !IsAlive()) return false;
    if (IsCracked())
    {
        if (!bMelee) return false;
        Break(true);
        if (auto* Hall = AFBHall::Get(GetWorld())) Hall->Credit(By);
        UE_LOG(LogFirebird,Display,TEXT("FB_TITAN released by P%d"),By->PlayerIndex+1);
        return true;
    }
    // however strong the guns, you see both its attacks: no second half before the first fan, no fall before the first ring
    const float Floor = MaxHp * (!Fans ? .55f : !Pulses ? .15f : 0.f);
    Hp = FMath::Max(FMath::Min(Hp, Floor), Hp - Damage);
    LifeFraction = Hp/MaxHp;
    Worn = uint8((1.f - LifeFraction) * 255.f);
    Multi_Hit(bMelee, HitAt.IsZero() ? GetActorLocation() - FromDir.GetSafeNormal2D() * 90.f : HitAt, FromDir.GetSafeNormal());
    if (Hp <= 0)
    {
        State = EHollowState::Cracked;
        PulseAt = -1.f;
        WindupT = 0;
        Multi_Cracked();
    }
    else if (LifeFraction <= .5f && !Pulses && !bPulse)
    {
        State = EHollowState::Chase;
        WindupT = 0;
        bNextRing = true;
        Cooldown = .8f;
        bPulse = true;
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
    if (!bPulse) return Act;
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
        if (!Jumped) It->Hurt(18.f,GetActorLocation());
        UE_LOG(LogFirebird,Display,TEXT("FB_TITAN pulse P%d %s"), It->PlayerIndex+1, Jumped ? TEXT("jumped") : TEXT("hit"));
    }
    PrevRadius = R;
    if (R > 3000.f) { PulseAt = -1.f; bPulse = false; Cooldown = .5f; }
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
            bNextRing = false;
        }
        else
        {
            const FVector Origin = GetActorLocation() + GetActorForwardVector()*92.f + FVector(0,0,48);
            const FVector Dir = (AimPoint-Origin).GetSafeNormal();
            for (int32 i=-1; i<=1; ++i)
                AEmberProjectile::Launch(GetWorld(),Origin,Dir.RotateAngleAxis(21.f*i,FVector::UpVector)*1050.f,this,12.f);
            ++Fans;
            // A longer fight should still be winnable after a player runs dry.
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                if (!It->bDead && It->Sparks < 6) It->Sparks = 6;
            bNextRing = LifeFraction <= .5f;
        }
        WindupT = 0;
        State = EHollowState::Chase;
        Cooldown = 1.65f;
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
    if (CrowdT > 2.2f) { bNextRing = true; CrowdT = -5.f; }
    if (bHoldFire || Cooldown > 0 || (!bNextRing && Best>=4)) return;
    MarkedSeat = bNextRing ? -1 : Target->PlayerIndex;
    if (!bNextRing) NextSeat = (MarkedSeat+1)%4;
    // it swings at where you are heading, not where you stood
    AimPoint = Target->GetActorLocation() + Target->GetVelocity().GetClampedToMaxSize2D(700.f) * FVector(1, 1, 0) * (LifeFraction <= .5f ? .75f : .45f);
    BeginAttack(bNextRing);
}
