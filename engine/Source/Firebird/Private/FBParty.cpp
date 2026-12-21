#include "FBParty.h"

namespace FBParty
{
    const TCHAR* Name(int32 Game)
    {
        static const TCHAR* const Names[Count] = {
            TEXT("Capture the Flag"), TEXT("Hide and Seek"), TEXT("Infection"),
            TEXT("Bell Relay"), TEXT("Lantern Draw"), TEXT("Roofline Run"),
            TEXT("Bucket Brigade"), TEXT("Lucky Freight"), TEXT("Echo Steps"),
            TEXT("Hold the Light"), TEXT("Windfall"), TEXT("Gearworks"),
            TEXT("Switchyard"), TEXT("Mask Parade"), TEXT("Catch the Chime"), TEXT("Beacon Break")
        };
        return Names[Game & 15];
    }
    const TCHAR* Rule(int32 Game)
    {
        static const TCHAR* const Tips[Count] = {
            TEXT("Take their flag to HOME"), TEXT("Hide before the seeker looks"), TEXT("Tag the runners"),
            TEXT("Run through the bells in order. Three bells score a lap."),
            TEXT("Pick a lantern. Middle earns 1. Sides hide 0 or 3."),
            TEXT("Race to each gate. Jump inside for a bonus."),
            TEXT("Run from the pump to the fire. Repeat to help your team."),
            TEXT("Bank 1 or pick a mystery crate worth 0 to 5."),
            TEXT("Remember the pattern. Repeat it when the bells go dark."),
            TEXT("Stand in the light. Only one team inside scores."),
            TEXT("Pick shelter for 1 or follow the wind for 3."),
            TEXT("Turn each gear to match the lock. Each tap turns one notch."),
            TEXT("Send your cart to the matching dock. Watch for a switch!"),
            TEXT("Track the star as it swaps places. Pick its final gate."),
            TEXT("Press the lit bell once when it says RING."),
            TEXT("Light all three fires. First team to the last bell wins.")
        };
        return Tips[Game & 15];
    }
    FString FormatName(int32 Format)
    {
        switch (Format)
        {
        case Quick: return TEXT("Quick Three");
        case Cup: return TEXT("4-game Cup");
        case Tour: return TEXT("Grand Tour");
        case Custom: return TEXT("Pick three");
        default: return Name(Format - Single);
        }
    }
    int32 Duration(int32 Game)
    {
        static const int32 Times[Count] = {45,45,40,60,40,60,60,48,60,60,50,75,60,50,45,75};
        return Times[Game & 15];
    }
    bool Teams(int32 Game)
    {
        return Game == Flags || Game == Relay || Game == Water || Game == Hold || Game == Rails || Game == Beacon;
    }
    bool Buttons(int32 Game)
    {
        return Game == Lantern || Game == Freight || Game == Echo || Game == Wind ||
            Game == Gears || Game == Rails || Game == Masks || Game == Chime;
    }
    FVector Gate(int32 Index)
    {
        static const FVector Sites[] = { {-1350,-575,110}, {1350,-575,110}, {1350,575,110}, {-1350,575,110} };
        return Sites[Index & 3];
    }
}

int32 FFBParty::Length() const
{
    return Format == FBParty::Tour ? 16 : Format == FBParty::Cup ? 4 : Format >= FBParty::Single ? 1 : 3;
}

int32 FFBParty::RoundKey(int32 Leg) const
{
    if (Format >= FBParty::Single) return (Format - FBParty::Single) & 15;
    const int32 Index = FMath::Clamp(Leg - 1, 0, Length() - 1);
    if (Format == FBParty::Quick) return Index;
    if (Format == FBParty::Custom) return (CustomOrder >> (4 * Index)) & 15;
    // Shuffle by rotation without repeats. The final game always pays double.
    if (Format == FBParty::Cup)
    {
        const int32 Order[] = {Set % 2 ? FBParty::Rooftop : FBParty::Hide, FBParty::Lantern, FBParty::Flags, FBParty::Relay};
        return Order[Index];
    }
    static const int32 Tour[] = {5,4,0,8,7,6,1,10,9,11,13,12,2,14,3,15};
    return Index == 15 ? int32(FBParty::Beacon) : Tour[(Index + 3 * Set) % 15];
}

int32 FFBParty::Option(int32 Button) const
{
    if (Button == 1) return Format;
    if (Button == 2) return Format == FBParty::Cup ? FBParty::Quick : FBParty::Cup;
    const int32 Surprise = FBParty::Single + 3 + (Set * 5 + 1) % 13;
    return Surprise == Format ? int32(FBParty::Tour) : Surprise;
}

int32 FFBParty::Votes(int32 Button) const
{
    int32 N = 0;
    for (int32 I=0; I<4; ++I) if (VoteOf(I) == Button) ++N;
    return N;
}

int32 FFBParty::Resolve() const
{
    int32 Best = Format, High = 0;
    for (int32 B=1; B<=3; ++B)
    {
        const int32 V = Votes(B), Choice = Option(B);
        if (V > High || (V && V == High && (LastPlayed[Choice] < LastPlayed[Best] ||
            (LastPlayed[Choice] == LastPlayed[Best] && Choice < Best))))
        {
            Best = Choice;
            High = V;
        }
    }
    return Best;
}

void FFBParty::Restart(bool Finished)
{
    if (Finished)
    {
        LastPlayed[Format] = Set + 1;
        Format = Resolve();
        ++Set;
    }
    ++Serial;
    Ballots = 0;
    Key = RoundKey(1);
}

void FFBParty::Begin(int32 Leg)
{
    ++Serial;
    Key = RoundKey(Leg);
    Elapsed = 0;
    Clock = 0.f;
    HoldingTeam = 0;
    HoldTime = 0.f;
    Ballots = 0;
    for (int32 I=0; I<4; ++I)
    {
        Points[I] = Progress[I] = Pick[I] = Rhythm[I] = 0;
        InputBeat[I] = -1;
    }
}

int32 FFBParty::Beat() const
{
    if (Key == FBParty::Chime) return Elapsed < 240 ? Elapsed/30 : 8+(Elapsed-240)/21;
    return Elapsed / (Key == FBParty::Echo ? 150 : Key == FBParty::Rails ? 40 :
        Key == FBParty::Lantern || Key == FBParty::Freight ? 80 : 100);
}

int32 FFBParty::Correct(int32 Step) const
{
    const uint32 X = uint32(Set+1)*374761393u + uint32(Key+1)*668265263u + uint32(Step+1)*2246822519u;
    const uint32 Roll = ((X ^ (X >> 13)) * 1274126177u) >> 8;
    // Two mystery sides have equal odds. The middle is the guaranteed point.
    if (Key == FBParty::Wind || Key == FBParty::Lantern) return (Roll & 1) ? 1 : 3;
    const int32 Value = 1 + int32(Roll) % 3;
    if (Key == FBParty::Gears && Step % 3 == 2 && Value == 1 &&
        Correct(Step-1) == 1 && Correct(Step-2) == 1) return 2;
    return Value;
}

int32 FFBParty::Target(int32 Seat) const
{
    const int32 N = Progress[Seat];
    switch (Key)
    {
    case FBParty::Relay: return (Elapsed < 300 ? N : 3 - N) & 3;
    case FBParty::Rooftop: return (N + (Elapsed >= 300 ? 1 : 0)) & 3;
    case FBParty::Water: return N % 2 ? 2 : Elapsed >= 300 ? 3 : 0;
    case FBParty::Hold: return (Elapsed/100) & 3;
    default: return FMath::Min(N,3);
    }
}

void FFBParty::Press(int32 Seat, int32 Button, bool Voting, bool Found)
{
    if (Seat < 0 || Seat >= 4 || Button < 1 || Button > 3) return;
    if (Voting)
    {
        const int32 Shift = Seat * 2;
        Ballots = (Ballots & ~(3 << Shift)) | (Button << Shift);
        return;
    }
    if (Found)
    {
        if (Button == Correct(Rhythm[Seat])) ++Rhythm[Seat];
        return;
    }
    const int32 B = Beat();
    if (Key == FBParty::Echo)
    {
        int32& N = Progress[Seat];
        if (Elapsed % 150 < 50 || N < 0 || N >= B+3) return;
        if (Button == Correct(B*7 + N)) { ++Points[Seat]; ++N; }
        else N = -1;
    }
    else if (Key == FBParty::Gears)
    {
        int32& Value = Progress[Seat];
        const int32 Place = Button == 1 ? 100 : Button == 2 ? 10 : 1;
        Value += (Value / Place % 10 == 2 ? -2 : 1) * Place;
        if (Value == 100*Correct(Points[Seat]*3)+10*Correct(Points[Seat]*3+1)+Correct(Points[Seat]*3+2)-111)
        {
            ++Points[Seat];
            Value = 0;
        }
    }
    else if (Key == FBParty::Chime)
    {
        if (InputBeat[Seat] == B) return;
        InputBeat[Seat] = B;
        Pick[Seat] = Button;
        const int32 Phase = Elapsed < 240 ? Elapsed%30 : (Elapsed-240)%21;
        if (Phase >= 11 && Button == Correct(B)) ++Points[Seat];
    }
    else if (FBParty::Buttons(Key) && (Key != FBParty::Masks || Elapsed % 100 >= 60))
        Pick[Seat] = Button;
}

namespace
{
    int32 BellAt(int32 B, int32 Set)
    {
        return ((B * 5 + Set) % 6);
    }

    int32 Swap(int32 From, int32 Pair)
    {
        const int32 Next = Pair % 3 + 1;
        return From == Pair ? Next : From == Next ? Pair : From;
    }
}

bool FFBParty::TickGame(float Dt, int32 Members, int32 Sun, const int32 At[4], int32 Jumping, int32& Winners)
{
    const int32 OldBeat = Beat();
    const int32 Limit = 10 * FBParty::Duration(Key);
    Clock += Dt;
    Elapsed = FMath::Min(Limit, FMath::FloorToInt(Clock*10.f));
    bool Finish = Elapsed >= Limit;
    int32 Inside = 0;
    for (int32 I=0; I<4; ++I)
    {
        if (!(Members & (1<<I))) continue;
        if (At[I] == Target(I))
        {
            Inside |= 1<<I;
            int32& N = Progress[I];
            switch (Key)
            {
            case FBParty::Relay: ++N; Points[I] = N / 3; break;
            case FBParty::Water: ++N; Points[I] = N / 2; break;
            case FBParty::Rooftop: ++N; Points[I] += (Jumping & (1<<I)) ? 2 : 1; break;
            case FBParty::Beacon:
                ++N; Points[I] = N;
                if (N >= 4) Finish = true;
                break;
            default: break;
            }
        }
        if (OldBeat != Beat())
        {
            const int32 Choice = Pick[I];
            const int32 Lucky = Correct(OldBeat);
            if (Choice)
            {
                switch (Key)
                {
                case FBParty::Lantern:
                    Points[I] += Choice == 2 ? 1 : Choice == (Lucky == 1 ? 1 : 3) ? 3 : 0;
                    break;
                case FBParty::Freight:
                    Points[I] += Choice == 2 ? 1 : Choice == 1 ? BellAt(OldBeat,Set) : 5-BellAt(OldBeat,Set);
                    break;
                case FBParty::Wind:
                    Points[I] += Choice == 2 ? 1 : Choice == (Lucky == 1 ? 1 : 3) ? 3 : 0;
                    break;
                case FBParty::Rails: if (Choice == Lucky) ++Points[I]; break;
                case FBParty::Masks:
                    if (Choice == Swap(Swap(Correct(OldBeat*3),Correct(OldBeat*3+1)),Correct(OldBeat*3+2))) ++Points[I];
                    break;
                default: break;
                }
            }
            if (Key == FBParty::Echo) Progress[I] = 0;
            Pick[I] = 0;
        }
    }
    if (Key == FBParty::Hold)
    {
        const int32 Gold = Inside & Sun, Blue = Inside & ~Sun;
        const int32 Team = Gold && !Blue ? 1 : Blue && !Gold ? 2 : 0;
        if (Team != HoldingTeam || OldBeat != Beat()) HoldTime = 0.f;
        HoldingTeam = Team;
        if (Team) HoldTime += Dt;
        const int32 Seconds = FMath::FloorToInt(HoldTime + .0001f);
        if (Seconds > 0)
        {
            HoldTime -= Seconds;
            for (int32 I=0; I<4; ++I) if (Inside & (1<<I)) { Points[I] += Seconds; break; }
        }
    }
    if (!Finish) return false;
    if (FBParty::Teams(Key))
    {
        ShareTeamScore(Sun);
        ShareTeamScore(Members & ~Sun);
    }
    int32 High = 0;
    Winners = 0;
    for (int32 I=0; I<4; ++I)
    {
        if (!(Members & (1<<I))) continue;
        if (Points[I] > High) { High = Points[I]; Winners = 0; }
        if (High && Points[I] == High) Winners |= 1<<I;
    }
    if (Winners == Members) Winners = 0;
    return true;
}

void FFBParty::ShareTeamScore(int32 Mask)
{
    int32 Total = 0;
    for (int32 I=0; I<4; ++I) if (Mask & (1<<I))
        Total = Key == FBParty::Beacon ? FMath::Max(Total,Points[I]) : Total + Points[I];
    for (int32 I=0; I<4; ++I) if (Mask & (1<<I)) Points[I] = Total;
}

FString FFBParty::Hint(int32 Seat) const
{
    const int32 B = Beat(), N = Progress[Seat];
    switch (Key)
    {
    case FBParty::Lantern: return FString::Printf(TEXT("Mystery   /   Bank 1   /   Mystery    %ds"),8-Elapsed%80/10);
    case FBParty::Freight: return FString::Printf(TEXT("Crate A   /   Bank 1   /   Crate B    %ds"),8-Elapsed%80/10);
    case FBParty::Echo:
    {
        if (Elapsed % 150 >= 50)
            return N < 0 ? TEXT("Missed! Watch for the next pattern") : N == B+3 ? TEXT("Perfect!") :
                FString::Printf(TEXT("Your turn!    %d / %d"),N,B+3);
        FString Line = TEXT("Remember    ");
        for (int32 I=0; I<B+3; ++I) Line += FString::Printf(TEXT("  %d"),Correct(B*7+I));
        return Line;
    }
    case FBParty::Wind:
    {
        const bool Left = Correct(B)==1;
        const bool Reverse = Correct(B+42)==1 && Correct(B+91)==1;
        return FString::Printf(TEXT("Wind likely %s    |    2 for shelter    %ds"),Left != Reverse ? TEXT("LEFT") : TEXT("RIGHT"),10-Elapsed%100/10);
    }
    case FBParty::Gears:
        return FString::Printf(TEXT("Wheels  %03d      Match  %d%d%d"),N+111,Correct(Points[Seat]*3),Correct(Points[Seat]*3+1),Correct(Points[Seat]*3+2));
    case FBParty::Rails:
        return FString::Printf(TEXT("Dock %d   |   %ds to send"),Elapsed >= 300 && Elapsed%40<14 ? Correct(B)%3+1 : Correct(B),4-Elapsed%40/10);
    case FBParty::Masks:
    {
        const int32 Step = Elapsed % 100;
        const int32 Pair = Correct(3*B + (Step<40 ? 1 : 2));
        return Step < 20 ? FString::Printf(TEXT("Star starts at %d"),Correct(B*3)) :
            Step < 60 ? FString::Printf(TEXT("Swap %d and %d"),Pair,Pair%3+1) : TEXT("Where is the star? Pick now");
    }
    case FBParty::Chime:
        return FString::Printf(TEXT("Bell %d   |   %s"),Correct(B),Pick[Seat] ? TEXT("Wait") :
            (Elapsed < 240 ? Elapsed%30 : (Elapsed-240)%21) >= 11 ? TEXT("RING!") : TEXT("Ready ..."));
    case FBParty::Hold: return FString::Printf(TEXT("Light moves in %ds"),10-Elapsed%100/10);
    case FBParty::Relay: return FString::Printf(TEXT("Bell  %d / 3"),N%3+1);
    case FBParty::Water: return N%2 ? TEXT("Carry water to the fire") : TEXT("Fill your bucket");
    case FBParty::Beacon: return N >= 3 ? TEXT("Ring the final bell!") : FString::Printf(TEXT("Light beacon %d / 3"),N+1);
    default: return TEXT("Jump into a gate for +2");
    }
}

// Executed by the frontend walk. Feed the host rules inputs, never the desired result.
bool FBParty::CheckRounds()
{
    FFBParty Test;
    Test.Format = Tour;
    int32 All = 0;
    for (int32 Leg=1; Leg<=Test.Length(); ++Leg) All |= 1 << Test.RoundKey(Leg);
    if (All != 65535 || Test.RoundKey(16) != Beacon) return false;
    Test.Format = Single + int32(Hold);
    Test.Begin(1);
    int32 Result = 0;
    const int32 Pair[4] = {0,0,-1,-1}, Contested[4] = {0,0,0,-1};
    Test.TickGame(.75f,7,3,Pair,0,Result);
    Test.TickGame(.25f,7,3,Contested,0,Result);
    Test.TickGame(.75f,7,3,Pair,0,Result);
    if (Test.Points[0] || Test.Points[1]) return false;
    Test.TickGame(.25f,7,3,Pair,0,Result);
    if (Test.Points[0]+Test.Points[1] != 1) return false;
    Test.Format = Quick;
    Test.Press(0,1,true,false);
    Test.Press(0,2,true,false);
    Test.Press(1,1,true,false);
    if (Test.Votes(1)!=1 || Test.Votes(2)!=1) return false;
    Test.Restart(true);
    if (Test.Format != Cup || Test.Ballots || Test.Resolve() != Cup) return false;
    for (int32 Game = Relay; Game <= Beacon; ++Game)
    {
        Test.Format = Single + Game;
        Test.Begin(1);
        int32 Winners = 0;
        bool Done = false;
        for (int32 Frame=0; Frame<800 && !Done; ++Frame)
        {
            const int32 B = Test.Beat();
            int32 Button = 2;
            if (Game == Chime && (Test.Elapsed<240 ? Test.Elapsed%30 : (Test.Elapsed-240)%21)<12) Button=0;
            else if (Game == Chime || Game == Rails) Button = Test.Correct(B);
            else if (Game == Echo) Button = Test.Correct(B*7+Test.Progress[0]);
            else if (Game == Gears)
            {
                const int32 Goal = Test.Points[0]*3;
                Button = Test.Progress[0]/100+1 != Test.Correct(Goal) ? 1 :
                    Test.Progress[0]/10%10+1 != Test.Correct(Goal+1) ? 2 : 3;
            }
            else if (Game == Masks) Button = Swap(Swap(Test.Correct(B*3),Test.Correct(B*3+1)),Test.Correct(B*3+2));
            Test.Press(0,Button,false,false);
            const int32 At[4] = {Test.Target(0),-1,-1,-1};
            Done = Test.TickGame(.1f,3,1,At,0,Winners);
        }
        if (!Done || Winners != 1 || Test.Points[0] <= 0 || Test.Points[1] != 0) return false;
        Test.Begin(1);
        const int32 Empty[4] = {-1,-1,-1,-1};
        if (!Test.TickGame(90.f,3,1,Empty,0,Winners) || Winners) return false;
    }
    return true;
}
