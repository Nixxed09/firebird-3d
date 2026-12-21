#pragma once

// Server decisions, independent of rendering and input bindings.
namespace FBDeck
{
    enum Action : unsigned char { Invite = 1, Accept, Stop, Practice };
    enum Result { Ignore, Offer, StartPair, StartBot, Return };
    inline constexpr float OfferSeconds = 20.f;
    inline constexpr double HintSeconds = 3.;
    inline constexpr double HintCooldown = 9.;

    constexpr Result Decide(int ActionId, bool Current, bool Patrol, bool Active, bool Pending,
                            bool Recipient, bool Solo, int Seats, bool Ready)
    {
        if (!Current) return Ignore;
        if (Active) return ActionId == Stop ? Return : Ignore;
        if (!Patrol) return Ignore;
        if (Pending)
        {
            if (ActionId == Stop || Solo || !Ready || Seats != 2) return Return;
            return ActionId == Accept && Recipient ? StartPair : Ignore;
        }
        if (!Ready) return Ignore;
        if (Solo) return ActionId == Practice && Seats == 1 ? StartBot : Ignore;
        return ActionId == Invite && Seats == 2 ? Offer : Ignore;
    }

    constexpr bool MustReturn(bool Active, bool SamePair, float Remaining, bool Won)
    {
        return !SamePair || ((!Active || Won) && Remaining <= 0.f);
    }
}
