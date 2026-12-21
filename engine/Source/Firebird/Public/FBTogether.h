#pragma once

#include "CoreMinimal.h"
#include "FBTogether.generated.h"

// The room advertises one activity. Party Night changes the current game without travelling.
UENUM()
enum class EFBGame : uint8 { None, Party, Flags, Hide, Infection, Defense, Festival };

namespace FBTogether
{
    inline const TCHAR* Title(EFBGame Game)
    {
        switch (Game)
        {
        case EFBGame::Party: return TEXT("PARTY NIGHT");
        case EFBGame::Flags: return TEXT("CAPTURE THE FLAG");
        case EFBGame::Hide: return TEXT("HIDE AND SEEK");
        case EFBGame::Infection: return TEXT("INFECTION");
        case EFBGame::Defense: return TEXT("BASE DEFENSE");
        default: return TEXT("");
        }
    }

    inline FVector Flag(bool Sun) { return FVector(Sun ? 1350 : -1350, -575, 110); }
    inline FVector Base() { return FVector(0,0,105); }
}

// Player sets use one bit per seat. The host samples positions and sight, this state drives both HUDs.
USTRUCT()
struct FFBTogether
{
    GENERATED_BODY()
    UPROPERTY() EFBGame Room = EFBGame::None;
    UPROPERTY() EFBGame Game = EFBGame::None;
    UPROPERTY() int32 Members = 0;
    UPROPERTY() int32 Sun = 0;
    UPROPERTY() int32 Hunter = 0;
    UPROPERTY() int32 Caught = 0;
    UPROPERTY() int32 SunRunner = -1;
    UPROPERTY() int32 MoonRunner = -1;
    UPROPERTY() int32 SunGoals = 0;
    UPROPERTY() int32 MoonGoals = 0;
    UPROPERTY() int32 Seconds = 0;
    UPROPERTY() int32 HeadStart = 0;
    UPROPERTY() int32 Round = 0;
    UPROPERTY() int32 Winners = 0;
    UPROPERTY() int32 Core = 100;
    UPROPERTY() int32 Shield = 0;
    // Host timers. Only whole seconds and visible changes need to travel.
    float TimeLeft = 0.f;
    float Build = 0.f;

    static int32 Bit(int32 Seat) { return Seat >= 0 && Seat < 4 ? 1 << Seat : 0; }
    bool Versus() const { return Room != EFBGame::None && Room != EFBGame::Defense; }
    bool Unarmed() const { return Game == EFBGame::Hide || Game == EFBGame::Infection || Game == EFBGame::Festival; }
    bool IsSun(int32 Seat) const { return (Sun & Bit(Seat)) != 0; }
    bool Seeking(int32 Seat) const { return ((Game == EFBGame::Hide ? Hunter : Caught) & Bit(Seat)) != 0; }
    bool Blind(int32 Seat) const { return HeadStart > 0 && Seeking(Seat); }
    int32 Target() const { return Room == EFBGame::Party ? 1 : 2; }

    void Start(int32 Players, int32 Leg, int32 Turn, int32 PartyKey = -1, int32 TeamOffset = 0)
    {
        const EFBGame Choice = Room;
        *this = FFBTogether();
        Room = Choice;
        Members = Players;
        Round = Leg;
        const int32 Key = PartyKey >= 0 ? PartyKey : Leg-1;
        Game = Room == EFBGame::Party ? (Key == 0 ? EFBGame::Flags : Key == 1 ? EFBGame::Hide :
            Key == 2 ? EFBGame::Infection : EFBGame::Festival) : Room;
        int32 Count = 0;
        for (int32 I=0; I<4; ++I)
            if (Players & Bit(I))
            {
                ++Count;
            }
        if (Count == 0) return;
        int32 Rank = 0;
        for (int32 I=0; I<4; ++I)
            if (Players & Bit(I))
            {
                const int32 Position = (Rank++ + TeamOffset) % Count;
                // Rotate partners as well as sides for a four-player cup.
                const int32 TeamMask = Count == 4 ? (TeamOffset%3 == 1 ? 3 : TeamOffset%3 == 2 ? 9 : 5) : 5;
                if (TeamMask & Bit(Count == 4 ? Rank-1 : Position)) Sun |= Bit(I);
            }
        if (Game == EFBGame::Festival) return;
        if (Game == EFBGame::Flags) Seconds = Room == EFBGame::Party ? 45 : 90;
        else
        {
            int32 Pick = Turn % Count;
            for (int32 I=0; I<4; ++I)
                if ((Players & Bit(I)) && Pick-- == 0) { Hunter = Caught = Bit(I); break; }
            HeadStart = Game == EFBGame::Hide ? 12 : 5;
            Seconds = Game == EFBGame::Hide ? 45 : 40;
        }
        TimeLeft = float(Seconds + HeadStart);
    }

    // A flag returns immediately when the carrier falls. Reaching home always scores,
    // even if both flags are in flight, so two players cannot deadlock.
    void Flags(int32 Seat, bool Alive, bool AtSun, bool AtMoon)
    {
        const bool Gold = IsSun(Seat);
        int32& Carrier = Gold ? SunRunner : MoonRunner;
        if (!Alive) { if (Carrier == Seat) Carrier = -1; return; }
        if (Carrier == -1 && (Gold ? AtMoon : AtSun)) Carrier = Seat;
        else if (Carrier == Seat && (Gold ? AtSun : AtMoon))
        {
            ++(Gold ? SunGoals : MoonGoals);
            Carrier = -1;
        }
    }

    // Award one star to every winner, including every surviving runner. Zero means a flag draw.
    bool Advance(float Dt, int32 Seen)
    {
        TimeLeft = FMath::Max(0.f, TimeLeft - Dt);
        const int32 Left = FMath::CeilToInt(TimeLeft);
        if (HeadStart > 0) { HeadStart = FMath::Max(0,Left-Seconds); return false; }
        Seconds = Left;
        if (Game == EFBGame::Flags)
        {
            if (Seconds && SunGoals < Target() && MoonGoals < Target()) return false;
            Winners = SunGoals == MoonGoals ? 0 : SunGoals > MoonGoals ? Sun : Members & ~Sun;
        }
        else
        {
            Caught |= Seen & Members;
            if (Seconds && Members != Caught) return false;
            Winners = Members == Caught ? Hunter : Members & ~Caught;
        }
        return true;
    }

    void Fortify(float Dt, int32 Builders)
    {
        if (Shield >= 40 || !Builders) return;
        Build += Dt * Builders;
        if (Build >= .8f) { Shield += 10; Build -= .8f; }
    }
    void Breach()
    {
        const int32 Blocked = FMath::Min(Shield,20);
        Shield -= Blocked;
        Core = FMath::Max(0, Core - (20-Blocked));
    }
};
