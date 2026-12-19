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
}

void AFBWeaponPickup::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBWeaponPickup, Gun);
}

void AFBWeaponPickup::BeginPlay()
{
    Super::BeginPlay();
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
    if (!IsReady())
    {
        if (bTaken) FB::Sound(this, TEXT("caster_close"), GetActorLocation(), .9f, .8f);
        return;
    }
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
    };
    // The Skylark: mid-deck crate lanes, port/starboard rails, and the bow bridge house
    static const FVector2D OnSkylark[] = { {-1350,480}, {-50,-520}, {1150,480}, {2250,0}, {-700,520}, {500,520} };
    UWorld* W = GetWorld();
    const bool bSkylark = W && W->GetMapName().Contains(TEXT("L_Skylark"));
    const bool bSubway = W && W->GetMapName().Contains(TEXT("Subway"));
    const bool bTwinNight = W && W->GetMapName().Contains(TEXT("TwinNight"));
    FCollisionQueryParams Q(SCENE_QUERY_STAT(Armory), false);
    for (TActorIterator<AFirebirdCharacter> It(W); It; ++It) Q.AddIgnoredActor(*It);
    for (const FVector2D& At : bSkylark ? MakeArrayView(OnSkylark) : AFBHall::IsTown(W) ? (AFBHall::TownPlace(W).Guns.Num() ? MakeArrayView(AFBHall::TownPlace(W).Guns) : MakeArrayView(InTown)) : MakeArrayView(Wanted))
    {
        if (Spots.Num() >= (AFBHall::TownPlace(W).Guns.Num() > 8 ? 9 : 4)) break;
        FHitResult Floor;
        // Stratum-aware floor probe (MAP_LOGIC_BIBLE 4.3: supports Stratum -1 Subway tracks/platforms/mezzanine & Twin Yards cellar!)
        float TopZ = At.X > 2935.f && AFBHall::IsTown(W) ? 444.f : 210.f;      // palace terrace is higher
        if (bSubway)
        {
            const float AbsX = FMath::Abs(At.X), AbsY = FMath::Abs(At.Y);
            if (AbsX < 240.f && AbsY < 920.f) TopZ = -570.f;                   // Central Overpass bridge (Z=-780)
            else if (AbsY < 340.f || (At.Y < -980.f && AbsX < 1000.f)) TopZ = -1030.f; // Track bed & Night culvert (Z=-1240)
            else if (AbsY < 920.f && AbsX < 1620.f) TopZ = -930.f;             // North & South platforms (Z=-1140)
            else TopZ = -570.f;                                                // Upper mezzanine gallery (Z=-780)
        }
        else if (bTwinNight && FMath::Abs(At.X) <= 360.f && FMath::Abs(At.Y) <= 180.f)
            TopZ = -130.f;                                                     // Night cellar power weapon (Z=-340)
        const FVector Top(At, TopZ);
        if (!W->LineTraceSingleByObjectType(Floor, Top, Top - FVector(0, 0, 330), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;
        if (Floor.ImpactNormal.Z < .9f || Floor.bStartPenetrating || FMath::Abs(Floor.ImpactPoint.Z - Top.Z + 210.f) > 60.f) continue;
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
