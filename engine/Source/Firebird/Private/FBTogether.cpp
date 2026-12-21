#include "FBTogether.h"
#include "FBHall.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "GameFramework/CharacterMovementComponent.h"

void AFirebirdCharacter::Server_PartyPress_Implementation(int32 Serial, int32 Button, int32 Beat)
{
    if (AFBHall* Hall = AFBHall::Get(GetWorld())) Hall->PartyPress(PlayerIndex,Serial,Button,Beat);
}

void AFBHall::PartyPress(int32 Seat, int32 Serial, int32 Button, int32 Beat)
{
    if (!HasAuthority() || bWaiting || Serial != Party.Serial || !(Together.Members & Together.Bit(Seat))) return;
    const bool Voting = Winner >= 0 && Together.Room == EFBGame::Party;
    const bool Found = Together.Game == EFBGame::Hide && !Together.Seeking(Seat) && (Together.Caught & Together.Bit(Seat));
    if (!Voting && (Countdown > 0 || Winner >= 0 || Beat != Party.Beat() ||
        (!Found && Together.Game != EFBGame::Festival))) return;
    Party.Press(Seat,Button,Voting,Found);
    ForceNetUpdate();
}

// A round restarts on a roster change. Rebalance around empty seats and never leave a missing seeker.
void AFBHall::TickFriends(float Dt, const TArray<AFirebirdCharacter*>& Players)
{
    auto& T = Together;
    int32 Mask = 0;
    for (const auto* P : Players) Mask |= T.Bit(P->PlayerIndex);
    if (T.Members != Mask || (Winner >= 0 && (Delay -= Dt) <= 0.f))
    {
        const EFBGame Room = T.Room;
        const bool Finished = Winner >= 0 && Mask == T.Members;
        if (Room == EFBGame::Party)
        {
            Party.Restart(Finished);
            // Two hunts per Quick Three would otherwise give the same child first turn forever.
            FriendTurn = Party.Set;
        }
        else if (Finished) ++Party.Set;
        T = FFBTogether();
        T.Room = Room;
        T.Members = Mask;
        ResetField();
        for (auto* P : Players) P->HallScore = 0;
        Winner = -1;
        NextLeg = 1;
        Wave = Countdown = 0;
        bWaiting = true;
    }
    if (Winner >= 0) { Countdown = FMath::CeilToInt(Delay); return; }
    if (bWaiting)
    {
        if (Players.Num() < 2) return;
        bWaiting = false;
        Delay = 4.f;
    }
    if (Delay > 0.f)
    {
        Delay -= Dt;
        Countdown = FMath::Max(0, FMath::CeilToInt(Delay));
        if (Countdown > 0) return;
        Wave = NextLeg;
        Party.Begin(Wave);
        T.Start(Mask, Wave, FriendTurn, Party.Key, Party.Set + (Party.Tournament() ? Wave-1 : 0));
        if (T.Game == EFBGame::Festival) T.Seconds = FBParty::Duration(Party.Key);
        if (T.Hunter) ++FriendTurn;
        for (auto* P : Players)
        {
            if (!P->bDead) P->Health = P->MaxHealth;
            P->Sparks = FMath::Max(120, P->Sparks);
            if (T.Game == EFBGame::Flags)
            {
                FVector Home = FBTogether::Flag(T.IsSun(P->PlayerIndex));
                // Spawn off the flag so a defender cannot block the pickup.
                Home.Y -= P->PlayerIndex >= 2 ? 485 : 245;
                P->Client_SendTo(Home, T.IsSun(P->PlayerIndex) ? 180.f : 0.f);
            }
        }
        UE_LOG(LogFirebird, Display, TEXT("FB_FRIENDS start %s round=%d seats=%d"), FBTogether::Title(T.Game), Wave, Mask);
        ForceNetUpdate();
    }
    int32 Seen = 0, Jumping = 0;
    int32 Gates[4] = {-1,-1,-1,-1};
    for (auto* P : Players)
    {
        if (T.Game == EFBGame::Festival)
        {
            const int32 Seat = P->PlayerIndex;
            if (!T.Bit(Seat) || P->bDead) continue;
            if (P->GetVelocity().Z > 60.f || FMath::Abs(P->GetVelocity().Z) > 120.f) Jumping |= T.Bit(Seat);
            for (int32 Site=0; Site<4; ++Site)
            {
                const FVector Delta = P->GetActorLocation() - FBParty::Gate(Site);
                if (Delta.Size2D() < 205. && FMath::Abs(Delta.Z) < 260.) Gates[Seat] = Site;
            }
        }
        else if (T.Game == EFBGame::Flags)
        {
            const FVector At = P->GetActorLocation();
            T.Flags(P->PlayerIndex, !P->bDead, FVector::Dist(At, FBTogether::Flag(true)) < 200.,
                FVector::Dist(At, FBTogether::Flag(false)) < 200.);
        }
        else if (!T.HeadStart && !P->bDead && T.Seeking(P->PlayerIndex))
        {
            for (auto* Q : Players)
            {
                if (Q->bDead || (T.Caught & T.Bit(Q->PlayerIndex))) continue;
                const FVector Eye = P->GetPawnViewLocation(), Target = Q->GetPawnViewLocation();
                const FVector Delta = Target - Eye;
                if (T.Game == EFBGame::Hide)
                {
                    if (Delta.Size() > 600. || FVector::DotProduct(P->GetBaseAimRotation().Vector(), Delta.GetSafeNormal()) < .77) continue;
                }
                else if (Delta.Size() > 175.) continue;
                FCollisionQueryParams Sight(SCENE_QUERY_STAT(FBTag), false, P);
                Sight.AddIgnoredActor(Q);
                if (!GetWorld()->LineTraceTestByChannel(Eye, Target, ECC_Visibility, Sight)) Seen |= T.Bit(Q->PlayerIndex);
            }
        }
    }
    if (T.Game == EFBGame::Festival)
    {
        const bool Finished = Party.TickGame(Dt,Mask,T.Sun,Gates,Jumping,T.Winners);
        T.Seconds = FBParty::Duration(Party.Key) - Party.Elapsed / 10;
        if (!Finished) return;
    }
    else if (!T.Advance(Dt, Seen)) return;
    int32 High = -1, Best = 0;
    for (auto* P : Players)
    {
        const int32 Seat = P->PlayerIndex;
        if (!T.Bit(Seat)) continue;
        int32 Award = (T.Winners & T.Bit(Seat)) ? 1 : 0;
        if (T.Room == EFBGame::Party && Party.Tournament())
        {
            Award *= 6;
            if (!T.Winners && FBParty::Teams(Party.Key)) Award = 3;
            if (T.Game == EFBGame::Festival && !FBParty::Teams(Party.Key))
            {
                int32 Ahead = 0;
                for (int32 I=0; I<4; ++I)
                    if ((Mask & T.Bit(I)) && Party.Points[I] > Party.Points[Seat]) ++Ahead;
                Award = Party.Points[Seat] > 0 ? 6 - 2*Ahead : 0;
            }
            if (Wave == Party.Length()) Award *= 2;
        }
        P->HallScore += Award;
        if (P->HallScore > High) { Best = P->PlayerIndex + 1; High = P->HallScore; }
        else if (P->HallScore == High) Best = 0;
        P->ForceNetUpdate();
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_FRIENDS finish %s winners=%d"), FBTogether::Title(T.Game), T.Winners);
    if (T.Room == EFBGame::Party && Wave < Party.Length())
    {
        ResetField();
        NextLeg = Wave + 1;
        Delay = 5.f;
        Countdown = 5;
        ForceNetUpdate();
        return;
    }
    EndRound(Best);
}

// The shield is built by standing together at the relay between waves. One layer absorbs one breach.
void AFBHall::TickBase(float Dt, const TArray<AFirebirdCharacter*>& Players)
{
    const FVector Core = FBTogether::Base();
    if (Delay > 0.f)
    {
        int32 Builders = 0;
        for (const auto* P : Players) if (!P->bDead && FVector::Dist(P->GetActorLocation(), Core) < 350.) ++Builders;
        Together.Fortify(Dt, Builders);
        return;
    }
    for (auto& Weak : Enemies)
    {
        auto* Enemy = Weak.Get();
        if (!Enemy || !Enemy->IsAlive() || Enemy->IsCracked() || FVector::Dist(Enemy->GetActorLocation(), Core) > 235.) continue;
        Together.Breach();
        Enemy->Destroy();
        Multi_Flare(Core, false);
        UE_LOG(LogFirebird, Display, TEXT("FB_BASE breach core=%d shield=%d"), Together.Core, Together.Shield);
        if (!Together.Core) { EndRound(5); return; }
    }
}
