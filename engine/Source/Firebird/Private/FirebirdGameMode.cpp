#include "FirebirdGameMode.h"
#include "Firebird.h"
#include "FBRange.h"
#include "FBHall.h"
#include "FBRealmSkyActor.h"
#include "FBAshgateWorld.h"
#include "FBBellRow.h"
#include "FBUnderworldDirector.h"
#include "FirebirdSession.h"
#include "FirebirdArcadeLan.h"
#include "Kismet/GameplayStatics.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// Twin Yards kickoff: start at the open porch near mid on your side (tagged FBBack), not the far
// back alley, which faced a rock wall and a dark stairwell (screen-duel-3, turns 1-16).
// Falls back to the old far start on a map built without porches.
static FVector FBTwinKickoffSeat(UWorld* W, const FVector& Far)
{
    // The porch on this side: the FBBack whose X and Y signs match the far start, nearest to it.
    // Any porch distance works (tools/experiment.py moves them to test pace).
    const AActor* Best = nullptr;
    float BestD = BIG_NUMBER;
    if (W)
        for (TActorIterator<AActor> It(W); It; ++It)
        {
            const FVector L = It->GetActorLocation();
            if (!It->ActorHasTag(TEXT("FBBack")) || FMath::Sign(L.X) != FMath::Sign(Far.X) || FMath::Sign(L.Y) != FMath::Sign(Far.Y)) continue;
            const float D = FVector::Dist2D(L, Far);
            if (D < BestD) { BestD = D; Best = *It; }
        }
    if (!Best) return Far;
    FVector At(Best->GetActorLocation().X, Best->GetActorLocation().Y, Far.Z);
    // A blocked kickoff spawns no pawn at all, so slide to the nearest free spot the way a respawn lands.
    FRotator Face = FRotator::ZeroRotator;
    return W->FindTeleportSpot(GetDefault<AFirebirdCharacter>(), At, Face) ? At : Far;
}

// A map made in the editor is one of ours under /Game/ and has PlayerStarts. The
// code-built test course runs on the engine's empty map (/Engine/Maps/Entry), which
// has a PlayerStart of its own, so the map's path is checked as well.
static bool FBMapIsHandBuilt(UWorld* World)
{
    if (!World || !World->GetOutermost()->GetName().StartsWith(TEXT("/Game/"))) return false;
    return static_cast<bool>(TActorIterator<APlayerStart>(World));
}

AFirebirdGameMode::AFirebirdGameMode()
{
    DefaultPawnClass = AFirebirdCharacter::StaticClass();
    HUDClass = AFirebirdHUD::StaticClass();
}

void AFirebirdGameMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId, FString& ErrorMessage)
{
    Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
    const auto* S = UFirebirdSession::Get(this);
    if (!ErrorMessage.IsEmpty() || !S || S->Mode != EFirebirdSessionMode::Hosting) return;
    const AFBHall* Hall = AFBHall::Get(GetWorld());
    if ((S->Activity == EFirebirdActivity::Duel || (Hall && Hall->bDeckDuel)) && GetNumPlayers() >= 2)
    {
        ErrorMessage = TEXT("This duel already has two players.");
        return;
    }
    if (!S->bPrivate) return;
    if (S->InviteCode.IsEmpty() || UGameplayStatics::ParseOption(Options, TEXT("FBInvite")) != UFirebirdArcadeLan::InviteKey(S->InviteCode, true))
        ErrorMessage = TEXT("Private game. Use Join by Code in Play LAN.");
}

void AFirebirdGameMode::StartPlay()
{
    if (FParse::Param(FCommandLine::Get(), TEXT("FBTestRealmSky")))
        AFBRealmSkyActor::RunGoldenSelfTest();

    // Hand-built maps bring their own level (docs/REBOOT_PLAN.md rule R4). Only the
    // empty startup map gets the code-built test course, and it exists before the
    // player is placed on it.
    if (!FBMapIsHandBuilt(GetWorld()))
        GetWorld()->SpawnActor<AFBRange>(AFBRange::StaticClass(), FTransform::Identity);
    else if (GetWorld()->GetMapName().EndsWith(TEXT("L_TownRow")))
        GetWorld()->SpawnActor<AFBBellRow>();
    else if (GetWorld()->GetMapName().EndsWith(TEXT("L_LookRoom")) || GetWorld()->GetMapName().EndsWith(TEXT("L_Furnace")) || GetWorld()->GetMapName().EndsWith(TEXT("L_CinderYard")) || GetWorld()->GetMapName().EndsWith(TEXT("L_Solstice")) || GetWorld()->GetMapName().EndsWith(TEXT("L_Skylark")) || AFBHall::IsTown(GetWorld()))
    {
        const auto* Session = UFirebirdSession::Get(this);
        // F5 restarts an active solo run without going through the menu.
        if (GetWorld()->GetNetMode() == NM_ListenServer || (Session && Session->bSoloHall))
            GetWorld()->SpawnActor<AFBHall>();
        if ((GetWorld()->GetMapName().Contains(TEXT("L_TownTwin")) || GetWorld()->GetMapName().Contains(TEXT("L_TownSubway"))) && !AFBRealmSkyActor::Get(GetWorld()))
            GetWorld()->SpawnActor<AFBRealmSkyActor>();
        if (AFBHall::IsTown(GetWorld()) && !AFBAshgateWorld::Get(GetWorld()))
            GetWorld()->SpawnActor<AFBAshgateWorld>();
        if (AFBHall::IsTown(GetWorld()) && !AFBUnderworldDirector::Get(GetWorld()))
            GetWorld()->SpawnActor<AFBUnderworldDirector>();
    }
    Super::StartPlay();
}

int32 AFirebirdGameMode::SeatFor(AController* C)
{
    if (const int32* Found = Seats.Find(C)) return *Found;
    // the lowest free seat, so P1 stays P1 even if P2 leaves and someone else joins
    for (int32 i = 0; i < 4; ++i)
    {
        bool bTaken = false;
        for (const auto& Pair : Seats) if (Pair.Key.IsValid() && Pair.Value == i) bTaken = true;
        if (!bTaken) { Seats.Add(C, i); return i; }
    }
    return Seats.Num() % 4;
}

void AFirebirdGameMode::PostLogin(APlayerController* NewPlayer)
{
    Super::PostLogin(NewPlayer);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT player_joined seat=P%d players=%d"), SeatFor(NewPlayer) + 1, GetNumPlayers());
}

void AFirebirdGameMode::RestartPlayer(AController* NewPlayer)
{
    // the empty startup map has no PlayerStart: the range's arrival platform is the start,
    // and each player gets their own spot side by side
    const int32 Seat = SeatFor(NewPlayer);
    if (FBMapIsHandBuilt(GetWorld()))
    {
        // Face the broken roof and west window on the title screen.
        APlayerStart* East = nullptr;
        const auto* Session = UFirebirdSession::Get(this);
        if (Session && Session->Activity == EFirebirdActivity::March && AFBHall::IsTown(GetWorld()))
        {
            const auto* Hall = AFBHall::Get(GetWorld());         // a late friend joins the team where it is
            const bool bShop = GetNetMode() == NM_Standalone && FParse::Param(FCommandLine::Get(), TEXT("FBBookseller"));
            const FVector At = Hall ? Hall->LegStart(Seat) : AFBHall::Stops()[bShop ? 1 : 0].Back + FVector(0, (Seat - 1.5f) * 110.f, 0);
            RestartPlayerAtTransform(NewPlayer, FTransform(FRotator::ZeroRotator, At));
            if (auto* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
            return;
        }
        if (GetWorld()->GetMapName().Contains(TEXT("L_TownSubway")))
        {
            const bool bEast = (Seat % 2) == 0;
            const FVector At = bEast ? FVector(1840.f, Seat >= 2 ? -560.f : 560.f, -670.f) : FVector(-1840.f, Seat >= 2 ? 560.f : -560.f, -670.f);
            const FRotator Rot(0.f, bEast ? 180.f : 0.f, 0.f);
            RestartPlayerAtTransform(NewPlayer, FTransform(Rot, At));
            if (auto* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
            return;
        }
        if (GetWorld()->GetMapName().Contains(TEXT("L_TownTwin")))
        {
            const bool bSunSide = (Seat % 2) == 0;
            const FVector At = FBTwinKickoffSeat(GetWorld(), bSunSide ? FVector(1460.f, Seat >= 2 ? 220.f : -180.f, 110.f) : FVector(-1460.f, Seat >= 2 ? -220.f : 180.f, 110.f));
            // Face the middle of the yard: the old sideways facing looked into a dead-end alley
            // (screen-duel-2, turns 1-3). The privacy screen is ~15 m off, with open ground around it.
            const FRotator Rot(0.f, (-At).Rotation().Yaw, 0.f);
            RestartPlayerAtTransform(NewPlayer, FTransform(Rot, At));
            if (auto* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
            return;
        }
        if (Session && Session->Activity == EFirebirdActivity::Duel && Seat == 1)
        {
            RestartPlayerAtTransform(NewPlayer, FTransform(FRotator(0, -10, 0), FVector(-760,-220,110)));
            if (auto* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
            return;
        }
        if (Seat == 0 && GetWorld()->GetMapName().EndsWith(TEXT("L_LookRoom")))
            for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
                if (It->GetActorLocation().X > 1000 && It->GetActorLocation().Y < 0) East = *It;
        if (East) RestartPlayerAtPlayerStart(NewPlayer, East);
        else Super::RestartPlayer(NewPlayer);
        if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
        return;
    }
    RestartPlayerAtTransform(NewPlayer, FTransform(FRotator::ZeroRotator, FVector(0.f, -180.f + Seat * 120.f, 110.f)));
    if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(NewPlayer->GetPawn())) P->PlayerIndex = Seat;
}
