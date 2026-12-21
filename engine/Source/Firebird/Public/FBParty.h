#pragma once

#include "CoreMinimal.h"
#include "FBParty.generated.h"

// A playlist is a room setting, never a map or an activity ID. Game keys are stable.
namespace FBParty
{
    enum : int32 { Quick = 0, Cup, Tour, Custom, Single, Count = 16, Formats = Single + Count };
    enum : int32 { Flags = 0, Hide, Infection, Relay, Lantern, Rooftop, Water, Freight,
        Echo, Hold, Wind, Gears, Rails, Masks, Chime, Beacon };
    const TCHAR* Name(int32 Game);
    const TCHAR* Rule(int32 Game);
    FString FormatName(int32 Format);
    int32 Duration(int32 Game);
    bool Teams(int32 Game);
    bool Buttons(int32 Game);
    FVector Gate(int32 Index);
    bool CheckRounds();
}

// Four seats. Only the host changes scores, schedules and ballots. All HUD hints
// derive from this replicated state, never a separate client-side timer or draw.
USTRUCT()
struct FFBParty
{
    GENERATED_BODY()
    UPROPERTY() int32 Format = 0;
    UPROPERTY() int32 CustomOrder = 0x210;
    UPROPERTY() int32 Serial = 0;
    UPROPERTY() int32 Set = 0;
    UPROPERTY() int32 Key = 0;
    UPROPERTY() int32 Elapsed = 0; // tenths, only sent for timed mini-games
    UPROPERTY() int32 Ballots = 0;
    UPROPERTY() int32 Points[4] = {};
    UPROPERTY() int32 Progress[4] = {};
    UPROPERTY() int32 Pick[4] = {};
    UPROPERTY() int32 Rhythm[4] = {};
    int32 LastPlayed[FBParty::Formats] = {};
    int32 InputBeat[4] = {-1,-1,-1,-1};
    int32 HoldingTeam = 0;
    float HoldTime = 0.f;
    float Clock = 0.f;

    bool Tournament() const { return Format == FBParty::Cup || Format == FBParty::Tour; }
    int32 Length() const;
    int32 RoundKey(int32 Leg) const;
    int32 Option(int32 Button) const;
    int32 VoteOf(int32 Seat) const { return (Ballots >> (2 * Seat)) & 3; }
    int32 Votes(int32 Button) const;
    int32 Resolve() const;
    void Restart(bool Finished);
    void Begin(int32 Leg);
    int32 Beat() const;
    int32 Target(int32 Seat) const;
    int32 Correct(int32 Step) const;
    FString Hint(int32 Seat) const;
    void Press(int32 Seat, int32 Button, bool Voting, bool Found);
    bool TickGame(float Dt, int32 Members, int32 Sun, const int32 At[4], int32 Jumping, int32& Winners);
    void ShareTeamScore(int32 Mask);
};
