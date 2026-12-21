#pragma once

// Real-time adaptation of tools/rivet.py::Player. The policy only receives
// self state and a projected contact, never an actor or a hidden location.
namespace FBRivet
{
    enum Club { None = -1, Crown, Foundry, Spire, Lantern, Fuse, Atlas, Vector, Count };

    struct View
    {
        double Speed = 0, Pitch = 0, YawError = 0, PitchError = 0, Metres = 0;
        int Ammo = 0, Score = 0;
        bool Visible = false, Reloading = false, CanThrow = false;
    };

    struct Action
    {
        int Frames = 5;
        double Forward = 0, Right = 0, Yaw = 0, Pitch = 0;
        bool Fire = false, Aim = false, Dash = false, Jump = false;
        bool Fist = false, Throw = false, Reload = false;
    };

    struct Mind
    {
        int Search = 0, Lock = 0;
        int Misses = 0, Waypoint = 0;
        bool Respawned = false;
        double Delay = 0;
        double Forward = 0, Right = 0;
        bool HoldAim = false, HoldFire = false;

        Action Decide(int Style, const View& V)
        {
            Action A;
            if (!V.Visible)
            {
                Lock = 0;
                ++Search;
                if (!Respawned && !V.Score && Search <= 4)
                {
                    constexpr int Frames[] = {17, 13, 11, 9};
                    constexpr double Turns[] = {0, -80, -26, -20};
                    A.Frames = Frames[Search-1];
                    A.Forward = .86;
                    A.Yaw = Turns[Search-1];
                    A.Jump = Search == 3 && Style != Lantern && Style != Spire;
                    return A;
                }
                const bool Stuck = V.Speed < 65;
                int Side = Style == Atlas || Style == Fuse || Style == Vector ? -1 : 1;
                if (Style == Atlas && (Search / 9) % 2) Side *= -1;
                A.Frames = 9;
                A.Forward = .85;
                A.Yaw = Side * (Stuck ? 66 : 19);
                A.Pitch = -V.Pitch;
                A.Jump = Stuck && Style != Lantern;
                A.Dash = (Style == Foundry || Style == Atlas) && Search % 8 == 0 && !Stuck;
                A.Reload = V.Ammo < 4 && !V.Reloading;
                return A;
            }
            ++Lock;
            const double D = V.Metres;
            const bool Beginner = Style == Lantern;
            A.Frames = Beginner ? 10 : Style == Spire ? 6 : 5;
            A.Yaw = V.YawError * (Beginner ? .6 : 1);
            A.Pitch = V.PitchError * (Beginner ? .6 : 1);
            A.Forward = Style == Foundry ? 1 : Style == Spire ? (D < 12 ? -.45 : 0) :
                Style == Atlas ? .7 : Style == Fuse ? .9 : Style == Vector ? (D > 8 ? .5 : -.25) : .2;
            const double Stride = Style == Foundry ? .22 : Style == Atlas ? .75 :
                Style == Fuse ? .5 : Style == Vector ? .65 : 0;
            A.Right = Stride * (Lock % 6 < 3 ? 1 : -1);
            A.Aim = Style == Spire || Style == Vector;
            A.Fire = !Beginner || Lock > 1;
            A.Dash = Style == Foundry && D > 5 && D < 9 && Lock == 1;
            A.Throw = Style == Fuse && D > 3 && D < 14 && V.CanThrow;
            A.Jump = Style == Fuse && Lock == 2;
            A.Fist = (Style == Foundry || Style == Fuse) && D < 1.8;
            A.Reload = !V.Ammo && !V.Reloading;
            return A;
        }
    };
}
