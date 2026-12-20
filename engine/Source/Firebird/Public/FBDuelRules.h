#pragma once

#include "CoreMinimal.h"

// Duel rule sets the family can compare blind (docs/SHOOTER_RESEARCH.md, R11 in docs/REBOOT_PLAN.md).
// Read from Content/Firebird/Data/Duel/duel-rules.v1.json. V on the end-of-match screen flips through
// its family_test list, shown only as letters. Bots and experiments override with environment
// settings: FB_DUEL_RULES=<preset>, FB_DUEL_TAGS, FB_DUEL_HEAL (0/1), FB_DUEL_DAMAGE (scale).
struct FFBDuelRules
{
    FString Name = TEXT("classic");
    int32 Tags = 3;            // tags to win a duel
    bool bHealOnTag = false;   // the tagger's health refills when a tag lands
    float Damage = 1.f;        // scale on player-on-player damage in a duel

    // The rules in force. The family's choice survives a rematch (same process).
    static const FFBDuelRules& Get();
    // Next set in family_test; returns its letter (A, B, ...).
    static TCHAR Flip();
    // Letter of the current set in family_test, or 0 when experiments override it.
    static TCHAR Letter();
};
