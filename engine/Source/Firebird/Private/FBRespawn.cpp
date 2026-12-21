// Where a fallen player comes back. The host picks a fresh place each time, a moment before the player
// returns, and tells every computer; the player's own computer does the move (FirebirdCharacter::Tick).
// Together: near a living friend, out of the enemies' sight. Against each other: far from every rival,
// out of their sight, and never where you came back last time, so nobody can wait for you.
#include "FBHall.h"
#include "Firebird.h"
#include "FBTactics.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "ForgeTitan.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"

namespace
{
    constexpr float ChooseAfter = .5f;      // seconds down; the player moves at 1.6, so a slow connection still hears in time

    // Solid floor below, and room for a player to stand.
    bool Settle(UWorld* W, FVector& At)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Respawn), false);
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It) Q.AddIgnoredActor(*It);
        const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        FHitResult Floor;
        if (!W->LineTraceSingleByObjectType(Floor, At + FVector(0, 0, 60), At - FVector(0, 0, 320), Solid, Q)) return false;
        if (Floor.bStartPenetrating || Floor.ImpactNormal.Z < .9f) return false;
        if (W->OverlapAnyTestByObjectType(Floor.ImpactPoint + FVector(0, 0, 100), FQuat::Identity, Solid, FCollisionShape::MakeCapsule(44.f, 92.f), Q)) return false;
        At = Floor.ImpactPoint + FVector(0, 0, 105);
        return true;
    }
}

void AFBHall::ForgetBacks()
{
    for (FVector& At : Backs) At = FVector::ZeroVector;
}

void AFBHall::Multi_Back_Implementation(AFirebirdCharacter* Who, FVector_NetQuantize At, float Yaw)
{
    if (!Who) return;
    if (Who->PlayerIndex >= 0 && Who->PlayerIndex < 4) Backs[Who->PlayerIndex] = At;
    Who->Checkpoint = At;
    Who->CheckpointYaw = Yaw;
}

bool AFBHall::PickBack(AFirebirdCharacter* Who, const TArray<AFirebirdCharacter*>& Players, FVector& OutAt, float& OutYaw)
{
    UWorld* W = GetWorld();
    const UFBTactics* Ground = UFBTactics::Get(this);

    TArray<AFirebirdCharacter*> Friends;
    TArray<FVector> Threats;
    for (AFirebirdCharacter* P : Players)
        if (P != Who && !P->bDead)
        {
            if (bDuel) Threats.Add(P->GetActorLocation());
            else Friends.Add(P);
        }
    for (const auto& E : Enemies) if (E.IsValid() && E->IsAlive()) Threats.Add(E->GetActorLocation());

    TArray<FVector> Places;
    FVector Home = Who->GetActorLocation();       // somewhere known to be part of the level, to test the way out
    if (bMarch)
    {
        // never ahead of the team: places already fought for, and the start of this leg
        float Front = Stop().Back.X + 400.f;
        for (const auto* P : Friends) Front = FMath::Max(Front, (float)P->GetActorLocation().X);
        for (int32 Leg = FMath::Max(0, Step - 1); Leg <= FMath::Min(Step, Stops().Num() - 1); ++Leg)
        {
            for (int32 Seat = 0; Seat < 4; ++Seat) Places.Add(Stops()[Leg].Back + FVector(0, (Seat - 1.5f) * 110.f, 0));
            for (const FVector& Site : Stops()[Leg].Sites) if (Site.X < Front) Places.Add(Site);
        }
        Home = Stop().Back;
    }
    else
    {
        for (TActorIterator<APlayerStart> It(W); It; ++It) { Places.Add(It->GetActorLocation()); Home = It->GetActorLocation(); }
        if (IsTown(W)) Places.Append(TownPlace(W).Sites);
        else if (W->GetMapName().EndsWith(TEXT("L_LookRoom")))
            Places.Append({ {-1160,240,118}, {920,-260,118}, {-380,-260,118}, {100,250,118}, {-1160,-260,118}, {920,260,118}, {-420,260,118}, {120,-260,118} });
        else if (W->GetMapName().EndsWith(TEXT("L_Furnace")) || W->GetMapName().EndsWith(TEXT("L_CinderYard")))   // the Furnace and Cinder Yard share a floor: ends, side lanes and the raised walks (tools/editor/build_foundry.py)
            for (const float X : { -1650.f, -1000.f, 0.f, 1000.f, 1650.f })
                for (const float Y : { -1150.f, -700.f, 0.f, 700.f, 1150.f }) Places.Add(FVector(X, Y, FMath::Abs(Y) > 1000.f ? 330.f : 118.f));
    }
    // any map can add places of its own: actors tagged FBBack (the open arenas, tools/editor/build_open_arena.py)
    for (TActorIterator<AActor> It(W); It; ++It) if (It->ActorHasTag(TEXT("FBBack"))) Places.Add(It->GetActorLocation());
    if (IsRivet())
    {
        Places.Reset();
        for (const double X : {-650., 650.})
            for (const double Y : {-585., 585.}) Places.Add(FVector(X, Y, 110.));
        Home = Who == Rival ? Places[1] : Places[2];
    }
    // beside a friend, if it is quiet there
    for (const auto* P : Friends)
        for (int32 i = 0; i < 8; ++i)
            Places.Add(P->GetActorLocation() + FRotator(0, i * 45.f, 0).Vector() * 330.f);

    const double Now = W->GetTimeSeconds();
    Used.RemoveAll([Now](const FUsed& U) { return Now - U.When > 20.; });
    const FFallen& Fall = Fallen.FindChecked(Who);
    float Best = -BIG_NUMBER;
    for (FVector At : Places)
    {
        if (!Settle(W, At)) continue;
        bool bWhole = true;
        TArray<FVector> Way;
        if (Ground && Ground->Ready() && Ground->Route(At, Home, Way, &bWhole) && !bWhole) continue;      // no way out (no answer: the floor map is not made here yet)

        float Near = BIG_NUMBER;
        bool bSeen = false;
        for (const FVector& T : Threats)
        {
            const float D = FVector::Dist(T, At);
            Near = FMath::Min(Near, D);
            bSeen |= D < 4500.f && Ground && !Ground->Blocked(T + FVector(0, 0, 60), At + FVector(0, 0, 40));
        }
        float Score = FMath::FRandRange(0.f, 15.f);
        if (bSeen) Score -= bDuel ? 80.f : 60.f;
        // How close a duel respawn may come to the rival. 9 m by default; Quake and Halo keep
        // respawns in the furthest half, about 15 m here (docs/SHOOTER_RESEARCH.md). The
        // FB_DUEL_RESPAWN_MIN_CM environment setting is a dial for tools/experiment.py.
        static const float DuelMinCm = []
        {
            const float V = FCString::Atof(*FPlatformMisc::GetEnvironmentVariable(TEXT("FB_DUEL_RESPAWN_MIN_CM")));
            return V >= 300.f && V <= 3000.f ? V : 900.f;
        }();
        if (bDuel) Score += FMath::Min(Near, 2200.f) / 22.f - (Near < DuelMinCm ? 200.f : 0.f);
        else
        {
            Score += FMath::Min(Near, 1600.f) / 40.f - (Near < 700.f ? 200.f : 0.f);
            float ToFriend = BIG_NUMBER;
            for (const auto* P : Friends) ToFriend = FMath::Min(ToFriend, (float)FVector::Dist(P->GetActorLocation(), At));
            if (!Friends.IsEmpty()) Score += 60.f * (1.f - FMath::Clamp((ToFriend - 300.f) / 2500.f, 0.f, 1.f));
            else Score -= FMath::Min(60.f, FMath::Abs(FVector::Dist(Fall.DiedAt, At) - 1400.f) / 40.f);       // alone: a short walk back
        }
        if (FVector::Dist(Fall.DiedAt, At) < 700.f) Score -= 50.f;
        for (const FUsed& U : Used)
            if (FVector::Dist(U.At, At) < 500.f) Score -= U.Who == Who ? 90.f : 45.f;
        for (const auto* P : Players) if (P != Who && !P->bDead && FVector::Dist(P->GetActorLocation(), At) < 130.f) Score -= 500.f;
        if (Score > Best) { Best = Score; OutAt = At; }
    }
    if (Best == -BIG_NUMBER) return false;

    // look at the action: the nearest threat, else a friend, else the marker
    FVector Look = bMarch || bMission ? Beacon() : FVector::ZeroVector;
    float Near = BIG_NUMBER;
    for (const auto* P : Friends) if (const float D = FVector::Dist(P->GetActorLocation(), OutAt); D < Near && D > 200.f) { Near = D; Look = P->GetActorLocation(); }
    Near = BIG_NUMBER;
    for (const FVector& T : Threats) if (const float D = FVector::Dist(T, OutAt); D < Near) { Near = D; Look = T; }
    OutYaw = (Look - OutAt).Rotation().Yaw;
    Used.Add({ Who, OutAt, Now });

    bool bSeen = false;
    for (const FVector& T : Threats) bSeen |= Ground && !Ground->Blocked(T + FVector(0, 0, 60), OutAt + FVector(0, 0, 40));
    float ToFriend = -1.f;
    for (const auto* P : Friends) { const float D = FVector::Dist(P->GetActorLocation(), OutAt); if (ToFriend < 0.f || D < ToFriend) ToFriend = D; }
    UE_LOG(LogFirebird, Display, TEXT("FB_RESPAWN P%d at (%.0f, %.0f, %.0f) threat=%.0f seen=%d friend=%.0f places=%d"),
        Who->PlayerIndex + 1, OutAt.X, OutAt.Y, OutAt.Z, Threats.IsEmpty() ? -1.f : Near, bSeen, ToFriend, Places.Num());
    return true;
}

void AFBHall::TickFallen(float Dt, const TArray<AFirebirdCharacter*>& Players)
{
    for (auto It = Fallen.CreateIterator(); It; ++It) if (!It.Key().IsValid()) It.RemoveCurrent();
    const int32 WasHeld = HeldSeats, WasLifted = LiftedSeats, WasLights = Lights;
    const uint32 WasLiftPack = LiftPack, WasBleedPack = BleedPack;
    uint32 NewLiftPack = 0, NewBleedPack = 0;
    for (AFirebirdCharacter* P : Players)
    {
        const int32 Bit = P->PlayerIndex >= 0 && P->PlayerIndex < 31 ? 1 << P->PlayerIndex : 0;
        if (!P->bDead)
        {
            if (const FFallen* F = Fallen.Find(P); F && F->bSent)
                UE_LOG(LogFirebird, Display, TEXT("FB_RESPAWN P%d landed off=%.0f"), P->PlayerIndex + 1, FVector::Dist(P->GetActorLocation(), F->To));
            Fallen.Remove(P);
            HeldSeats &= ~Bit;
            LiftedSeats &= ~Bit;
            continue;
        }
        FFallen& F = Fallen.FindOrAdd(P);
        if (F.For == 0.f)
        {
            F.DiedAt = P->GetActorLocation();
            // together, with a friend still up: stay down where you fell, so they can come for you
            F.bHeld = Liftable() && Players.ContainsByPredicate([P](const AFirebirdCharacter* Q) { return Q != P && !Q->bDead; });
            if (F.bHeld)
            {
                HeldSeats |= Bit;
                UE_LOG(LogFirebird, Display, TEXT("FB_EVENT downed P%d at (%.0f, %.0f)"), P->PlayerIndex + 1, F.DiedAt.X, F.DiedAt.Y);
            }
        }
        F.For += Dt;
        if (F.bSent)
        {
            // let go only after the place has gone out, so the fallen player's computer never moves too early
            if (F.ClearIn > 0.f && (F.ClearIn -= Dt) <= 0.f) HeldSeats &= ~Bit;
            continue;
        }
        if (F.bHeld)
        {
            const AFirebirdCharacter* By = nullptr;
            for (const AFirebirdCharacter* Q : Players)
                if (Q != P && !Q->bDead && FVector::Dist(Q->GetActorLocation(), P->GetActorLocation()) < LiftReach) By = Q;
            F.Lift = By ? F.Lift + Dt : FMath::Max(0.f, F.Lift - Dt * .5f);
            if (F.Lift >= LiftTime && Liftable())
            {
                FVector At = P->GetActorLocation();
                if (!Settle(GetWorld(), At)) At = P->GetActorLocation() + FVector(0, 0, 20);
                F.bSent = true;
                F.To = At;
                F.ClearIn = .3f;
                LiftedSeats |= Bit;
                Multi_Back(P, At, P->GetControlRotation().Yaw);
                Multi_Flare(At - FVector(0, 0, 90), false);
                UE_LOG(LogFirebird, Display, TEXT("FB_EVENT lifted P%d by=P%d after=%.1f"), P->PlayerIndex + 1, By ? By->PlayerIndex + 1 : 0, F.For);
                continue;
            }
            const bool bAnyUp = Players.ContainsByPredicate([P](const AFirebirdCharacter* Q) { return Q != P && !Q->bDead; });
            if (F.For < BleedOut && bAnyUp && Liftable())
            {
                if (P->PlayerIndex >= 0 && P->PlayerIndex < 4)
                {
                    const uint32 LP = uint32(FMath::Clamp(FMath::RoundToInt((F.Lift / LiftTime) * 255.f), 0, 255));
                    const uint32 BP = uint32(FMath::Clamp(FMath::RoundToInt(((BleedOut - F.For) / BleedOut) * 255.f), 0, 255));
                    NewLiftPack |= (LP << (P->PlayerIndex * 8));
                    NewBleedPack |= (BP << (P->PlayerIndex * 8));
                }
                continue;      // still waiting for a friend
            }
        }
        else if (F.For < ChooseAfter) continue;

        // a fresh place; in Zombies it costs one of the team's comebacks
        if (bHorde && Wave > 0 && Winner < 0)
        {
            if (Lights <= 0)
            {
                UE_LOG(LogFirebird, Display, TEXT("FB_EVENT overrun P%d had no comeback left"), P->PlayerIndex + 1);
                EndRound(5);
                return;
            }
            --Lights;
            UE_LOG(LogFirebird, Display, TEXT("FB_EVENT comeback P%d lights_left=%d"), P->PlayerIndex + 1, Lights);
        }
        F.bSent = true;
        F.ClearIn = F.bHeld ? .3f : 0.f;
        float Yaw = 0.f;
        F.To = P->Checkpoint;
        if (PickBack(P, Players, F.To, Yaw)) Multi_Back(P, F.To, Yaw);
    }
    LiftPack = NewLiftPack;
    BleedPack = NewBleedPack;
    if (HeldSeats != WasHeld || LiftedSeats != WasLifted || Lights != WasLights || LiftPack != WasLiftPack || BleedPack != WasBleedPack) ForceNetUpdate();

    // test only (-FBAuto -FBDie=6): somebody falls every few seconds, so a short run shows many returns
    static const float Every = [] { float V = 0.f; if (FParse::Param(FCommandLine::Get(), TEXT("FBAuto"))) FParse::Value(FCommandLine::Get(), TEXT("FBDie="), V); return V; }();
    if (Every > 0.f && !bWaiting && Winner < 0 && !Players.IsEmpty() && (DieIn -= Dt) <= 0.f)
    {
        DieIn = Every;
        AFirebirdCharacter* P = Players[DieTurn++ % Players.Num()];
        if (!P->bDead) { P->ProtectedUntil = 0.f; P->Hurt(9999.f, P->GetActorLocation() + FVector(100, 0, 0)); }
    }
}
