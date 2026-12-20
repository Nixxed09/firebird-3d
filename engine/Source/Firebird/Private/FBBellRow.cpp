#include "FBBellRow.h"
#include "EmberProjectile.h"
#include "FBAudio.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "Components/LightComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

void AFBWickman::BeginPlay()
{
    MaxHp = 80.f;
    CrackBelow = 18.f;
    CrackTime = 3.5f;
    Speed = 242.f;
    WindupTime = 1.45f;
    EmberSpeed = 1350.f;
    CoatTint = FLinearColor(.86f, .13f, .052f);
    Super::BeginPlay();
    Alert();
    AttackCooldown = 1.6f;
}

FFBBody AFBWickman::Body() const
{
    FFBBody B = Super::Body();
    if (B.bMan)
    {
        B.Mesh = TEXT("SK_FB_Torchman");
        B.Clips = TEXT("Torchman");
        B.Glow = FLinearColor(1.f, .46f, .09f);
        B.Coals = .7f;
    }
    return B;
}

bool AFBWickman::TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By)
{
    // The base ember burst normally deals at least 22. A late parry must
    // still open the release window, even after several earlier hits.
    if (HitPart == TEXT("ember") && bInterrupted) Damage = FMath::Min(Damage, FMath::Max(0.f, Hp - 1.f));
    return Super::TakeHit(Damage, FromDir, bMelee, By);
}

bool AFBWickman::TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By)
{
    const bool bParry = HoldsEmber() && Hit.BoneName == TEXT("ember");
    if (bParry)
    {
        // A live coal is the high-risk shortcut. Leave enough life for a real release.
        Damage = FMath::Max(Damage, Hp - CrackBelow);
        bInterrupted = true;
    }
    const bool bResult = Super::TakeShot(Damage, Hit, Dir, By);
    if (bParry && IsCracked()) FB::Sound2D(this, TEXT("caster_close"), .85f, .68f);
    if (State == EHollowState::Chase)
    {
        // Take the impulse, plant the injured foot, then cut across the next sight line.
        Replant = Hit.BoneName == TEXT("leg") ? .44f : .19f;
        Side = GetActorLocation().Y > 0 ? -1.f : 1.f;
    }
    return bResult;
}

void AFBWickman::Think(float Dt)
{
    if (IsCracked())
    {
        Super::Think(Dt);
        if (!IsCracked()) bInterrupted = false;
        return;
    }
    FFBSense S;
    if (!Sense(S, Dt)) return;
    if (State == EHollowState::Windup)
    {
        WindupT += Dt;
        if (!bCommitted)
        {
            Face(S.Dir.Rotation().Yaw, Dt, 10.f);
            if (S.bSees)
                Target = S.P->GetActorLocation() + FVector(0, 0, 26)
                    + (S.P->GetVelocity() * .22f).GetClampedToMaxSize(105.f);
            if (WindupT >= WindupTime - .42f)
            {
                bCommitted = true;
                FB::Sound(this, TEXT("caster_open"), EmberHand(), .78f, .72f);
            }
        }
        if (WindupT < WindupTime) return;
        const FVector From = EmberHand();
        const auto Brand = EFBProjectileKind::Brand;
        const FVector Velocity = AEmberProjectile::BallisticVelocity(From, Target, EmberSpeed, Brand);
        AEmberProjectile::LaunchKind(GetWorld(), From, Velocity, this, 32.f, Brand);
        ++Throws;
        State = EHollowState::Chase;
        WindupT = 0.f;
        AttackCooldown = 1.32f;
        Replant = .28f;
        Side = GetActorLocation().Y > 0 ? -1.f : 1.f;
        return;
    }
    Face(S.Dir.Rotation().Yaw, Dt, 8.f);
    AttackCooldown -= Dt;
    Replant -= Dt;
    if (Replant > 0.f) return;
    if (!S.bSees) { Go(S.Known->At, Dt); return; }
    if (AttackCooldown <= 0.f && !bHoldFire)
    {
        WindupTime = Throws == 0 ? 1.45f : 1.12f;
        bCommitted = false;
        Target = S.P->GetActorLocation();
        BeginWindup();
        return;
    }
    if (Throws == 0 && Hp == MaxHp) Go(FVector(38, 0, 100), Dt, .68f);
    else
    {
        const FVector Way = FVector::CrossProduct(S.Dir, FVector::UpVector) * Side;
        const float Press = S.Dist > 710.f ? .62f : S.Dist < 360.f ? -.88f : 0.f;
        if (!Sidle((Way + Press * S.Dir).GetSafeNormal2D(), .94f)) Side *= -1;
    }
}

AFBBellRow::AFBBellRow()
{
    PrimaryActorTick.bCanEverTick = true;
}

AFBBellRow* AFBBellRow::Get(UWorld* World)
{
    if (World && World->GetMapName().EndsWith(TEXT("L_TownRow")))
        for (TActorIterator<AFBBellRow> It(World); It; ++It) return *It;
    return nullptr;
}

void AFBBellRow::BeginPlay()
{
    Super::BeginPlay();
    for (int32 I = 0; I < 3; ++I)
    {
        TArray<AActor*> Pair;
        UGameplayStatics::GetAllActorsWithTag(this, FName(*FString::Printf(TEXT("Relit%d"), I)), Pair);
        for (AActor* Lamp : Pair) Lamps.Add(Lamp);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_ROW lantern parts %d"), Lamps.Num());
}

void AFBBellRow::SetLights(int32 Dark)
{
    if (Dark == Banked) return;
    Banked = Dark;
    const FName Tag(*FString::Printf(TEXT("Relit%d"), Dark));
    for (AActor* A : Lamps)
    {
        const bool bOff = A->ActorHasTag(Tag);
        A->SetActorHiddenInGame(bOff);
        if (ULightComponent* L = A->FindComponentByClass<ULightComponent>()) L->SetVisibility(!bOff);
    }
}

void AFBBellRow::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* P = Cast<AFirebirdCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
    if (!P) return;
    if (Victory > 0.f) { Victory += Dt; return; }
    if (P->bDead)
    {
        if (IsValid(Wickman)) Wickman->Destroy();
        bRetry = true;
        return;
    }
    if (bRetry || !Wickman)
    {
        Shots = 0;
        Elapsed = 0.f;
        bRetry = false;
        SetLights(INDEX_NONE);
        Wickman = GetWorld()->SpawnActor<AFBWickman>(FVector(350, 0, 112), FRotator(0, 180, 0));
        // Read the new throw phase in the frame in which he raises the torch.
        if (Wickman) AddTickPrerequisiteActor(Wickman);
        return;
    }
    Elapsed += Dt;
    if (!Wickman->IsAlive())
    {
        Victory = Dt;
        bReleased = P->Releases > 0;
        bParried = Wickman->bInterrupted;
        SetLights(INDEX_NONE);
        FB::Sound(this, TEXT("release"), FVector(1020, 80, 240), .8f, .65f);
        return;
    }
    SetLights(Wickman->HoldsEmber() ? 2 - (Wickman->Throws % 3) : INDEX_NONE);
}
