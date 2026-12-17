#include "FBWeaponPickup.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FBWeaponModel.h"
#include "FirebirdCharacter.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

AFBWeaponPickup::AFBWeaponPickup()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = bAlwaysRelevant = true;
    SetNetUpdateFrequency(10.f);
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    Turn = CreateDefaultSubobject<USceneComponent>(TEXT("Turn"));
    Turn->SetupAttachment(RootComponent);
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
    Light->SetupAttachment(RootComponent);
    Light->SetRelativeLocation(FVector(0, 0, 70));
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetAttenuationRadius(260.f);
    Light->SetCastShadows(false);
    Light->SetIntensity(0.f);
    Light->SetVolumetricScatteringIntensity(.3f);
}

void AFBWeaponPickup::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBWeaponPickup, Gun);
}

void AFBWeaponPickup::BeginPlay()
{
    Super::BeginPlay();
    for (int32 i = 0; i < 20; ++i)
    {
        const float A = i * 18.f;
        UStaticMeshComponent* Seg = FB::AddPart(this, RootComponent, NAME_None, FVector(2.2f, 10.5f, 1.2f), FRotator(0, A, 0).RotateVector(FVector(40, 0, 1)), nullptr);
        Seg->SetRelativeRotation(FRotator(0, A, 0));
        Seg->SetCastShadow(false);
        Ring.Add(Seg);
    }
    Beam = FB::AddPart(this, RootComponent, TEXT("Beam"), FVector(2.2f, 2.2f, 150), FVector(0, 0, 76), nullptr, FB::Cylinder());
    Beam->SetCastShadow(false);
    Show();
}

void AFBWeaponPickup::Fill(uint8 Kind, uint8 Rarity)
{
    Gun.Kind = Kind; Gun.Rarity = Rarity;
    bFresh = true;
    EmptyFor = 0.f;
    ForceNetUpdate();
}

void AFBWeaponPickup::Clear() { Gun = FFBHeld(); EmptyFor = 0.f; ForceNetUpdate(); }

void AFBWeaponPickup::Take(AFirebirdCharacter* By, bool bAsked)
{
    if (!HasAuthority() || !IsReady() || !By || By->bDead) return;
    if (FVector::Dist2D(By->GetActorLocation(), GetActorLocation()) > Reach + 120.f) return;   // room for the network
    if (!bAsked)
    {
        // walking over it only fills a free slot, and never with a second of the same gun
        bool bFree = false;
        for (const FFBHeld& H : By->Held) { if (H.Kind == Gun.Kind) return; bFree |= H.IsEmpty(); }
        if (!bFree) return;
    }
    const FFBHeld Got = Gun;
    FFBHeld Dropped;
    const bool bWasFresh = bFresh;
    if (By->GiveWeapon(Got.Kind, Got.Rarity, bAsked, Dropped) == INDEX_NONE) return;
    if (bWasFresh) By->Sparks = FMath::Min(By->MaxSparks, By->Sparks + FreshSparks);
    Gun = Dropped;
    bFresh = false;
    EmptyFor = 0.f;
    ForceNetUpdate();
}

void AFBWeaponPickup::Show()
{
    if (Model) { Model->DestroyComponent(true); Model = nullptr; }
    const bool bTaken = !Shown.IsEmpty() && Gun.IsEmpty();
    Shown = Gun;
    for (UStaticMeshComponent* Seg : Ring) Seg->SetVisibility(IsReady());
    Beam->SetVisibility(IsReady());
    Light->SetIntensity(IsReady() ? 5.f + 2.f * Gun.Rarity : 0.f);
    if (!IsReady())
    {
        if (bTaken) FB::Sound(this, TEXT("caster_close"), GetActorLocation(), .9f, .8f);
        return;
    }
    const FLinearColor C = FBWeapons::RarityColor(Gun.Rarity);
    UMaterialInstanceDynamic* Glow = FB::MakeGlow(this, C, 2.f);
    for (UStaticMeshComponent* Seg : Ring) Seg->SetMaterial(0, Glow);
    Beam->SetMaterial(0, FB::MakeGlow(this, C, 2.2f + .5f * Gun.Rarity));
    Light->SetLightColor(C);
    Model = FBWeaponModel::Build(this, Turn, Gun.Kind, false).Root;
    if (Model)
    {
        // balance it on its middle so it turns in place, muzzle a little up
        const FFBWeaponDef& D = FBWeapons::Get(Gun.Kind);
        const float Size = Gun.Kind == uint8(EFBWeapon::Sixgun) ? 1.9f : 1.15f;
        Model->SetRelativeScale3D(FVector(Size));
        Model->SetRelativeLocation(FVector(-D.Muzzle.X * .32f * Size, 0, -4));
    }
}

void AFBWeaponPickup::Tick(float Dt)
{
    Super::Tick(Dt);
    if (Shown != Gun) Show();
    Clock += Dt;
    Turn->SetRelativeLocation(FVector(0, 0, 92 + 4 * FMath::Sin(Clock * 1.9f)));
    Turn->SetRelativeRotation(FRotator(8.f, Clock * 52.f, 0));
    if (!HasAuthority()) return;
    if (!IsReady()) { EmptyFor += Dt; return; }
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
        if (!It->bDead && It->IsPlayerControlled() && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) < 85.f
            && FMath::Abs(It->GetActorLocation().Z - GetActorLocation().Z) < 180.f) { Take(*It, false); if (!IsReady()) break; }
}

// ---- the armory ---------------------------------------------------------------------------------

void UFBArmory::Place()
{
    bPlaced = true;
    // Corners of the hall first, then closer in. Each one needs a floor under it, room for a player
    // to stand, and some distance from the others. Works for every map built on the hall's footprint.
    static const FVector2D Wanted[] = { {1000,560}, {-1000,-560}, {1000,-560}, {-1000,560}, {700,620}, {-700,-620}, {700,-620}, {-700,620},
        {420,380}, {-420,-380}, {420,-380}, {-420,380} };
    // the golden town: by the fountain, under each arcade, at the foot of the steps
    static const FVector2D InTown[] = { {-480,330}, {1000,-1720}, {-1000,1700}, {1800,700}, {-1250,-1700}, {1200,1700}, {700,-600},
        {-12600,250}, {-9300,1500}, {-8300,-60}, {-7600,-250}, {-4000,250}, {-3900,-1500} };       // and along the mission road
    UWorld* W = GetWorld();
    FCollisionQueryParams Q(SCENE_QUERY_STAT(Armory), false);
    for (TActorIterator<AFirebirdCharacter> It(W); It; ++It) Q.AddIgnoredActor(*It);
    for (const FVector2D& At : AFBHall::IsTown(W) ? MakeArrayView(InTown) : MakeArrayView(Wanted))
    {
        if (Spots.Num() >= 4) break;
        FHitResult Floor;
        const FVector Top(At, 210.f);
        if (!W->LineTraceSingleByObjectType(Floor, Top, Top - FVector(0, 0, 330), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;
        if (Floor.ImpactNormal.Z < .9f || Floor.bStartPenetrating || FMath::Abs(Floor.ImpactPoint.Z) > 60.f) continue;
        const FVector Stand = Floor.ImpactPoint + FVector(0, 0, 100);
        if (W->OverlapAnyTestByObjectType(Stand, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(44.f, 92.f), Q)) continue;
        if (Spots.ContainsByPredicate([&](const AFBWeaponPickup* S) { return FVector::Dist2D(S->GetActorLocation(), Stand) < 520.f; })) continue;
        if (AFBWeaponPickup* P = W->SpawnActor<AFBWeaponPickup>(Floor.ImpactPoint, FRotator::ZeroRotator)) Spots.Add(P);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_ARMORY %d places"), Spots.Num());
}

void UFBArmory::Stock(AFBWeaponPickup* At, float Luck)
{
    if (Bag.IsEmpty())
        for (uint8 k = 1; k < uint8(EFBWeapon::Count); ++k) Bag.Insert(k, FMath::RandRange(0, Bag.Num()));
    At->Fill(Bag.Pop(), FBWeapons::RollRarity(Luck));
}

void UFBArmory::Tick(float Dt)
{
    Super::Tick(Dt);
    UWorld* W = GetWorld();
    if ((Think += Dt) < .25f || !W || W->GetNetMode() == NM_Client) return;
    Think = 0.f;
    const AFBHall* Hall = AFBHall::Get(W);
    if (!Hall) return;
    // the round is over, or has not begun: everyone back to the sixgun, nothing on the floor
    const int32 Wave = Hall->bMarch && Hall->Step < AFBHall::Stops().Num() ? Hall->Step + 1 : Hall->Wave;      // in the mission every leg brings new guns
    if (Wave == 0)
    {
        if (SeenWave != 0)
        {
            for (AFBWeaponPickup* S : Spots) if (IsValid(S)) S->Clear();
            for (TActorIterator<AFirebirdCharacter> It(W); It; ++It) It->ResetWeapons();
        }
        SeenWave = 0;
        return;
    }
    if (!bPlaced) Place();
    const float Luck = Hall->Competitive() ? .35f : FMath::Clamp((Wave - 1) / (Hall->bMarch ? 7.f : 3.f) + (Hall->bFinale ? .35f : 0.f), 0.f, 1.f);
    const bool bNewWave = Wave != SeenWave;
    SeenWave = Wave;
    for (AFBWeaponPickup* S : Spots)
    {
        if (!IsValid(S)) continue;
        // each wave brings four new ones; in a race or a duel an emptied place refills by itself
        if (bNewWave || (!S->IsReady() && S->EmptyFor > (Hall->Competitive() ? 18.f : 40.f))) Stock(S, Luck);
    }
}
