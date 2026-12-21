// Play styles: whose rules the game plays by. Style 0 is NIX, the game exactly as Phoenix locked it
// (docs/MOVEMENT_LOCK.md); it is built in and no file can change it. Every other style is a set of
// multipliers on top of NIX, read from a small text file on this computer, so each person can have the
// game the way they like it and the family can switch between them in Settings.
//   run, dash   how fast you move. In a LAN game the host's style sets these for everyone, so a match is fair.
//   look, aim   how fast your own view turns, from the hip and down the sights. Always your own style's.
#pragma once
#include "CoreMinimal.h"

struct FFBPlayStyle
{
    FString Name = TEXT("NIX");
    float Run = 1.f, Dash = 1.f, Look = 1.f, AimLook = 1.f;
};

namespace FBPlayStyles
{
    int32 Num();
    const FFBPlayStyle& Get(int32 Id);   // any number is safe: out of range gives NIX
    FString ConfigPath();                // %LOCALAPPDATA%\FirebirdCoop\playstyles.ini
}
