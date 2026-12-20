"""The Ember Watch's playing brain. Only Claude models edit this file (see docs/AGENT_LEAGUE.md).

decide(s, mem) gets what a player could see this moment (s: hp, ammo, dash, score, visible rivals as
yaw/pitch/metres on screen...) and a dict it may keep notes in during the match. It returns one action:
frames to hold it, forward/right (-1..1), yaw/pitch (degrees), fire, aim, dash, jump, reload, fist, throw.
The runner limits turning to human speed, so snapping straight onto a target does not work.
"""


def decide(s, mem):
    if s["dead"] or s["countdown"] or not s["wave"]:
        return dict(frames=24)
    t = s["turn"]
    if not s["visible"]:
        stuck = s["speed"] < 60 and s["seconds"] > 5
        return dict(frames=9, forward=.85, yaw=62 if stuck else 0 if s["seconds"] < 5 else 15,
                    jump=stuck, pitch=-s["pitch"], reload=s["ammo"] < 3 and s["reload"] <= 0)
    target = min(s["visible"], key=lambda x: x["metres"])
    d = target["metres"]
    return dict(frames=6, yaw=target["yaw"], pitch=target["pitch"],
                forward=1 if d > 10 else -.2, right=.28 if t % 14 < 7 else -.28,
                fire=True, aim=True, fist=d < 1.9)
