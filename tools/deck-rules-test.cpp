// Standalone, no editor required. Compile as C++17 or later.
#include "../engine/Source/Firebird/Public/FBDeckRules.h"
#include <cstdio>
using namespace FBDeck;
int main()
{
    unsigned checked = 0;
    // All RPC byte values, stale requests, wrong map/mode, dead players,
    // spectators, partial joins and ownership permutations.
    for (int action = 0; action < 256; ++action)
    for (int count = 0; count <= 4; ++count)
    for (int flags = 0; flags < 128; ++flags)
    {
        const bool current = flags & 1, patrol = flags & 2, playing = flags & 4,
            pending = flags & 8, recipient = flags & 16, solo = flags & 32, ready = flags & 64;
        const Result result = Decide(action, current, patrol, playing, pending, recipient, solo, count, ready);
        if (!current && result != Ignore) return 1;
        if (result == StartBot && !(action == Practice && solo && count == 1 && ready && patrol && !playing && !pending)) return 2;
        if (result == StartPair && !(action == Accept && recipient && !solo && count == 2 && ready && patrol && pending && !playing)) return 3;
        if (result == Offer && !(action == Invite && !solo && count == 2 && ready && patrol && !pending && !playing)) return 4;
        if (playing && result != (current && action == Stop ? Return : Ignore)) return 5;
        ++checked;
    }
    static_assert(Decide(Invite,true,true,false,false,false,false,2,true) == Offer);
    static_assert(Decide(Accept,true,true,false,true,true,false,2,true) == StartPair);
    static_assert(Decide(Accept,true,true,false,true,false,false,2,true) == Ignore);
    static_assert(Decide(Stop,true,true,false,true,true,false,2,true) == Return);
    static_assert(Decide(Practice,true,true,false,false,false,true,1,true) == StartBot);
    static_assert(MustReturn(false,true,0,false));
    static_assert(!MustReturn(false,true,.01f,false));
    static_assert(MustReturn(true,false,10,false));
    static_assert(!MustReturn(true,true,0,false));
    static_assert(MustReturn(true,true,0,true));
    static_assert(!MustReturn(true,true,.01f,true));
    std::printf("DECK_RULES_PASS permutations=%u scenarios=11\n", checked);
}
