// Generated from GamesOS/projects/firebird-coop/play-menu/modes.json
    {{TEXT("Play Together"), TEXT("5 group games"), TEXT("rounds"), TEXT("Steal a flag, hide, chase or defend your base. Nix Games mixes 16 rounds."), TEXT("")}, {
        {{TEXT("Nix Games"), TEXT("16 games"), TEXT("rounds"), TEXT("Pick Quick Three, a cup or your own mix."), TEXT("Win stars. Vote for the next game together.")}, TEXT(""), TEXT("host_town_twin_day"), 7},
        {{TEXT("Capture the Flag"), TEXT("Team race"), TEXT("flags"), TEXT("Steal their flag and run back to HOME."), TEXT("First to two wins. Knock out their runner to get your flag back.")}, TEXT("town_twin_day"), TEXT("host_town_twin_day"), 8},
        {{TEXT("Hide and Seek"), TEXT("Take turns"), TEXT("seek"), TEXT("Hide in 12 seconds. Stay hidden for 45."), TEXT("Seeker, look at a friend from within 6 m to find them.")}, TEXT(""), TEXT("host_town_twin_night"), 9},
        {{TEXT("Infection"), TEXT("Chase"), TEXT("tag"), TEXT("One player is infected. Touch a runner to turn them."), TEXT("Run for 40 seconds or help catch everyone.")}, TEXT(""), TEXT("host_town_twin_day"), 10},
        {{TEXT("Base Defense"), TEXT("Co-op"), TEXT("base"), TEXT("Stop three waves from reaching the core."), TEXT("Stand by the core between waves to build a shield.")}, TEXT("solo_defense"), TEXT("defense"), 11},
    }},
    {{TEXT("Story"), TEXT("Campaign"), TEXT("gold"), TEXT("Take back Ashgate, alone or with friends."), TEXT("")}, {
        {{TEXT("Take Back the Town"), TEXT("Full campaign"), TEXT("square"), TEXT("Fight from the town gate to the burning palace."), TEXT("Follow the marker. Free gold enemies up close to heal.")}, TEXT("town_march"), TEXT("host_town_march"), 0},
        {{TEXT("The Assay Heist"), TEXT("Town square"), TEXT("street"), TEXT("Stop the gold thieves before their wagon leaves."), TEXT("Find the wagon and follow the mission marker.")}, TEXT("contract_bank"), TEXT("host_contract_bank"), 0},
        {{TEXT("Save the Water Line"), TEXT("Canal"), TEXT("bridge"), TEXT("Get the pumps running before the docks burn."), TEXT("Follow the markers to the pumps.")}, TEXT("contract_fire"), TEXT("host_contract_fire"), 0},
        {{TEXT("Giants' Gauntlet"), TEXT("Three bosses"), TEXT("giant"), TEXT("Face three giants back to back in the square."), TEXT("Jump each red ring. Move close when the giant turns gold.")}, TEXT("town_giants"), TEXT("host_town_giants"), 0},
    }},
    {{TEXT("Co-op"), TEXT("Solo or team"), TEXT("vault"), TEXT("Hold the line together against waves of Hollows."), TEXT("")}, {
        {{TEXT("The Square"), TEXT("Day"), TEXT("siege"), TEXT("Survive three waves and face the Forge Titan."), TEXT("Free a gold enemy up close to heal your team.")}, TEXT("town_day"), TEXT("host_town_day"), 1},
        {{TEXT("Night of the Fire"), TEXT("Night"), TEXT("night"), TEXT("Defend the palace steps as Ashgate burns."), TEXT("Stay near a fallen friend to lift them.")}, TEXT("town_fire"), TEXT("host_town_fire"), 1},
        {{TEXT("The Morning After"), TEXT("Dawn"), TEXT("ash"), TEXT("Drive the last crews from the ruins."), TEXT("Free the gold enemies to heal each other.")}, TEXT("town_ash"), TEXT("host_town_ash"), 1},
        {{TEXT("The Vault"), TEXT("Underground"), TEXT("vault"), TEXT("Keep the Bell Engine safe beneath the town."), TEXT("Jump twice when the Iron Colossus slams twice.")}, TEXT("town_vault"), TEXT("host_town_vault"), 1},
        {{TEXT("Zombie Swarms"), TEXT("The furnace"), TEXT("swarm"), TEXT("Keep one player standing through five swarms."), TEXT("Stand by a fallen friend to save a team life.")}, TEXT("solo_horde"), TEXT("horde"), 0},
        {{TEXT("Plaça Reial"), TEXT("Barcelona 1888"), TEXT("barcelona"), TEXT("Hold Barcelona's sunlit arcaded square through waves and night curfew."), TEXT("Use the shaded portico arches and marble palm planters for cover. Press H to shift the sky clock.")}, TEXT("town_barcelona"), TEXT("host_town_barcelona"), 1},
    }},
    {{TEXT("Duel"), TEXT("1 vs 1"), TEXT("twin"), TEXT("Face a friend or the computer. First to three tags wins."), TEXT("")}, {
        {{TEXT("Twin Yards"), TEXT("Day"), TEXT("twin"), TEXT("Race across the open courtyard to catch your rival."), TEXT("Use cover. The first player to three tags wins.")}, TEXT("town_twin_day"), TEXT("host_town_twin_day"), 3},
        {{TEXT("Twin Yards"), TEXT("Night"), TEXT("dark"), TEXT("Slip through the cellar and cross the roof bridge."), TEXT("Dodge through cover. First to three tags wins.")}, TEXT("town_twin_night"), TEXT("host_town_twin_night"), 3},
        {{TEXT("The Skylark"), TEXT("Airship"), TEXT("sky"), TEXT("Duel on deck above Ashgate."), TEXT("Duck behind the cargo. First to three tags wins.")}, TEXT("town_skylark"), TEXT("host_town_skylark"), 3},
        {{TEXT("The Underway"), TEXT("Underground"), TEXT("station"), TEXT("Use the vents to leap over the train."), TEXT("Keep moving. First to three tags wins.")}, TEXT("town_subway_day"), TEXT("host_town_subway_day"), 3},
        {{TEXT("Plaça Reial"), TEXT("Barcelona 1888"), TEXT("barcelona"), TEXT("Duel across the fountain court and shaded Montjuic portico arches."), TEXT("Flank through the arches. First to three tags wins.")}, TEXT("town_barcelona"), TEXT("host_town_barcelona"), 3},
    }},
    {{TEXT("Rivals"), TEXT("Race or battle"), TEXT("sky"), TEXT("Race for sparks or take on everyone in a free-for-all."), TEXT("")}, {
        {{TEXT("The Skylark"), TEXT("Free-for-all"), TEXT("sky"), TEXT("Battle above the town. First to eight tags wins."), TEXT("Everyone is a rival. Use the cargo for cover.")}, TEXT("town_skylark"), TEXT("host_town_skylark"), 4},
        {{TEXT("Spark Rush"), TEXT("The square"), TEXT("spark"), TEXT("Finish ten Hollows before your rivals do."), TEXT("Get close to free gold enemies. Friends cannot hurt you.")}, TEXT("town_day"), TEXT("host_town_day"), 5},
        {{TEXT("Twin Yards"), TEXT("Free-for-all"), TEXT("dark"), TEXT("Watch the rooftops. First to eight tags wins."), TEXT("Watch the bridge. Everyone is a rival.")}, TEXT("town_twin_night"), TEXT("host_town_twin_night"), 4},
        {{TEXT("The Underway"), TEXT("Spark Rush"), TEXT("station"), TEXT("Race through the station to finish ten Hollows."), TEXT("Free gold enemies up close. Friends cannot hurt you.")}, TEXT("town_subway_day"), TEXT("host_town_subway_day"), 5},
    }},
    {{TEXT("Training"), TEXT("Solo or team"), TEXT("course"), TEXT("Learn to jump, dash, slide and shoot at your own pace."), TEXT("")}, {
        {{TEXT("The Old Hall"), TEXT("Course"), TEXT("hall"), TEXT("Jump the furnace, slide under the gate and clear the arena."), TEXT("Follow the course markers. Try each move together.")}, TEXT("course"), TEXT("host_course"), 0},
        {{TEXT("Free Patrol"), TEXT("The canal"), TEXT("bridge"), TEXT("Explore the canals and practise moving through Ashgate."), TEXT("Take your time. There is no score to beat.")}, TEXT("town_dusk"), TEXT("host_town_dusk"), 2},
    }},
