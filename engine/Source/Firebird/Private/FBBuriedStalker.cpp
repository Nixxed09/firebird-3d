#include "FBBuriedStalker.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "FBHudStyle.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBWeaponPickup.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"

AFBBuriedStalker::AFBBuriedStalker()
{
    // Near-unstoppable apex vault stalker: heavy fire/Bell blasts stagger it to buy escape seconds,
    // rather than turning the horror floor into a routine arcade shootout.
    MaxHp = Hp = 950.f;
    CrackBelow = 0.f;
    Speed = 290.f;
    WakeRange = 4600.f;
    ZoneBulk = 1.28f;
    ShellTint = FLinearColor(0.03f, 0.032f, 0.036f);
    CoatTint = FLinearColor(0.14f, 0.145f, 0.16f);   // drenched midnight oiled-linen silhouette
    SetActorScale3D(FVector(1.06f, 1.06f, 1.48f));   // gaunt, towering ~2.75 m silhouette
}

void AFBBuriedStalker::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBBuriedStalker, StalkerPhase);
    DOREPLIFETIME(AFBBuriedStalker, Alertness);
    DOREPLIFETIME(AFBBuriedStalker, TakenRescueLeft);
    DOREPLIFETIME(AFBBuriedStalker, TakenVictim);
}

FFBBody AFBBuriedStalker::Body() const
{
    // Locked per Nix Studio verdict (2026-12-18: NO on smooth egg-head BuriedStalker sculpt;
    // Phoenix "money" lock on dark drenched oiled-leather hooded silhouette SK_FB_Torchman).
    // Never swap onto SK_FB_BuriedStalker; keep this gaunt hooded leather figure in the dark!
    if (MenMade())
    {
        FFBBody B;
        B.Mesh = TEXT("SK_FB_Torchman");
        B.Clips = TEXT("Torchman");
        B.Glow = FLinearColor(0.62f, 0.72f, 0.78f);
        B.FwdMetres = 2.27f;
        B.SideMetres = 2.13f;
        B.Folder = TEXT("/Game/FirebirdMen");
        B.bMan = true;
        return B;
    }
    return FFBBody{ TEXT("SK_FB_Husk"), TEXT("Husk"), FLinearColor(0.55f, 0.65f, 0.72f), 2.f, 1.24f };
}

EFBAct AFBBuriedStalker::CurrentAct(float& Pinned) const
{
    Pinned = -1.f;
    if (StaggerT > 0.f) return EFBAct::Cracked;
    if (StalkerPhase == EFBStalkerPhase::Dragging) return EFBAct::Windup;
    return EFBAct::Move;
}

void AFBBuriedStalker::BeginPlay()
{
    Super::BeginPlay();
    HomeAnchor = GetActorLocation();
    GetCharacterMovement()->MaxWalkSpeed = Speed;
    // Strip any bright glow on the stalker so it melts into marble shadow until dangerously close
    TArray<UPointLightComponent*> Lights;
    GetComponents<UPointLightComponent>(Lights);
    for (UPointLightComponent* L : Lights)
    {
        if (L) L->SetIntensity(0.f);
    }
    // Stock & cache the Forbidden Relic weapon pickup on the Sunken Vault altar (Epic tier temptation!)
    if (HasAuthority())
    {
        if (UWorld* W = GetWorld())
        {
            for (TActorIterator<AFBWeaponPickup> It(W); It; ++It)
            {
                if (IsValid(*It) && IsInsideVault(It->GetActorLocation()))
                {
                    It->Fill(3, 3);
                    AltarRelic = *It;
                    break;
                }
            }
        }
    }
    CacheVaultLights();
}

void AFBBuriedStalker::TriggerRelicTwist()
{
    if (bRelicTaken) return;
    bRelicTaken = true;
    Alertness = 1.f;
    StalkerPhase = EFBStalkerPhase::Hunting;
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT sunken_vault_relic_taken"));
    FB::Sound2D(this, TEXT("bell"), 0.95f, 0.30f);
    FB::Sound2D(this, TEXT("release"), 0.85f, 0.36f);
    if (UWorld* W = GetWorld())
    {
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
        {
            if (IsValid(*It) && IsInsideVault(It->GetActorLocation()))
            {
                if (APlayerController* PC = Cast<APlayerController>(It->GetController()))
                {
                    if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                    {
                        Hud->Say(TEXT("THE VAULT WOKE  •  RUN FOR THE STAIRS!"), 4.6f, FBUI::Blood);
                    }
                }
            }
        }
    }
}

void AFBBuriedStalker::CacheVaultLights()
{
    VaultLights.Reset();
    UWorld* W = GetWorld();
    if (!W) return;
    int32 Idx = 0;
    for (TActorIterator<APointLight> It(W); It; ++It)
    {
        if (!IsValid(*It) || !It->PointLightComponent) continue;
        const FVector Loc = It->GetActorLocation();
        if (Loc.Y < VaultMaxY + 120.f && Loc.Z < VaultMaxZ + 420.f)
        {
            FVaultLightRef Ref;
            Ref.Light = It->PointLightComponent;
            Ref.BaseIntensity = It->PointLightComponent->Intensity;
            Ref.Phase = float(++Idx) * 1.93f;
            VaultLights.Add(Ref);
        }
    }
}

void AFBBuriedStalker::UpdateVaultFlicker(float Dt)
{
    FlickerClock += Dt;
    if (VaultLights.IsEmpty()) return;
    const FVector MyLoc = GetActorLocation();
    const bool bHunting = (StalkerPhase == EFBStalkerPhase::Hunting || StalkerPhase == EFBStalkerPhase::Dragging);
    for (const FVaultLightRef& Ref : VaultLights)
    {
        UPointLightComponent* LC = Ref.Light.Get();
        if (!IsValid(LC)) continue;
        const float Dist = FVector::Dist(MyLoc, LC->GetComponentLocation());
        const float Prox = FMath::Clamp(1.f - (Dist - 220.f) / 1350.f, 0.f, 1.f);
        float Mult = 1.f;
        if (bRelicTaken)
        {
            // U2 Twist: grabbing the Altar Relic plunges the vault into violent dying-bulb blackout!
            const float Wave1 = FMath::Sin(FlickerClock * 26.f + Ref.Phase);
            const float Wave2 = FMath::Sin(FlickerClock * 41.f + Ref.Phase * 1.7f);
            Mult = (Wave1 * Wave2 > 0.25f) ? 0.06f : 0.24f;
        }
        else if (Alertness > 0.18f || Prox > 0.25f)
        {
            const float Wave1 = FMath::Sin(FlickerClock * (7.5f + Alertness * 14.f) + Ref.Phase);
            const float Wave2 = FMath::Sin(FlickerClock * 23.f + Ref.Phase * 2.7f);
            const float Sputter = (Wave1 * Wave2 > 0.42f) ? 0.14f : (0.55f + 0.45f * (0.5f + 0.5f * Wave1));
            const float Amt = FMath::Clamp(Alertness * 0.65f + Prox * 0.55f + (bHunting ? 0.25f : 0.f), 0.f, 1.f);
            Mult = FMath::Lerp(1.f, Sputter, Amt);
        }
        LC->SetIntensity(Ref.BaseIntensity * Mult);
    }
}

int32 AFBBuriedStalker::CountLivingPlayers() const
{
    int32 Count = 0;
    if (UWorld* W = GetWorld())
    {
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
        {
            if (IsValid(*It) && !It->bDead) ++Count;
        }
    }
    return Count;
}

void AFBBuriedStalker::TriggerNoiseSpike(const FVector& At, float Amount)
{
    if (!HasAuthority() || !IsInsideVault(At)) return;
    Alertness = FMath::Clamp(Alertness + Amount, 0.f, 1.f);
}

bool AFBBuriedStalker::TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By)
{
    if (!HasAuthority()) return false;
    // Shooting or Bell-blasting it staggers it for 2.2 s so you can break away up the stairs (or rescue a taken friend!)
    if (Damage >= 22.f || bMelee)
    {
        StaggerT = FMath::Max(StaggerT, bMelee ? 2.6f : 1.6f);
        FB::Sound(this, TEXT("release"), GetActorLocation(), 0.7f, 0.42f);
        if (AFirebirdCharacter* V = TakenVictim.Get())
        {
            V->VaultTakenT = 0.f;
            V->VaultRescueRemaining = 0.f;
            TakenVictim.Reset();
            TakenRescueLeft = 0.f;
            StalkerPhase = EFBStalkerPhase::Stalking;
        }
    }
    // Keep it terrifyingly durable — never casually killed in one clip, only driven back temporarily
    Hp = FMath::Max(MaxHp * 0.35f, Hp - Damage * 0.25f);
    Alertness = 1.f;
    return false;
}

bool AFBBuriedStalker::TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By)
{
    // This variant bypasses AHollow::TakeHit and owns its stagger rules.
    if (HasAuthority() && IsAlive()) Multi_Hit(false, Hit.ImpactPoint, Dir.GetSafeNormal(), Hit.BoneName);
    return TakeHit(Damage, Dir, false, By);
}

void AFBBuriedStalker::SpawnFallenLantern(const FVector& At)
{
    UWorld* W = GetWorld();
    if (!W) return;
    // Leave a quiet pale moon-quartz fallen lantern on the wet black marble where you were taken
    AStaticMeshActor* Lamp = W->SpawnActor<AStaticMeshActor>(At + FVector(0.f, 0.f, -68.f), FRotator(0.f, 0.f, 78.f));
    if (!Lamp) return;
    if (UStaticMesh* LanternMesh = FBArt::Mesh(TEXT("SM_FB_Lantern")))
    {
        Lamp->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
        Lamp->GetStaticMeshComponent()->SetStaticMesh(LanternMesh);
        Lamp->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Lamp->SetActorScale3D(FVector(0.85f));
    }
    UPointLightComponent* Glow = NewObject<UPointLightComponent>(Lamp);
    if (Glow)
    {
        Glow->SetupAttachment(Lamp->GetRootComponent());
        Glow->RegisterComponent();
        Glow->SetIntensity(24.f);
        Glow->SetLightColor(FLinearColor(0.82f, 0.88f, 0.94f));
        Glow->SetAttenuationRadius(520.f);
    }
    Lamp->SetLifeSpan(120.f);
}

void AFBBuriedStalker::CompleteSoloTake(AFirebirdCharacter* Victim)
{
    if (!Victim || !HasAuthority()) return;
    ++TakesCount;
    const FVector DropAt = Victim->GetActorLocation();
    SpawnFallenLantern(DropAt);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT stalker_taken P%d at=(%.0f,%.0f,%.0f)"),
        Victim->PlayerIndex + 1, DropAt.X, DropAt.Y, DropAt.Z);
    Victim->VaultTakenT = 0.f;
    Victim->VaultDread = 0.f;
    Victim->VaultRescueRemaining = 0.f;
    Victim->Hurt(9999.f, GetActorLocation());
    TakenVictim.Reset();
    TakenRescueLeft = 0.f;
    Alertness = 0.15f;
    StalkerPhase = EFBStalkerPhase::Lurking;
    SetActorLocation(HomeAnchor, false, nullptr, ETeleportType::TeleportPhysics);
}

void AFBBuriedStalker::UpdateVictimDrag(float Dt)
{
    AFirebirdCharacter* Victim = TakenVictim.Get();
    if (!IsValid(Victim) || Victim->bDead)
    {
        TakenVictim.Reset();
        TakenRescueLeft = 0.f;
        StalkerPhase = EFBStalkerPhase::Lurking;
        return;
    }

    const int32 Living = CountLivingPlayers();
    if (StalkerPhase == EFBStalkerPhase::Dragging)
    {
        DragElapsed += Dt;
        const float Frac = FMath::Clamp(DragElapsed / 1.65f, 0.f, 1.f);
        const FVector PullTo = FMath::Lerp(DragStartPos, TakenAlcove, Frac * 0.85f);
        const FVector StalkPos = PullTo + (TakenAlcove - DragStartPos).GetSafeNormal2D() * 95.f;
        SetActorLocation(FVector(StalkPos.X, StalkPos.Y, GetActorLocation().Z), false, nullptr, ETeleportType::TeleportPhysics);
        Victim->Client_SendTo(PullTo, (GetActorLocation() - PullTo).Rotation().Yaw);
        Victim->VaultTakenT = Frac;
        Victim->VaultDread = 1.f;

        if (DragElapsed >= 1.65f)
        {
            if (Living <= 1)
            {
                CompleteSoloTake(Victim);
            }
            else
            {
                // Co-op: pin victim in the Taken Alcove with a 20 s squad rescue window!
                StalkerPhase = EFBStalkerPhase::GuardingTaken;
                TakenRescueLeft = 20.f;
                Victim->Client_SendTo(TakenAlcove, 0.f);
                Victim->VaultRescueRemaining = TakenRescueLeft;
                Victim->Server_Ping(TakenAlcove, TEXT("TAKEN! RESCUE"), true);
                FB::Sound(this, TEXT("release"), TakenAlcove, 1.0f, 0.36f);
            }
        }
        return;
    }

    if (StalkerPhase == EFBStalkerPhase::GuardingTaken)
    {
        TakenRescueLeft = FMath::Max(0.f, TakenRescueLeft - Dt);
        Victim->VaultRescueRemaining = TakenRescueLeft;
        Victim->VaultTakenT = 0.72f;
        Victim->VaultDread = 1.f;
        // Check if any teammate reached the Taken Alcove to pull them free
        if (UWorld* W = GetWorld())
        {
            for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
            {
                if (*It != Victim && IsValid(*It) && !It->bDead &&
                    FVector::Dist(It->GetActorLocation(), Victim->GetActorLocation()) < 220.f)
                {
                    Victim->VaultTakenT = 0.f;
                    Victim->VaultRescueRemaining = 0.f;
                    TakenVictim.Reset();
                    TakenRescueLeft = 0.f;
                    StaggerT = 3.2f;
                    StalkerPhase = EFBStalkerPhase::Stalking;
                    FB::Sound(this, TEXT("release"), Victim->GetActorLocation(), 0.85f, 1.25f);
                    return;
                }
            }
        }
        if (TakenRescueLeft <= 0.f)
        {
            CompleteSoloTake(Victim);
        }
    }
}

void AFBBuriedStalker::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    UpdateVaultFlicker(DeltaSeconds);
    // Client + Listen-Server HUD dread update for whichever local player is inside the voluntary Sunken Vault
    UWorld* W = GetWorld();
    if (!W) return;
    for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
    {
        AFirebirdCharacter* P = *It;
        if (!IsValid(P) || P->bDead) continue;
        const FVector Loc = P->GetActorLocation();
        if (!IsInsideVault(Loc))
        {
            P->VaultDread = FMath::Max(0.f, P->VaultDread - DeltaSeconds * 1.4f);
            if (TakenVictim.Get() != P)
            {
                P->VaultTakenT = FMath::Max(0.f, P->VaultTakenT - DeltaSeconds * 2.f);
                P->VaultRescueRemaining = 0.f;
            }
            continue;
        }
        // Depth dread gradient: descending past -1480 -> -2040 builds ambient dread even before the Stalker closes in
        const float Depth01 = FMath::Clamp((-1380.f - Loc.Z) / 660.f, 0.f, 1.f);
        const float Dist = FVector::Dist(Loc, GetActorLocation());
        const float Prox01 = FMath::Clamp(1.f - (Dist - 220.f) / 1700.f, 0.f, 1.f);
        const float TargetDread = FMath::Clamp(Depth01 * 0.42f + Prox01 * 0.48f + Alertness * 0.35f, 0.f, 1.f);
        P->VaultDread = FMath::FInterpTo(P->VaultDread, TargetDread, DeltaSeconds, 2.2f);
    }
}

void AFBBuriedStalker::Think(float Dt)
{
    if (!HasAuthority()) return;
    if (StaggerT > 0.f)
    {
        StaggerT = FMath::Max(0.f, StaggerT - Dt);
        GetCharacterMovement()->StopMovementImmediately();
        return;
    }

    if (StalkerPhase == EFBStalkerPhase::Dragging || StalkerPhase == EFBStalkerPhase::GuardingTaken)
    {
        UpdateVictimDrag(Dt);
        return;
    }

    // U2 Twist beat: grabbing the Forbidden Relic from the altar instantly wakes the vault!
    if (!bRelicTaken && AltarRelic.IsValid() && !AltarRelic->IsReady())
    {
        TriggerRelicTwist();
    }

    // Find the deepest living player currently inside the voluntary Sunken Vault
    UWorld* W = GetWorld();
    AFirebirdCharacter* Target = nullptr;
    float BestScore = -1e9f;
    if (W)
    {
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
        {
            AFirebirdCharacter* P = *It;
            if (!IsValid(P) || P->bDead) continue;
            if (!IsInsideVault(P->GetActorLocation())) continue;
            const float DepthScore = -P->GetActorLocation().Z - FVector::Dist(GetActorLocation(), P->GetActorLocation()) * 0.25f;
            if (DepthScore > BestScore)
            {
                BestScore = DepthScore;
                Target = P;
            }
        }
    }

    // Nobody down here — retreat silently into the deep shadows and let dread reset
    if (!Target)
    {
        Alertness = FMath::Max(0.f, Alertness - Dt * 0.22f);
        StalkerPhase = EFBStalkerPhase::Lurking;
        const FVector ToHome = HomeAnchor - GetActorLocation();
        if (ToHome.Size2D() > 140.f)
        {
            GetCharacterMovement()->MaxWalkSpeed = 240.f;
            AddMovementInput(ToHome.GetSafeNormal2D(), 1.f);
        }
        return;
    }

    const FVector PLoc = Target->GetActorLocation();
    const FVector MyLoc = GetActorLocation();
    const float Dist = FVector::Dist2D(MyLoc, PLoc);
    const float PSpeed = Target->HorizontalSpeed();
    const bool bDeepFloor = PLoc.Z < -1820.f;

    // Sound & lingering exposure escalation ("you don't last long down there")
    float Rate = bDeepFloor ? 0.14f : 0.055f;
    if (PSpeed > 720.f) Rate += 0.22f;          // sprinting splashes loudly in the black water
    else if (PSpeed > 260.f) Rate += 0.09f;     // brisk footsteps
    if (Target->bSliding) Rate += 0.28f;
    if (Target->GetBodyShotSerial() != (uint32)LastVictimShotCheck)
    {
        LastVictimShotCheck = (float)Target->GetBodyShotSerial();
        Alertness = FMath::Min(1.f, Alertness + 0.50f);   // gunfire echoes down the marble vault!
    }
    Alertness = FMath::Clamp(Alertness + Rate * Dt, 0.f, 1.f);

    // Periodic 3D dread audio cues coming from behind marble columns & shadowed flanks
    DreadPulseT -= Dt;
    if (DreadPulseT <= 0.f)
    {
        DreadPulseT = FMath::Lerp(5.5f, 1.8f, Alertness);
        FB::Sound(this, TEXT("bell"), MyLoc, FMath::Lerp(0.35f, 0.85f, Alertness), FMath::Lerp(0.46f, 0.34f, Alertness));
    }
    FlankAudioT -= Dt;
    if (FlankAudioT <= 0.f && StalkerPhase == EFBStalkerPhase::Stalking)
    {
        FlankAudioT = FMath::Lerp(6.2f, 2.6f, Alertness);
        const FVector RightOfP = FRotationMatrix(FRotator(0.f, Target->GetControlRotation().Yaw, 0.f)).GetScaledAxis(EAxis::Y);
        const FVector BackOfP = -FRotator(0.f, Target->GetControlRotation().Yaw, 0.f).Vector();
        const FVector GhostAt = PLoc + (BackOfP * 420.f + RightOfP * (PeekSide * 340.f));
        FB::Sound(this, TEXT("step"), GhostAt, 0.72f, 0.58f);
    }

    // Transition from Stalking -> Hunting once alertness builds or player closes within 560 cm
    if (Alertness >= 0.72f || Dist < 560.f)
        StalkerPhase = EFBStalkerPhase::Hunting;
    else
        StalkerPhase = EFBStalkerPhase::Stalking;

    // Column-peek gaze reaction: if you catch it in your sights while it is still stalking,
    // it freezes dead-still like a marble shadow for 0.35 s, then slips sideways behind the opposite column!
    if (GazeFreezeT > 0.f)
    {
        GazeFreezeT = FMath::Max(0.f, GazeFreezeT - Dt);
        GetCharacterMovement()->StopMovementImmediately();
        const FVector FaceP = (PLoc - MyLoc).GetSafeNormal2D();
        if (!FaceP.IsNearlyZero()) SetActorRotation(FRotator(0.f, FaceP.Rotation().Yaw, 0.f));
        return;
    }
    if (StalkerPhase == EFBStalkerPhase::Stalking && Dist < 1550.f)
    {
        const FVector CamFwd = Target->GetControlRotation().Vector().GetSafeNormal2D();
        const FVector ToMe = (MyLoc - PLoc).GetSafeNormal2D();
        if (FVector::DotProduct(CamFwd, ToMe) > 0.91f)
        {
            GazeFreezeT = 0.35f;
            PeekSide = -PeekSide;
            FB::Sound(this, TEXT("caster_close"), MyLoc, 0.45f, 0.42f);
            return;
        }
    }

    // Movement goal:
    //   Stalking: angle silently from column to column toward the stair cutoff behind the player!
    //   Hunting:  sprint directly at the player (never crossing past VaultMaxY so they can still escape up the stairs!)
    FVector Goal = PLoc;
    if (StalkerPhase == EFBStalkerPhase::Stalking)
    {
        GetCharacterMovement()->MaxWalkSpeed = 335.f;
        const float Side = PeekSide * 440.f;
        Goal = FVector(Side, FMath::Min(VaultMaxY - 220.f, PLoc.Y + 460.f), PLoc.Z);
    }
    else
    {
        GetCharacterMovement()->MaxWalkSpeed = bDeepFloor ? 640.f : 560.f;
        Goal = PLoc;
    }

    // Strictly respect the voluntary boundary: never chase up into Central Station!
    Goal.Y = FMath::Min(Goal.Y, VaultMaxY - 110.f);
    const FVector MoveDir = (Goal - MyLoc).GetSafeNormal2D();
    if (!MoveDir.IsNearlyZero())
    {
        AddMovementInput(MoveDir, 1.f);
        SetActorRotation(FRotator(0.f, MoveDir.Rotation().Yaw, 0.f));
    }

    // FOUND AND TAKEN — grab when closing within 185 cm inside the vault!
    if (Dist < 185.f && FMath::Abs(PLoc.Z - MyLoc.Z) < 160.f && IsInsideVault(PLoc))
    {
        StalkerPhase = EFBStalkerPhase::Dragging;
        TakenVictim = Target;
        DragElapsed = 0.f;
        DragStartPos = PLoc;
        FB::Sound2D(this, TEXT("release"), 0.95f, 0.34f);
        FB::Sound(this, TEXT("bell"), PLoc, 1.0f, 0.30f);
    }
}
