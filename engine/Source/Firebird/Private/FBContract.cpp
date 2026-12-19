// Living-Port Contracts (docs/CAMPAIGN_DESIGN.md):
// Everyday life in Ashgate — hanging out with friends, teaming up with Marshal staff,
// Captain Vane's Fire Brigade, Harbor Customs, and local guilds — turning into tactical
// co-op missions across Ashgate's cultural quarters.
#include "FBContract.h"
#include "FBWorldDrama.h"
#include "FBAshgateWorld.h"
#include "FBHall.h"
#include "Firebird.h"
#include "FBRoster.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "ForgeTitan.h"
#include "EngineUtils.h"

namespace FBContracts
{
    static const TArray<FFBContractDef>& Table()
    {
        static const TArray<FFBContractDef> All = {
            // 0: PILOT CONTRACT — SILK & SMOKE (Canton Lantern Quarter Hostage Rescue)
            {
                TEXT("canton"),
                TEXT("SILK & SMOKE"),
                TEXT("CANTON  •  HOSTAGES"),
                TEXT("Grabbing tea and groceries in Canton Quarter when raiders slam the Moon-Gate and seize 3 neighbors."),
                TEXT("/Game/Firebird/Maps/L_TownCantonDay"),
                TEXT("canton_silk_guildhouse"),
                TEXT("HOSTAGES RESCUED"),
                TEXT("ELDER LIN: They skipped the gold and stole our brass astrolabe — watch out, their heavy's here!"),
                FVector(-580.f, -120.f, 208.f),
                0, // ForgeTitan
                2, // Primary: Syndicate (Harbor/Syndicate raiders)
                1, // Rival: StreetCrew (Red-Lantern Alley Runners clashing with them!)
                {
                    {
                        TEXT("MEET AT THE JADE TEA PAVILION"),
                        TEXT("JADE PAVILION"),
                        TEXT("MEETING UP"),
                        FVector(-440.f, -140.f, 20.f), 380.f, 0.f, 0, 1,
                        TEXT("PHOENIX: Easy morning run — grab tea by the Jade Pavilion before our watch shift.")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 1 / 3   •   NW TEA HOUSE BALCONY"),
                        TEXT("HOSTAGE 1"),
                        TEXT("RESCUING HOSTAGE"),
                        FVector(-860.f, 490.f, 410.f), 290.f, 2.5f, 4, 1,
                        TEXT("ELDER LIN: Help! Raiders shut the Moon-Gate — they grabbed neighbors in the Tea House!")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 2 / 3   •   MOON-GATE ALLEY"),
                        TEXT("HOSTAGE 2"),
                        TEXT("RESCUING HOSTAGE"),
                        FVector(0.f, -880.f, 20.f), 290.f, 2.5f, 5, 2,
                        TEXT("RILEY: Tea House clear! Second neighbor is pinned behind the South Moon-Gate.")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 3 / 3   •   SE SILK GUILD LOFT"),
                        TEXT("HOSTAGE 3"),
                        TEXT("RESCUING ELDER LIN"),
                        FVector(860.f, -490.f, 410.f), 290.f, 2.5f, 6, 2,
                        TEXT("PHOENIX: Two safe! Push across Silk Lane — Elder Lin is trapped in the Silk Guild loft.")
                    }
                }
            },

            // 1: THE ASSAY HEIST (Stop the Bank Robbery in Ashgate Town Square)
            {
                TEXT("bank"),
                TEXT("THE ASSAY HEIST"),
                TEXT("SQUARE  •  BANK"),
                TEXT("An armed crew hits Ashgate's Free-Port Gold Exchange. Hold the vault, intercept haulers, stop the wagon."),
                TEXT("/Game/Firebird/Maps/L_Town"),
                TEXT("square_south_arcade"),
                TEXT("BANK SECURED"),
                TEXT("PHOENIX: The heist crew is cornered — their Foreman just rolled a heavy mech into the Square!"),
                FVector(1500.f, 400.f, 208.f),
                0, // ForgeTitan
                2, // Primary: Syndicate
                0, // Rival: Rebuilder strippers trying to hijack the copper coils
                {
                    {
                        TEXT("CHECK IN AT THE SQUARE FOUNTAIN"),
                        TEXT("FOUNTAIN"),
                        TEXT("CHECKING IN"),
                        FVector(-200.f, 0.f, 20.f), 460.f, 0.f, 0, 1,
                        TEXT("PHOENIX: Quiet shift on the Square — meet me by the Fountain before we walk the arcades.")
                    },
                    {
                        TEXT("DEFEND THE BANK VAULT   •   NORTH ARCADE"),
                        TEXT("BANK VAULT"),
                        TEXT("SECURING VAULT"),
                        FVector(-250.f, 1650.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("PHOENIX: Alarm bells! Armed crew just breached the Assay Bank in the North Arcade!")
                    },
                    {
                        TEXT("INTERCEPT GOLD HAULERS   •   EAST TERRACE"),
                        TEXT("GOLD CHESTS"),
                        TEXT("RECOVERING GOLD"),
                        FVector(1950.f, 350.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("RILEY: Vault's safe, but a second crew is hauling gold chests across the East Terrace!")
                    },
                    {
                        TEXT("STOP THE GETAWAY WAGON   •   SOUTH ARCADE"),
                        TEXT("GETAWAY WAGON"),
                        TEXT("STOPPING WAGON"),
                        FVector(-600.f, -1700.f, 20.f), 310.f, 3.0f, 7, 3,
                        TEXT("ODO: They're packing copper coils right beside the gold! Cut off their South Arcade wagon!")
                    }
                }
            },

            // 2: SAVE THE WATER LINE (Help Captain Vane's Fire Brigade on the Venetian Canal)
            {
                TEXT("fire"),
                TEXT("SAVE THE WATER LINE"),
                TEXT("CANAL  •  FIRE CREW"),
                TEXT("Arsonists torch the canal docks and jam the fire-pumper sluices. Team up with Captain Vane to restore water."),
                TEXT("/Game/Firebird/Maps/L_TownDusk"),
                TEXT("canal_sluice_bridge"),
                TEXT("WATER LINE RESTORED"),
                TEXT("CAPT. VANE: Pressure's back and hoses are roaring! Drop that Iron Colossus before it wrecks the bridge!"),
                FVector(-3950.f, 0.f, 208.f),
                1, // IronColossus
                0, // Primary: Rebuilder Torchmen
                1, // Rival: Canal/Cooperage crew double-crossed by Rebuilders
                {
                    {
                        TEXT("MEET CAPTAIN VANE ON THE CANAL BRIDGE"),
                        TEXT("CANAL BRIDGE"),
                        TEXT("MEETING VANE"),
                        FVector(-5900.f, 0.f, 150.f), 460.f, 0.f, 0, 1,
                        TEXT("CAPT. VANE: Good timing, friend — meet my fire crew on the bridge before dusk settles.")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 1 / 3   •   WEST QUAY"),
                        TEXT("WEST SLUICE"),
                        TEXT("OPENING VALVE"),
                        FVector(-7700.f, 1000.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("CAPT. VANE: Torchmen set the wharf ablaze and jammed the West Sluice — crank it open!")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 2 / 3   •   SOUTH FOOTBRIDGE"),
                        TEXT("SOUTH PUMP"),
                        TEXT("OPENING PUMP"),
                        FVector(-5900.f, -1350.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("CAPT. VANE: Half pressure! Push across the South Footbridge and free the pump valve!")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 3 / 3   •   EAST WATER MAIN"),
                        TEXT("EAST MAIN"),
                        TEXT("RESTORING FLOW"),
                        FVector(-3950.f, 450.f, 20.f), 310.f, 3.0f, 7, 3,
                        TEXT("RILEY: Riflemen on the East Bank are pinning the firemen — clear them and open the main!")
                    }
                }
            },

            // 3: HARBOR GOLD RAID (Stop the Port Raiders at Harbor Wharf & Dirigible Mooring Spire)
            {
                TEXT("harbor"),
                TEXT("HARBOR GOLD RAID"),
                TEXT("HARBOR  •  RAIDERS"),
                TEXT("Port raiders storm the timber boat piers and Brass Mooring Spire to loot incoming bullion and cut the airship line."),
                TEXT("/Game/Firebird/Maps/L_TownHarborDay"),
                TEXT("harbor_west_customs"),
                TEXT("HARBOR DEFENDED"),
                TEXT("HARBOR MASTER: Mooring tether's holding — their Raider Giant just smashed through Customs!"),
                FVector(320.f, 200.f, 208.f),
                2, // BellGiant
                2, // Primary: Harbor Syndicate
                1, // Rival: Street Crew raiders
                {
                    {
                        TEXT("WALK THE CUSTOMS QUAY"),
                        TEXT("CUSTOMS QUAY"),
                        TEXT("CHECKING QUAY"),
                        FVector(0.f, 500.f, 20.f), 420.f, 0.f, 0, 1,
                        TEXT("HARBOR MASTER: Gold barge just tied up under the Spire — walk the quay with our crew.")
                    },
                    {
                        TEXT("SECURE WEST CARGO PIER   •   BULLION CRATES"),
                        TEXT("WEST PIER"),
                        TEXT("SECURING PIER"),
                        FVector(-1380.f, -620.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("HARBOR MASTER: Raiders hitting the West Pier! Keep them off the bullion crates!")
                    },
                    {
                        TEXT("SECURE EAST BOAT PIER   •   CRANE DECK"),
                        TEXT("EAST PIER"),
                        TEXT("SECURING PIER"),
                        FVector(1380.f, -620.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("PHOENIX: West Pier's clear — a second raider gang is swarming the East Pier!")
                    },
                    {
                        TEXT("HOLD THE BRASS MOORING SPIRE   •   UPPER DECK"),
                        TEXT("MOORING SPIRE"),
                        TEXT("PROTECTING TETHER"),
                        FVector(-175.f, -240.f, 370.f), 330.f, 3.0f, 7, 3,
                        TEXT("RILEY: They're climbing the Brass Mooring Spire to cut the airship line — get up top!")
                    }
                }
            },

            // 4: THE BURIED GALLERIES (Underground Ant-Kin Breach in Central Station Stratum -1!)
            {
                TEXT("antkin"),
                TEXT("BURIED GALLERIES"),
                TEXT("SUBWAY  •  ANT-KIN"),
                TEXT("Rebuilder sappers drill beneath Central Station into ancient Ant-Kin tunnels. Seal the breaches during a 3-way clash."),
                TEXT("/Game/Firebird/Maps/L_TownSubwayNight"),
                TEXT(""),
                TEXT("BURIED SEALS DEFENDED"),
                TEXT("ODO: The Deep Keepers hear us! Bring down that Rebuilder Iron Colossus on the tracks!"),
                FVector(0.f, 0.f, -1032.f),
                1, // IronColossus
                0, // Primary: Rebuilder Sappers
                3, // Rival: Subterranean Ant-Kin defending their tunnels!
                {
                    {
                        TEXT("DESCEND TO CENTRAL STATION TRACKS"),
                        TEXT("TRACK TRENCH"),
                        TEXT("CHECKING TUNNELS"),
                        FVector(0.f, 0.f, -1240.f), 420.f, 0.f, 0, 1,
                        TEXT("ODO: Night train's in the west tunnel — drop down and check the buried seals with me.")
                    },
                    {
                        TEXT("SEAL BREACH 1 / 3   •   WEST PLATFORM"),
                        TEXT("WEST TUNNEL SEAL"),
                        TEXT("SEALING BREACH"),
                        FVector(-1280.f, -540.f, -1140.f), 310.f, 3.0f, 5, 1,
                        TEXT("ODO: Drilling charges! Rebuilder sappers just cracked an Ant-Kin chamber — they're fighting each other!")
                    },
                    {
                        TEXT("DEFEND BREACH 2 / 3   •   SOUTH STEALTH CULVERT"),
                        TEXT("SOUTH CULVERT"),
                        TEXT("SECURING CULVERT"),
                        FVector(0.f, -1180.f, -1240.f), 310.f, 3.0f, 6, 2,
                        TEXT("RILEY: Watch the crossfire! Ant-Kin scouts and Rebuilders are clashing in the south culvert!")
                    },
                    {
                        TEXT("HOLD THE CENTRAL BRASS OVERPASS   •   SIGNAL THE TRUCE"),
                        TEXT("BRASS OVERPASS"),
                        TEXT("HOLDING OVERPASS"),
                        FVector(0.f, 0.f, -780.f), 330.f, 3.0f, 7, 3,
                        TEXT("PHOENIX: Take the pneumatic vents up to the Brass Overpass — hold it so the Ant-Kin lock the lower gates!")
                    }
                }
            },

            // 5: NEIGHBORHOOD WATCH (Home Block Ambush in Hanseatic Twin Yards at Curfew Night!)
            {
                TEXT("twin"),
                TEXT("NEIGHBORHOOD WATCH"),
                TEXT("TWIN YARDS  •  HOME"),
                TEXT("Rhenish Cartel and Bung-Hammer Coopers hit your home block after curfew. Hold Sun House, clear the buried cellar, and cross the roof bridge."),
                TEXT("/Game/Firebird/Maps/L_TownTwinNight"),
                TEXT("hanseatic_sun_house"),
                TEXT("HOME BLOCK SAVED"),
                TEXT("PHOENIX: South alley barricade is splintering — their Cartel Heavy just rolled into Twin Yards!"),
                FVector(0.f, -560.f, 208.f),
                0, // ForgeTitan
                2, // Primary: Syndicate (Rhenish Cellar Cartel)
                1, // Rival: StreetCrew (Bung-Hammer Coopers turning on their bosses!)
                {
                    {
                        TEXT("WALK HOME TO THE BELL-SHRINE COURTYARD"),
                        TEXT("BELL SHRINE"),
                        TEXT("HEADING HOME"),
                        FVector(0.f, 520.f, 20.f), 400.f, 0.f, 0, 1,
                        TEXT("PHOENIX: Long shift — swing by the Bell-Shrine courtyard before curfew locks the alleys.")
                    },
                    {
                        TEXT("DEFEND SUN HOUSE   •   EAST 2ND FLOOR"),
                        TEXT("SUN HOUSE"),
                        TEXT("SECURING HOUSE"),
                        FVector(960.f, 0.f, 410.f), 290.f, 2.5f, 5, 1,
                        TEXT("PHOENIX: They followed us home! Rhenish Cartel hit Sun House — hold the upper gallery!")
                    },
                    {
                        TEXT("FLUSH THE VAULTED CELLAR   •   STRATUM -1"),
                        TEXT("BURIED CELLAR"),
                        TEXT("CLEARING CELLAR"),
                        FVector(0.f, 0.f, -240.f), 310.f, 2.5f, 6, 2,
                        TEXT("RILEY: Cellar hatches are wide open! Coopers and Cartel are clashing right beneath the shrine!")
                    },
                    {
                        TEXT("HOLD MOON HOUSE   •   WEST ROOF BRIDGE"),
                        TEXT("MOON HOUSE"),
                        TEXT("HOLDING BLOCK"),
                        FVector(-960.f, 0.f, 410.f), 290.f, 2.5f, 6, 3,
                        TEXT("ODO: Cross the high timber bridge to Moon House and drive the last crew off the roofs!")
                    }
                }
            }
        };
        return All;
    }

    int32 Count() { return Table().Num(); }

    int32 ClampIndex(int32 Index) { return FMath::Clamp(Index, 0, Table().Num() - 1); }

    const FFBContractDef& Get(int32 Index) { return Table()[ClampIndex(Index)]; }

    int32 FindById(const FString& Id)
    {
        const auto& All = Table();
        for (int32 i = 0; i < All.Num(); ++i)
            if (Id.Equals(All[i].Id, ESearchCase::IgnoreCase)) return i;
        return INDEX_NONE;
    }
}

const FFBContractDef& AFBHall::Contract() const
{
    return FBContracts::Get(ContractIndex);
}

const FFBContractStage& AFBHall::ContractStage() const
{
    const auto& Stages = Contract().Stages;
    return Stages[FMath::Clamp(Step, 0, Stages.Num() - 1)];
}

void AFBHall::TickContract(float Dt, const TArray<AFirebirdCharacter*>& Players)
{
    if (Delay > 0.f)
    {
        if (OffersBlessing() && !Players.IsEmpty() &&
            !Players.ContainsByPredicate([this](const auto* P) { return !P->Choice(Wave); }))
            Delay = FMath::Min(Delay, 1.5f);
        Delay -= Dt;
        Countdown = FMath::Max(0, FMath::CeilToInt(Delay));
        if (Delay <= 0.f)
            for (auto* P : Players) if (Wave > 0 && Wave <= 3 && !P->Choice(Wave)) P->GrantBlessing(Wave, 1);
    }

    const FFBContractStage& St = ContractStage();
    Enemies.RemoveAll([](const auto& E) { return !E.IsValid() || !E->IsAlive(); });

    // Pull any straggler that wandered far away back into the pending pool so a contract never stalls
    LostFor += Dt;
    if (LostFor > 4.f)
    {
        LostFor = 0.f;
        for (auto& E : Enemies)
            if (!Players.ContainsByPredicate([&](const auto* P) { return FVector::Dist(P->GetActorLocation(), E->GetActorLocation()) < 4200.f; }))
            {
                E->Destroy();
                ++Pending;
            }
    }

    SpawnDelay -= Dt;
    const int32 Cap = FMath::Min(7, 2 + St.Level + Players.Num());
    if (Pending > 0 && SpawnDelay <= 0.f && Enemies.Num() < Cap)
    {
        // Temporarily align Wave to St.Level so SpawnHollow picks the matching roster & skill tier
        const int32 SavedWave = Wave;
        Wave = St.Level;
        const bool bSpawned = SpawnHollow(Players);
        Wave = SavedWave;
        if (bSpawned) --Pending;
        SpawnDelay = .65f;
    }
    Left = Pending + Enemies.Num();

    // Check 3D proximity to the active objective ring (respects upper balconies & mooring spire elevation!)
    if (Charge < 100)
    {
        int32 InsideCount = 0;
        for (const auto* P : Players)
        {
            if (P->bDead) continue;
            const FVector Loc = P->GetActorLocation();
            if (FVector::Dist2D(Loc, St.At) <= St.Radius && FMath::Abs(Loc.Z - St.At.Z) <= 220.f)
                ++InsideCount;
        }
        if (InsideCount > 0)
        {
            if (St.HoldSec <= 0.f)
            {
                Charge = 100;
            }
            else
            {
                const float TeamBoost = InsideCount >= 2 ? 1.35f : 1.f;
                HoldTime += Dt * TeamBoost;
                Charge = FMath::Min(100, FMath::FloorToInt((HoldTime / St.HoldSec) * 100.f));
            }
        }
        FlareIn -= Dt;
        if (Charge == 100) Multi_Flare(St.At + FVector(0, 0, 90), true);
        else if (FlareIn <= 0.f)
        {
            Multi_Flare(St.At + FVector(0, 0, 60), false);
            FlareIn = 1.25f;
        }
    }

    if (Left > 0 || Charge < 100) return;

    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT contract_stage=%d id=%s done players=%d"), Step, Contract().Id, Players.Num());
    Multi_Flare(St.At + FVector(0, 0, 120), true);

    const auto& Stages = Contract().Stages;
    if (Step >= Stages.Num() - 1)
    {
        bFinale = true;
        Wave = 3;
        SpawnIndex = 0;
        Delay = 4.f;
        Countdown = 4;
        ForceNetUpdate();
        return;
    }

    // Grant co-op blessings after the 1st and 2nd combat stages (Steps 1 and 2)
    const int32 Gift = Step == 1 ? 1 : Step == 2 ? 2 : 0;
    if (Gift)
    {
        for (auto* P : Players) if (Wave > 0 && !P->Choice(Wave)) P->GrantBlessing(Wave, 1);
        Wave = Gift;
        Delay = 10.f;
        Countdown = 10;
    }

    ++Step;
    Charge = 0;
    HoldTime = 0.f;
    FlareIn = 0.f;

    // Node 6 Fire Lifecycle integration: ignite the landmark when alarm breaks out (Step 1),
    // and transition to charred / forensic wall-story state once firebreak / mid-stage clears (Step 2+)!
    const FString NodeStr(Contract().FireNodeId ? Contract().FireNodeId : TEXT(""));
    if (!NodeStr.IsEmpty())
    {
        if (AFBAshgateWorld* WorldCtrl = AFBAshgateWorld::Get(GetWorld()))
        {
            const FName NodeId(*NodeStr);
            if (Step == 1)
                WorldCtrl->SetFireState(NodeId, FName(TEXT("burning")), true);
            else if (Step == 2)
                WorldCtrl->SetFireState(NodeId, FName(TEXT("charred")), true);
        }
    }

    const FFBContractStage& Next = ContractStage();
    Pending = Next.Foes ? Next.Foes + (Players.Num() - 1) * FMath::Min(3, Next.Foes) : 0;
    Left = Pending + Enemies.Num();
    SpawnIndex = 0;
    SpawnDelay = .45f;

    // Rescuing a neighbor / opening a valve / securing gold restores health and sparks
    for (auto* P : Players)
    {
        if (!P->bDead) P->Health = FMath::Min(P->MaxHealth, P->Health + 30.f);
        P->Sparks = FMath::Max(60, P->Sparks);
    }
    ForceNetUpdate();
}
