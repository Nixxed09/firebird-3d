// Generated from GamesOS/projects/firebird-coop/play-menu/modes.json
    {{TEXT("Story"), TEXT("Campaign"), TEXT("gold"), TEXT("Take back Ashgate, alone or with friends.")}, {
        {{TEXT("Take Back the Town"), TEXT("Full campaign"), TEXT("square"), TEXT("Fight from the town gate to the burning palace.")}, TEXT("town_march"), TEXT("host_town_march"), 0},
        {{TEXT("The Assay Heist"), TEXT("Town square"), TEXT("street"), TEXT("Stop the gold thieves before their wagon leaves.")}, TEXT("contract_bank"), TEXT("host_contract_bank"), 0},
        {{TEXT("Save the Water Line"), TEXT("Canal"), TEXT("bridge"), TEXT("Get the pumps running before the docks burn.")}, TEXT("contract_fire"), TEXT("host_contract_fire"), 0},
        {{TEXT("Giants' Gauntlet"), TEXT("Three bosses"), TEXT("giant"), TEXT("Face three giants back to back in the square.")}, TEXT("town_giants"), TEXT("host_town_giants"), 0},
    }},
    {{TEXT("Co-op"), TEXT("Solo or team"), TEXT("vault"), TEXT("Hold the line together against waves of Hollows.")}, {
        {{TEXT("The Square"), TEXT("Day"), TEXT("street"), TEXT("Survive three waves and face the Forge Titan.")}, TEXT("town_day"), TEXT("host_town_day"), 1},
        {{TEXT("Night of the Fire"), TEXT("Night"), TEXT("night"), TEXT("Defend the palace steps as Ashgate burns.")}, TEXT("town_fire"), TEXT("host_town_fire"), 1},
        {{TEXT("The Morning After"), TEXT("Dawn"), TEXT("ash"), TEXT("Drive the last crews from the ruins.")}, TEXT("town_ash"), TEXT("host_town_ash"), 1},
        {{TEXT("The Vault"), TEXT("Underground"), TEXT("vault"), TEXT("Keep the Bell Engine safe beneath the town.")}, TEXT("town_vault"), TEXT("host_town_vault"), 1},
        {{TEXT("Zombie Swarms"), TEXT("The furnace"), TEXT("horde"), TEXT("Keep one player standing through five swarms.")}, TEXT("solo_horde"), TEXT("horde"), 0},
    }},
    {{TEXT("Duel"), TEXT("1 vs 1"), TEXT("night"), TEXT("Face a friend or the computer. First to three tags wins.")}, {
        {{TEXT("Twin Yards"), TEXT("Day"), TEXT("twin"), TEXT("Race across the open courtyard to catch your rival.")}, TEXT("town_twin_day"), TEXT("host_town_twin_day"), 3},
        {{TEXT("Twin Yards"), TEXT("Night"), TEXT("dark"), TEXT("Slip through the cellar and cross the roof bridge.")}, TEXT("town_twin_night"), TEXT("host_town_twin_night"), 3},
        {{TEXT("The Skylark"), TEXT("Airship"), TEXT("sky"), TEXT("Duel on deck above Ashgate.")}, TEXT("town_skylark"), TEXT("host_town_skylark"), 3},
        {{TEXT("The Underway"), TEXT("Underground"), TEXT("station"), TEXT("Use the vents to leap over the train.")}, TEXT("town_subway_day"), TEXT("host_town_subway_day"), 3},
    }},
    {{TEXT("Party"), TEXT("Friends or AI"), TEXT("sky"), TEXT("Race for sparks or take on everyone in a free-for-all.")}, {
        {{TEXT("The Skylark"), TEXT("Free-for-all"), TEXT("sky"), TEXT("Battle above the town. First to eight tags wins.")}, TEXT("town_skylark"), TEXT("host_town_skylark"), 4},
        {{TEXT("Spark Rush"), TEXT("The square"), TEXT("square"), TEXT("Finish ten Hollows before your rivals do.")}, TEXT("town_day"), TEXT("host_town_day"), 5},
        {{TEXT("Twin Yards"), TEXT("Free-for-all"), TEXT("dark"), TEXT("Watch the rooftops. First to eight tags wins.")}, TEXT("town_twin_night"), TEXT("host_town_twin_night"), 4},
        {{TEXT("The Underway"), TEXT("Spark Rush"), TEXT("station"), TEXT("Race through the station to finish ten Hollows.")}, TEXT("town_subway_day"), TEXT("host_town_subway_day"), 5},
    }},
    {{TEXT("Training"), TEXT("Solo or team"), TEXT("course"), TEXT("Learn to jump, dash, slide and shoot at your own pace.")}, {
        {{TEXT("The Old Hall"), TEXT("Course"), TEXT("hall"), TEXT("Jump the furnace, slide under the gate and clear the arena.")}, TEXT("course"), TEXT("host_course"), 0},
        {{TEXT("Free Patrol"), TEXT("The canal"), TEXT("bridge"), TEXT("Explore the canals and practise moving through Ashgate.")}, TEXT("town_dusk"), TEXT("host_town_dusk"), 2},
    }},
