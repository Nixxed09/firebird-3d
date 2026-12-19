// The five parts of the town that are levels of their own, each at its own hour (docs/LEVELS.md).
// The whole town is L_TownRoad, where the mission is played.
#include "FBHall.h"
#include "Engine/World.h"

const FFBPlace& AFBHall::TownPlace(const UWorld* World)
{
    static const TArray<FVector> Square = {
        {1150,-350,118}, {1300,1300,118}, {700,-1700,118}, {1950,350,118}, {-250,1650,118}, {300,-1250,118},
        {-600,-1700,118}, {900,620,118}, {-700,560,118}, {-1500,1650,118}, {1900,-1050,118}, {-300,-900,118},
        {3150,-700,352}, {3150,700,352}, {-1600,-1200,118}, {-1500,300,118} };
    static const TArray<FVector> SquareBoss = { {1500,400,208}, {-650,0,208}, {1450,-500,208}, {200,1150,208} };
    // The World Bell (docs/WORLD_BELL.md): the same ground by day and by night, the bell up or down
    static const TArray<FVector> BellFoes = {
        {2200,900,118}, {2200,-900,118}, {900,-1150,118}, {950,1200,118}, {1950,2200,118}, {3000,-2200,118}, {4050,950,118}, {4000,-1150,118},
        {4400,2050,118}, {0,1500,118}, {-950,1200,118}, {-900,-1150,118}, {-2200,900,118}, {-2200,-900,118}, {-1950,2200,118}, {-3000,-2200,118} };
    // open ground: the Titan stands about twice a man's size, too big for the lanes between the bell and the houses
    static const TArray<FVector> BellBoss = { {3000,-2200,208}, {4000,-1150,208}, {-3000,-2200,208} };
    static const TArray<FVector2D> BellGuns = { {-2060,160}, {2060,160}, {0,2200}, {-760,-2500}, {760,-2500}, {0,-1480} };
    static const FFBPlace All[] = {
        { TEXT("L_TownDawn"), FBox2D({-11700,-3250}, {-7400,3250}),            // the market, as the first torches are lit
            { {-9650,-120,118}, {-9300,-60,118}, {-9000,60,118}, {-8600,-60,118}, {-8000,160,118}, {-8800,1600,118}, {-9300,1650,118}, {-7800,-350,118}, {-7800,430,118}, {-7700,1500,118} },
            { {-7740,-100,208}, {-10450,30,208} },
            { {-10350,420}, {-8800,-420}, {-9300,1500}, {-7700,900}, {-8300,60}, {-7700,-1300} } },
        { TEXT("L_TownDusk"), FBox2D({-7990,-3250}, {-3400,3250}),             // the canal at last light (two bridges + low barges)
            { {-5900,0,262}, {-5900,-1350,118}, {-3950,450,118}, {-3950,-500,118}, {-4100,1300,118}, {-4100,-1350,118}, {-4100,-850,118}, {-3950,900,118}, {-7700,1100,118}, {-7700,-1250,118}, {-3900,0,118} },
            { {-3950,0,208}, {-4000,-1350,208} },
            { {-7700,-1200}, {-7700,1000}, {-4000,1100}, {-3900,-1500}, {-4000,-200} } },
        { TEXT("L_TownFire"), FBox2D({1650,-3250}, {6750,2600}),               // the palace, on the night it burns
            { {3150,-700,352}, {3150,700,352}, {3250,0,352}, {3150,-1700,352}, {3150,1700,352}, {5200,-750,352}, {5200,750,352}, {4700,-900,352}, {4700,900,352}, {5900,0,352} },
            { {5550,0,442}, {4900,0,442} },
            { {3250,-1000}, {3250,1000}, {4700,0}, {5600,0}, {1950,1000}, {1950,-900} } },
        { TEXT("L_TownVault"), FBox2D({-2200,-1700}, {2200,1700}),             // inside the old machine: the Bell-Dynamo hall
            { {1350,-400,118}, {1350,400,118}, {1750,0,118}, {750,-900,118}, {750,900,118}, {-400,-900,118}, {-400,900,118},
              {950,0,118}, {-550,-450,118}, {-550,450,118}, {350,1420,478}, {-350,1420,478}, {350,-1420,478}, {-350,-1420,478} },
            { {1250,0,208}, {150,-920,208}, {150,920,208} },
            { {-1250,-450}, {-1250,450}, {1200,-900}, {1200,900}, {0,1420}, {0,-1420} } },
        { TEXT("L_TownTwinDay"), FBox2D({-1650,-1300}, {1650,1300}),           // Step 0 Twin Yards: Day (open mid, stalls in south, cellar shut)
            { {-1100,-200,118}, {-1100,200,118}, {-520,850,118}, {175,890,118}, {520,850,118}, {-920,-920,118}, {680,-920,118}, {-960,0,518}, {960,0,518} },
            { {0,620,208}, {0,-560,208} },
            { {0,860}, {-920,-920}, {-1050,520}, {1050,520} } },
        { TEXT("L_TownTwinNight"), FBox2D({-1650,-1300}, {1650,1300}),         // Step 0 Twin Yards: Night (mid barricaded, south open, cellar open, roof bridge)
            { {-1100,-200,118}, {-1100,200,118}, {-520,850,118}, {175,890,118}, {520,850,118}, {-920,-920,118}, {680,-920,118}, {-960,0,518}, {960,0,518}, {0,0,-220} },
            { {0,620,208}, {0,-560,208} },
            { {0,860}, {-920,-920}, {-320,0}, {-1050,520}, {1050,520} } },
        { TEXT("L_TownSubwayDay"), FBox2D({-2100,-1450}, {2100,1450}),         // Ashgate Underway Central Station (track -1240, platforms -1140, mezzanine -780): Day (parked brass train, mezzanine, bridge)
            { {-1280,540,-1022}, {1280,540,-1022}, {-1280,-540,-1022}, {1280,-540,-1022}, {0,1180,-662}, {0,-1180,-662}, {0,0,-662}, {-1840,0,-662}, {1840,0,-662} },
            { {0,660,-932}, {0,-660,-932} },
            // Quake Resource Gravity (MAP_LOGIC_BIBLE 4.3): contested Overpass + lower Platform power spots pull players off mezzanine!
            { {0,0}, {-720,-540}, {720,540}, {0,1180}, {0,-1180} } },
        { TEXT("L_TownSubwayNight"), FBox2D({-2100,-1450}, {2100,1450}),       // Ashgate Underway Central Station: Night (open track trench, culvert open, extra vents)
            { {-1280,540,-1022}, {1280,540,-1022}, {-1280,-540,-1022}, {1280,-540,-1022}, {0,1180,-662}, {0,-1180,-662}, {0,0,-662}, {0,0,-1122}, {0,-1180,-1122} },
            { {0,0,-1032}, {0,660,-932} },
            // Quake Resource Gravity Night: Central Overpass + exposed Sunken Track Trench + stealth South Culvert!
            { {0,0}, {-680,0}, {680,0}, {0,-1180}, {-720,540}, {720,-540} } },
        { TEXT("L_TownCantonDay"), FBox2D({-2100,-1300}, {2100,1300}),          // Canton Lantern Quarter (Weavers' Row): Day (silk stalls CQB, open Moon-Gate)
            { {-860,490,118}, {860,-490,118}, {-540,-180,118}, {540,180,118}, {-1180,960,118}, {1180,-960,118}, {0,880,118}, {-860,490,518}, {860,-490,518} },
            { {-580,-120,208}, {580,120,208} },
            { {0,-880}, {0,880}, {-1180,-480}, {1180,480}, {-520,160} } },
        { TEXT("L_TownCantonNight"), FBox2D({-2100,-1300}, {2100,1300}),        // Canton Lantern Quarter: Night (stalls cleared, breachable Moon-Gate, high catwalk)
            { {-860,490,118}, {860,-490,118}, {-540,-180,118}, {540,180,118}, {-1180,960,118}, {1180,-960,118}, {0,880,118}, {-860,490,518}, {860,-490,518} },
            { {-580,-120,208}, {580,120,208} },
            { {0,-880}, {0,880}, {-1180,-480}, {1180,480}, {520,-160} } },
        { TEXT("L_TownHarborDay"), FBox2D({-2200,-1400}, {2200,1400}),          // Harbor Wharf & Dirigible Mooring Docks: Day (cargo barge, crate CQB, open Customs Arch)
            { {-980,720,118}, {980,720,118}, {-980,720,478}, {980,720,478}, {-1380,-620,118}, {1380,-620,118}, {0,-1160,118}, {-175,-240,478}, {-240,1120,118} },
            { {-320,200,208}, {320,200,208} },
            { {0,-1140}, {-1360,-520}, {1360,-520}, {0,500}, {0,1160} } },
        { TEXT("L_TownHarborNight"), FBox2D({-2200,-1400}, {2200,1400}),        // Harbor Wharf: Night (barge departed -> Dash-gap slips, crane catwalks, breachable Customs Arch)
            { {-980,720,118}, {980,720,118}, {-980,720,478}, {980,720,478}, {-1380,-620,118}, {1380,-620,118}, {0,-1160,118}, {-175,-240,478}, {-240,1120,118} },
            { {-320,200,208}, {320,200,208} },
            { {0,-1140}, {-1360,-520}, {1360,-520}, {0,500}, {0,1160} } },
        { TEXT("L_TownRoad"), FBox2D({-14950,-3250}, {6750,3250}), Square, SquareBoss,
            { {-12600,250}, {-10350,420}, {-9300,1500}, {-7700,-600}, {-3950,250}, {-480,330}, {1000,-1720}, {3250,-1000}, {4700,0} } },
        { TEXT("L_Town"), FBox2D({-3500,-3250}, {6750,2600}), Square, SquareBoss, {} },          // the square, by day and on the morning after
    };
    static const FFBPlace Bell[] = {
        { TEXT("L_TownBell"), FBox2D({-5420,-3720}, {5420,3720}), BellFoes, BellBoss, BellGuns },
        { TEXT("L_TownBellNight"), FBox2D({-5420,-3720}, {5420,3720}), BellFoes, BellBoss, BellGuns } };
    const FString Name = World ? World->GetMapName() : FString();
    for (const FFBPlace& Place : Bell) if (Name.EndsWith(Place.Map)) return Place;
    for (const FFBPlace& Place : All) if (Name.EndsWith(Place.Map)) return Place;
    return All[4];
}
