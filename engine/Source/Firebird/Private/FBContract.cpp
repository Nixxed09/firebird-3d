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
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace FBContracts
{
    static const TCHAR* InternStr(const FString& In)
    {
        static TArray<TUniquePtr<FString>> Pool;
        TUniquePtr<FString>& Slot = Pool.Add_GetRef(MakeUnique<FString>(In));
        return **Slot;
    }

    static bool ParseVec3Json(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector& Out)
    {
        const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
        if (!Obj.IsValid() || !Obj->TryGetArrayField(Field, Arr) || !Arr || Arr->Num() < 3) return false;
        Out.X = static_cast<float>((*Arr)[0]->AsNumber());
        Out.Y = static_cast<float>((*Arr)[1]->AsNumber());
        Out.Z = static_cast<float>((*Arr)[2]->AsNumber());
        return true;
    }

    // Zero-C++ data-driven contracts loaded from Content/Firebird/Data/Contracts/*.json
    // (mirrors FBLevelRegistry's Data/Levels/*.json pattern).
    static void AppendJsonContracts(TArray<FFBContractDef>& OutAll)
    {
        const FString Dir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Contracts"));
        TArray<FString> Files;
        IFileManager::Get().FindFiles(Files, *FPaths::Combine(Dir, TEXT("*.json")), true, false);
        Files.Sort();

        for (const FString& FileName : Files)
        {
            const FString FullPath = FPaths::Combine(Dir, FileName);
            FString Raw;
            if (!FFileHelper::LoadFileToString(Raw, *FullPath)) continue;

            TSharedPtr<FJsonObject> Root;
            TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
            if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
            {
                UE_LOG(LogFirebird, Warning, TEXT("FB_CONTRACT_JSON invalid JSON: %s"), *FullPath);
                continue;
            }

            FString Id, Name, Map;
            Root->TryGetStringField(TEXT("id"), Id);
            Root->TryGetStringField(TEXT("name"), Name);
            Root->TryGetStringField(TEXT("map"), Map);
            if (Id.IsEmpty() || Name.IsEmpty() || Map.IsEmpty()) continue;

            // Avoid duplicating an existing contract ID
            bool bDup = false;
            for (const FFBContractDef& Existing : OutAll)
                if (Id.Equals(Existing.Id, ESearchCase::IgnoreCase)) { bDup = true; break; }
            if (bDup) continue;

            auto GetStr = [&](const TCHAR* Key, const TCHAR* Default = TEXT("")) -> const TCHAR*
            {
                FString Val;
                if (Root->TryGetStringField(Key, Val) && !Val.IsEmpty()) return InternStr(Val);
                return Default;
            };

            FFBContractDef Def;
            Def.Id = InternStr(Id);
            Def.Name = InternStr(Name);
            Def.Tag = GetStr(TEXT("tag"), TEXT("OLD WORLD"));
            Def.Summary = GetStr(TEXT("summary"), TEXT(""));
            Def.Map = InternStr(Map);
            Def.FireNodeId = GetStr(TEXT("fire_node"), TEXT(""));
            Def.VictoryTitle = GetStr(TEXT("victory_title"), TEXT("MONUMENT SECURED"));
            Def.BossRadio = GetStr(TEXT("boss_radio"), TEXT(""));
            Def.ReckonerBossRadio = GetStr(TEXT("reckoner_radio"), TEXT(""));
            Def.EpilogueRadio = GetStr(TEXT("epilogue_radio"), TEXT(""));
            Def.ArtifactName = GetStr(TEXT("artifact_name"), TEXT(""));
            Def.ChronicleHeadline = GetStr(TEXT("chronicle_headline"), TEXT(""));
            Def.LedgerClue = GetStr(TEXT("ledger_clue"), TEXT(""));

            Def.BossAt = FVector(0.f, 0.f, 208.f);
            ParseVec3Json(Root, TEXT("boss_at"), Def.BossAt);
            int32 IntVal = 0;
            Def.BossKind = Root->TryGetNumberField(TEXT("boss_kind"), IntVal) ? static_cast<uint8>(FMath::Clamp(IntVal, 0, 2)) : 0;
            Def.PrimaryFaction = Root->TryGetNumberField(TEXT("primary_faction"), IntVal) ? static_cast<uint8>(FMath::Clamp(IntVal, 0, 3)) : 0;
            Def.RivalFaction = Root->TryGetNumberField(TEXT("rival_faction"), IntVal) ? static_cast<uint8>(FMath::Clamp(IntVal, 0, 3)) : 2;

            const TArray<TSharedPtr<FJsonValue>>* StagesArr = nullptr;
            if (Root->TryGetArrayField(TEXT("stages"), StagesArr) && StagesArr)
            {
                for (const TSharedPtr<FJsonValue>& SVal : *StagesArr)
                {
                    const TSharedPtr<FJsonObject>* SObj = nullptr;
                    if (!SVal.IsValid() || !SVal->TryGetObject(SObj) || !SObj || !SObj->IsValid()) continue;
                    auto GetStageStr = [&](const TCHAR* Key) -> const TCHAR*
                    {
                        FString V;
                        return ((*SObj)->TryGetStringField(Key, V) && !V.IsEmpty()) ? InternStr(V) : TEXT("");
                    };
                    FFBContractStage St;
                    St.Goal = GetStageStr(TEXT("goal"));
                    St.Marker = GetStageStr(TEXT("marker"));
                    St.ActionVerb = GetStageStr(TEXT("verb"));
                    St.At = FVector::ZeroVector;
                    ParseVec3Json(*SObj, TEXT("at"), St.At);
                    double DVal = 0.0;
                    St.Radius = (*SObj)->TryGetNumberField(TEXT("radius"), DVal) ? static_cast<float>(DVal) : 300.f;
                    St.HoldSec = (*SObj)->TryGetNumberField(TEXT("hold_sec"), DVal) ? static_cast<float>(DVal) : 0.f;
                    St.Foes = (*SObj)->TryGetNumberField(TEXT("foes"), IntVal) ? IntVal : 0;
                    St.Level = (*SObj)->TryGetNumberField(TEXT("level"), IntVal) ? IntVal : 1;
                    St.Radio = GetStageStr(TEXT("radio"));
                    FString FollowUp;
                    St.FollowUpRadio = ((*SObj)->TryGetStringField(TEXT("followup"), FollowUp) && !FollowUp.IsEmpty())
                        ? InternStr(FollowUp) : nullptr;
                    Def.Stages.Add(MoveTemp(St));
                }
            }

            if (Def.Stages.Num() > 0)
            {
                OutAll.Add(MoveTemp(Def));
                UE_LOG(LogFirebird, Display, TEXT("FB_CONTRACT_JSON loaded id=%s map=%s stages=%d"), *Id, *Map, OutAll.Last().Stages.Num());
            }
        }
    }

    static const TArray<FFBContractDef>& Table()
    {
        static TArray<FFBContractDef> All = {
            // 0: PILOT CONTRACT — SILK & SMOKE (Canton Lantern Quarter Hostage Rescue)
            {
                TEXT("canton"),
                TEXT("SILK & SMOKE"),
                TEXT("CANTON  •  HOSTAGES"),
                TEXT("Morning jasmine tea in Canton Quarter shatters when Harbor raiders slam the Moon-Gate and seize 3 neighbors."),
                TEXT("/Game/Firebird/Maps/L_TownCantonDay"),
                TEXT("canton_silk_guildhouse"),
                TEXT("CANTON QUARTER SAVED"),
                TEXT("ELDER LIN: They stepped over three chests of silver for my grandfather's brass astrolabe — brace, their heavy's here!"),
                TEXT("RECKONER: Item 14, Canton Quarter — celestial brass secured. Balance: 61%. Dispatching one Titan to audit the remainder."),
                TEXT("ELDER LIN: The jasmine pot is still warm. Next time, finish your cup before you jump off my balcony."),
                TEXT("Elder Lin's Brass Astrolabe"),
                TEXT("ASHGATE CHRONICLE: \"CANTON MOON-GATE REOPENS AT NOON; SILK GUILD REPORTS HEIRLOOM ASTROLABE STOLEN\""),
                TEXT("LEDGER CLUE 1 / 6  •  RED-CHALK TALLY #14 FOUND ON THE TEA HOUSE BEAM — SIGNED \"R.\""),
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
                        TEXT("CLARA: Morning jasmine at Elder Lin's before watch shift — enjoy five quiet minutes while Ashgate lets us."),
                        TEXT("PHOENIX: Deal. Though if you hear the Moon-Gate chains rattle, I'm drinking mine on the run.")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 1 / 3   •   NW TEA HOUSE BALCONY"),
                        TEXT("HOSTAGE 1"),
                        TEXT("RESCUING HOSTAGE"),
                        FVector(-860.f, 490.f, 410.f), 290.f, 2.5f, 4, 1,
                        TEXT("ELDER LIN: Raiders bolted the Moon-Gate! They've locked my tea-house weavers on the northwest balcony!"),
                        TEXT("CLARA: Men who bolt the exits before drawing steel aren't street thieves. Move up the stairs!")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 2 / 3   •   MOON-GATE ALLEY"),
                        TEXT("HOSTAGE 2"),
                        TEXT("RESCUING HOSTAGE"),
                        FVector(0.f, -880.f, 20.f), 290.f, 2.5f, 5, 2,
                        TEXT("RILEY: Balcony clear — wait, Red-Lantern runners just jumped the raiders in Moon-Gate Alley! Grab our second neighbor!"),
                        TEXT("PHOENIX: Let the crews bleed each other. Keep our people breathing.")
                    },
                    {
                        TEXT("RESCUE HOSTAGE 3 / 3   •   SE SILK GUILD LOFT"),
                        TEXT("HOSTAGE 3"),
                        TEXT("RESCUING ELDER LIN"),
                        FVector(860.f, -490.f, 410.f), 290.f, 2.5f, 6, 2,
                        TEXT("CLARA: Two safe! Elder Lin's pinned in the Silk Guild loft — they're prying something off the rafters!"),
                        TEXT("RILEY: Hold on — there's a fresh red-chalk tally mark on that beam. Same handwriting as the harbor reports.")
                    }
                }
            },

            // 1: THE ASSAY HEIST (Stop the Bank Robbery in Ashgate Town Square)
            {
                TEXT("bank"),
                TEXT("THE ASSAY HEIST"),
                TEXT("SQUARE  •  BANK"),
                TEXT("Someone canceled the Watch shift an hour before an armed crew hits Ashgate's Gold Exchange. Hold the vault and expose the real target."),
                TEXT("/Game/Firebird/Maps/L_Town"),
                TEXT("square_south_arcade"),
                TEXT("ASSAY BANK SECURED"),
                TEXT("CLARA: Vault's holding, but their Foreman just rolled a Forge Titan straight through the Square arches!"),
                TEXT("RECKONER: Gold is decorative; copper conducts the Reset. Thank you for holding the street while we cleared the cellar."),
                TEXT("CLARA: Vault's locked, coffee's cold, and the bank manager suddenly remembers his own address. Good morning's work."),
                TEXT("Square Copper Lightning Coils"),
                TEXT("ASHGATE CHRONICLE: \"GOLD EXCHANGE SAVED — BUT TOWN SQUARE'S ANCIENT COPPER COILS VANISHED\""),
                TEXT("LEDGER CLUE 2 / 6  •  VAULT BRIBE RECEIPT: \"CLEAR WATCH SHIFT — PAID IN ASH-STAMPED BULLION\""),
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
                        TEXT("CLARA: Meet me by the Square Fountain. The bank manager dismissed my morning Watch detail an hour early — I don't like quiet banks."),
                        TEXT("PHOENIX: Nobody pays off a marshal shift for a routine bullion count. Let's check the North Arcade.")
                    },
                    {
                        TEXT("DEFEND THE BANK VAULT   •   NORTH ARCADE"),
                        TEXT("BANK VAULT"),
                        TEXT("SECURING VAULT"),
                        FVector(-250.f, 1650.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("CLARA: There it is — alarm bells! Armed crew just blew the Assay Bank shutters in the North Arcade!"),
                        TEXT("RILEY: Wait — two different coats in there! Syndicate muscle at the front, gray Rebuilders slipping out the back!")
                    },
                    {
                        TEXT("INTERCEPT GOLD HAULERS   •   EAST TERRACE"),
                        TEXT("GOLD CHESTS"),
                        TEXT("RECOVERING GOLD"),
                        FVector(1950.f, 350.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("RILEY: Vault's clear, but haulers are sprinting chests across the East Terrace — and the Rebuilders are shooting at their own hired crew!"),
                        TEXT("PHOENIX: Classic clean-up. Pin the chests down before they hit the tramway!")
                    },
                    {
                        TEXT("STOP THE GETAWAY WAGON   •   SOUTH ARCADE"),
                        TEXT("GETAWAY WAGON"),
                        TEXT("STOPPING WAGON"),
                        FVector(-600.f, -1700.f, 20.f), 310.f, 3.0f, 7, 3,
                        TEXT("ODO: Forget the gold — they wrapped our Square's old copper bell-coils in velvet on top of the bullion! Stop that South Arcade wagon!"),
                        TEXT("CLARA: The robbery was smoke. Somebody's stripping Ashgate's lightning grid piece by piece.")
                    }
                }
            },

            // 2: SAVE THE WATER LINE (Help Captain Vane's Fire Brigade on the Venetian Canal)
            {
                TEXT("fire"),
                TEXT("SAVE THE WATER LINE"),
                TEXT("CANAL  •  FIRE CREW"),
                TEXT("Canal pressure drops to zero before a single torch is lit. Team up with Captain Vane to break the red-mercury sabotage and save the ward."),
                TEXT("/Game/Firebird/Maps/L_TownDusk"),
                TEXT("canal_sluice_bridge"),
                TEXT("WATER LINE RESTORED"),
                TEXT("CAPT. VANE: Eighty pounds on the gauge — hoses are roaring! Drop that Iron Colossus before it crushes my bridge!"),
                TEXT("RECKONER: Dry canals reduce extinguishment variance by 84%. Captain Vane's devotion is noted — and overpriced."),
                TEXT("CAPT. VANE: Hoses are coiled and the gauge sits steady at eighty. Come on — I owe you a dry coat and a hot bowl."),
                TEXT("Red-Mercury Sluice Lock"),
                TEXT("ASHGATE CHRONICLE: \"FIRE BRIGADE SAVES CANAL QUAY; VANE FINDS SLUICES JAMMED WITH FOUNDRY MERCURY\""),
                TEXT("LEDGER CLUE 3 / 6  •  SLUICE LOCK TAGGED: \"FIRE TEST #3 — DRY TIME 11 MINUTES — R.\""),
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
                        TEXT("CAPT. VANE: Glad you made it before dusk, friend. My brass gauge just dropped from eighty pounds to dead zero — and there isn't a leak on the quay."),
                        TEXT("PHOENIX: If the water died before a match was struck, somebody's planning a bonfire.")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 1 / 3   •   WEST QUAY"),
                        TEXT("WEST SLUICE"),
                        TEXT("OPENING VALVE"),
                        FVector(-7700.f, 1000.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("CAPT. VANE: Smoke on the West Quay! Torchmen packed the sluice teeth with red foundry mercury — break their grip and crank it open!"),
                        TEXT("CAPT. VANE: Forty pounds of pressure is all that stands between this canal and a funeral. Turn that wheel!")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 2 / 3   •   SOUTH FOOTBRIDGE"),
                        TEXT("SOUTH PUMP"),
                        TEXT("OPENING PUMP"),
                        FVector(-5900.f, -1350.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("CAPT. VANE: Half pressure! Look — the local canal crew just realized the Torchmen mean to burn their own homes and turned on 'em!"),
                        TEXT("PHOENIX: Good — let 'em fight. Push over the South Footbridge and free the second pump!")
                    },
                    {
                        TEXT("OPEN SLUICE VALVE 3 / 3   •   EAST WATER MAIN"),
                        TEXT("EAST MAIN"),
                        TEXT("RESTORING FLOW"),
                        FVector(-3950.f, 450.f, 20.f), 310.f, 3.0f, 7, 3,
                        TEXT("RILEY: Rebuilder marksmen on the East Bank are pinning Vane's pump crew — flush them out and throw the main!"),
                        TEXT("CAPT. VANE: Nobody torches a canal with foundry paste for loot. They were timing how fast Ashgate burns dry.")
                    }
                }
            },

            // 3: HARBOR GOLD RAID (Stop the Port Raiders at Harbor Wharf & Dirigible Mooring Spire)
            {
                TEXT("harbor"),
                TEXT("HARBOR GOLD RAID"),
                TEXT("HARBOR  •  RAIDERS"),
                TEXT("Raiders swarm the timber piers beneath The Skylark while saboteurs climb the Mooring Spire broadcasting Riley's stolen signal codes."),
                TEXT("/Game/Firebird/Maps/L_TownHarborDay"),
                TEXT("harbor_west_customs"),
                TEXT("HARBOR QUAY DEFENDED"),
                TEXT("HARBOR MASTER: Mooring tether's holding — brace yourself, a Bell Giant just tore straight through Customs!"),
                TEXT("RECKONER: Miss Riley's margin notes on your flank habits are remarkably tidy. Let us test page nineteen against a Bell Giant."),
                TEXT("HARBOR MASTER: Tide's turning and the barge didn't lose a single bar. I'm writing your names in the free-port log — in ink."),
                TEXT("Riley's Page-19 Field Notebook"),
                TEXT("ASHGATE CHRONICLE: \"MOORING SPIRE TETHER HOLDS ABOVE HARBOR; UNAUTHORIZED SIGNAL BOX SEIZED\""),
                TEXT("LEDGER CLUE 4 / 6  •  TORN PAGE FROM RILEY'S NOTEBOOK ON THE WINCH: \"THEY KNOW HOW WE MOVE\""),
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
                        TEXT("HARBOR MASTER: Morning bullion barge just tied up beneath The Skylark. Walk the quay with us — tide's quiet, which makes my knees itch."),
                        TEXT("RILEY: Wait... that airship's shadow hasn't drifted a single yard in twenty minutes. Somebody's watching the piers.")
                    },
                    {
                        TEXT("SECURE WEST CARGO PIER   •   BULLION CRATES"),
                        TEXT("WEST PIER"),
                        TEXT("SECURING PIER"),
                        FVector(-1380.f, -620.f, 20.f), 310.f, 3.0f, 5, 1,
                        TEXT("HARBOR MASTER: Raiders over the West Pier pilings! Keep those wharf-rats off Ashgate's bullion crates!"),
                        TEXT("CLARA: Hold the crane lane — they're moving in disciplined pairs, not a drunken raid.")
                    },
                    {
                        TEXT("SECURE EAST BOAT PIER   •   CRANE DECK"),
                        TEXT("EAST PIER"),
                        TEXT("SECURING PIER"),
                        FVector(1380.f, -620.f, 20.f), 310.f, 3.0f, 6, 2,
                        TEXT("PHOENIX: West Pier's ours — second crew's swarming the East Crane Deck to box in the Harbor Master!"),
                        TEXT("RILEY: Listen to their brass whistles! Those are MY bell-flank callouts — they've got my stolen field notebook!")
                    },
                    {
                        TEXT("HOLD THE BRASS MOORING SPIRE   •   UPPER DECK"),
                        TEXT("MOORING SPIRE"),
                        TEXT("PROTECTING TETHER"),
                        FVector(-175.f, -240.f, 370.f), 330.f, 3.0f, 7, 3,
                        TEXT("HARBOR MASTER: Cut that mooring cable and forty tons of ballast drops straight through Customs! Get up the Spire!"),
                        TEXT("RILEY: Don't fight the same angle twice — he's timing every dash you made in Canton and the Square!")
                    }
                }
            },

            // 4: THE BURIED GALLERIES (Underground Ant-Kin Breach in Central Station Stratum -1!)
            {
                TEXT("antkin"),
                TEXT("BURIED GALLERIES"),
                TEXT("SUBWAY  •  ANT-KIN"),
                TEXT("Rebuilder sappers blast beneath Central Station into the ancient Ant-Kin vaults. Ring the truce before they crack Ashgate's foundation bell."),
                TEXT("/Game/Firebird/Maps/L_TownSubwayNight"),
                TEXT(""),
                TEXT("BURIED SEALS DEFENDED"),
                TEXT("ODO: The Deep Keepers heard your chord! Bring down that Rebuilder Iron Colossus before it shatters the tracks!"),
                TEXT("RECKONER: Stratum minus-one was scheduled to stay silent until Tuesday. Closing the subterranean account now."),
                TEXT("ODO: Put your boot on the rail. Hear that low C-sharp hum? That's the Deep Keepers saying thank you in bronze."),
                TEXT("Ant-Kin Foundation Seal"),
                TEXT("ASHGATE CHRONICLE: \"SUBWAY TREMORS CEASE AT DAWN; ANCIENT BRONZE SEALS FOUND LOCKED FROM BELOW\""),
                TEXT("LEDGER CLUE 5 / 6  •  REBUILDER BLAST MAP DATED FOR FRIDAY: \"IGNITE FOUR CORNERS — POUR PLAIN BLOCKS\""),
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
                        TEXT("ODO: Last night train's tucked in the west tunnel. Put your hand on the rail — hear that C-sharp hum? Something's drilling into bronze."),
                        TEXT("PHOENIX: If the old bells under the subway are singing at midnight, it isn't for a festival.")
                    },
                    {
                        TEXT("SEAL BREACH 1 / 3   •   WEST PLATFORM"),
                        TEXT("WEST TUNNEL SEAL"),
                        TEXT("SEALING BREACH"),
                        FVector(-1280.f, -540.f, -1140.f), 310.f, 3.0f, 5, 1,
                        TEXT("ODO: Blast charges! Rebuilder sappers just cracked an Ant-Kin gallery — and the Deep Keepers are tearing into them!"),
                        TEXT("ODO: Don't mistake who started this! The Ant-Kin remember the last Reset — they're bracing our foundation bell!")
                    },
                    {
                        TEXT("DEFEND BREACH 2 / 3   •   SOUTH STEALTH CULVERT"),
                        TEXT("SOUTH CULVERT"),
                        TEXT("SECURING CULVERT"),
                        FVector(0.f, -1180.f, -1240.f), 310.f, 3.0f, 6, 2,
                        TEXT("RILEY: Crossfire in the south culvert! Sappers are planting thermite right on the copper resonance conduit!"),
                        TEXT("PHOENIX: Clear the culvert and pull those charges before Stratum minus-one caves in!")
                    },
                    {
                        TEXT("HOLD THE CENTRAL BRASS OVERPASS   •   SIGNAL THE TRUCE"),
                        TEXT("BRASS OVERPASS"),
                        TEXT("SIGNALING TRUCE"),
                        FVector(0.f, 0.f, -780.f), 330.f, 3.0f, 7, 3,
                        TEXT("ODO: Ride the pneumatic vents to the Brass Overpass! Hold the rail-bell so the Ant-Kin hear we're friends and bolt the lower gates!"),
                        TEXT("RILEY: Wait — look at the sapper map on the grate. Four corner ignition points across Ashgate... dated for tomorrow night!")
                    }
                }
            },

            // 5: NEIGHBORHOOD WATCH (Home Block Ambush in Hanseatic Twin Yards at Curfew Night!)
            {
                TEXT("twin"),
                TEXT("NEIGHBORHOOD WATCH"),
                TEXT("TWIN YARDS  •  HOME"),
                TEXT("Every porch lantern dies at once as the Rhenish Cartel hits your home block — with a fresh red-chalk cross painted on your front door."),
                TEXT("/Game/Firebird/Maps/L_TownTwinNight"),
                TEXT("hanseatic_sun_house"),
                TEXT("HOME BLOCK SAVED"),
                TEXT("CLARA: South barricade's splintering — Cartel Heavy in the courtyard! Hold our front porch!"),
                TEXT("RECKONER: Ashgate is 97% counted. Remainder: one stubborn block and one bright flame. Let us settle the balance at your door."),
                TEXT("PHOENIX: Every porch lantern on our block just clicked back on. Leave the red chalk on the door — let him see who lives here."),
                TEXT("Twin Yards Cellar Ledger"),
                TEXT("ASHGATE CHRONICLE: \"TWIN YARDS STANDS THROUGH CURFEW; NEIGHBORS SCRUB RED-CHALK MARKS OFF EVERY DOOR\""),
                TEXT("LEDGER CLUE 6 / 6  •  FINAL ENTRY IN CELLAR: \"ASHGATE RESET — SUNSET TOMORROW — SIGN THE SKYLARK\""),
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
                        TEXT("CLARA: Long shift. Let's cut through the Bell-Shrine courtyard before curfew — wait. Why did every porch lantern on our block just go dark?"),
                        TEXT("PHOENIX: Look at our front door. Fresh red chalk. We just became personal business.")
                    },
                    {
                        TEXT("DEFEND SUN HOUSE   •   EAST 2ND FLOOR"),
                        TEXT("SUN HOUSE"),
                        TEXT("SECURING HOUSE"),
                        FVector(960.f, 0.f, 410.f), 290.f, 2.5f, 5, 1,
                        TEXT("CLARA: Rhenish Cartel hit Sun House with fire-oil! Take the second-floor gallery before they torch the shutters!"),
                        TEXT("PHOENIX: Tea can wait till dawn. Nobody burns our neighbors out of their own beds.")
                    },
                    {
                        TEXT("FLUSH THE VAULTED CELLAR   •   STRATUM -1"),
                        TEXT("BURIED CELLAR"),
                        TEXT("CLEARING CELLAR"),
                        FVector(0.f, 0.f, -240.f), 310.f, 2.5f, 6, 2,
                        TEXT("RILEY: Cellar hatches are wide open! The Bung-Hammer Coopers realized they were hired to burn their own block and turned on the Cartel!"),
                        TEXT("ODO: Good lads! Drop into the cellar and grab whatever ledger that Cartel captain is carrying!")
                    },
                    {
                        TEXT("HOLD MOON HOUSE   •   WEST ROOF BRIDGE"),
                        TEXT("MOON HOUSE"),
                        TEXT("HOLDING BLOCK"),
                        FVector(-960.f, 0.f, 410.f), 290.f, 2.5f, 6, 3,
                        TEXT("ODO: Across the high timber bridge to Moon House! Sweep the eaves before the wind carries sparks to the market!"),
                        TEXT("CLARA: We've got the cellar ledger. Every raid, every missing coil, every dry canal — it all signs back to The Skylark.")
                    }
                }
            },

            // 6: ACT III CLIMAX — THE GREAT FIRE (All Six Quarters Rally Beneath The Skylark on Harbor Fire Night!)
            {
                TEXT("greatfire"),
                TEXT("THE GREAT FIRE"),
                TEXT("ACT III  •  CLIMAX"),
                TEXT("Sunset arrives and The Skylark lowers over Harbor Quay to ignite Ashgate. All six quarters rally together — break the Reset Engine and ring the full bell grid."),
                TEXT("/Game/Firebird/Maps/L_TownHarborNight"),
                TEXT("harbor_west_customs"),
                TEXT("THE GREAT FIRE BROKEN"),
                TEXT("CLARA: Every pier is holding — look out! The Reckoner's flagship Bell Giant just dropped off The Skylark's gantry!"),
                TEXT("RECKONER: Ashgate: 99% counted. Remainder... refuses to close. Error in column one. Sending the final weight myself."),
                TEXT("CLARA: Sun's coming up over a quiet harbor. Vane's already arguing with Elder Lin about whose lanterns saved the quay."),
                TEXT("The Skylark's Master Ledger"),
                TEXT("ASHGATE CHRONICLE EXTRA: \"GREAT FIRE BROKEN AT HARBOR QUAY — ALL SIX QUARTERS STAND; THE SKYLARK FLEES THE BAY\""),
                TEXT("LEDGER CLOSED  •  ASHGATE REMAINS UNCOUNTABLE  •  THE BELLS STILL RING"),
                FVector(320.f, 200.f, 208.f),
                2, // BellGiant
                0, // Primary: Rebuilder Torchmen & Sappers
                2, // Rival: Harbor Syndicate breaking ranks in the chaos
                {
                    {
                        TEXT("RALLY AT CUSTOMS QUAY   •   SIX QUARTERS ANSWER"),
                        TEXT("CUSTOMS RALLY"),
                        TEXT("RALLYING QUARTERS"),
                        FVector(0.f, 500.f, 20.f), 440.f, 0.f, 0, 1,
                        TEXT("CLARA: Six quarters answered the bell. Vane's fire-pumper is on the wharf, Elder Lin's lanterns lit the lanes, and Odo's Ant-Kin braced the vaults."),
                        TEXT("CAPT. VANE: Eighty pounds on every hose and a whole city at our backs. Let the bastard try to burn Ashgate tonight!")
                    },
                    {
                        TEXT("BREAK THE TORCH LINE   •   WEST CARGO PIER"),
                        TEXT("WEST BRAZIER"),
                        TEXT("BREAKING TORCH LINE"),
                        FVector(-1380.f, -620.f, 20.f), 320.f, 3.0f, 6, 2,
                        TEXT("ELDER LIN: Canton silk-lanterns are up — the whole harbor can see them coming! Break the Rebuilder torch line on the West Pier!"),
                        TEXT("CAPT. VANE: Push 'em off the timber pilings! Keep that fire-oil out of our canal wind!")
                    },
                    {
                        TEXT("HOLD THE CRANE DECK   •   STOP THE BALLAST DROP"),
                        TEXT("EAST CRANE DECK"),
                        TEXT("HOLDING CRANE"),
                        FVector(1380.f, -620.f, 20.f), 320.f, 3.0f, 7, 3,
                        TEXT("HARBOR MASTER: They're lowering incendiary ballast onto the East Crane Deck! Cut their rigging before the warehouse catches!"),
                        TEXT("RILEY: He's broadcasting my page-nineteen timings straight from The Skylark's bridge — break pattern, don't fight the same angle twice!")
                    },
                    {
                        TEXT("RING THE BRASS MOORING SPIRE   •   WAKE THE BELL GRID"),
                        TEXT("MOORING SPIRE"),
                        TEXT("RINGING BELL GRID"),
                        FVector(-175.f, -240.f, 370.f), 340.f, 3.5f, 8, 3,
                        TEXT("ODO: Climb the Brass Mooring Spire and strike the master chord! Every bell from Canton to Twin Yards is waiting to sing back!"),
                        TEXT("PHOENIX: Hear that? Canton's bronze bell just answered the Spire — five miles across the water, right on beat.")
                    }
                }
            }
        };
        static bool bJsonLoaded = false;
        if (!bJsonLoaded)
        {
            bJsonLoaded = true;
            AppendJsonContracts(All);
        }
        return All;
    }

    const TArray<FFBMemoryCallbackDef>& MemoryCallbacks()
    {
        static const TArray<FFBMemoryCallbackDef> Mem = {
            {
                TEXT("vane_sluices"), 0, TEXT("cleared_fire"),
                TEXT("CAPT. VANE: You gave me my canal sluices back last shift — every pump on this wharf is roaring because of you.")
            },
            {
                TEXT("lin_weavers"), 1, TEXT("cleared_canton"),
                TEXT("ELDER LIN: You brought my tea-house weavers down off that balcony alive. Tonight Canton lights the whole pier for you.")
            },
            {
                TEXT("harbor_convoys"), 2, TEXT("convoys_2"),
                TEXT("HARBOR MASTER: Heard you wrecked cartel wagons across the bridges — glad that arm is on our East Crane tonight.")
            },
            {
                TEXT("odo_antkin"), 3, TEXT("cleared_antkin"),
                TEXT("ODO: You kept faith down in Stratum minus-one — the Ant-Kin just struck the lower foundation bell right under our boots!")
            },
            {
                TEXT("reckoner_deal"), 100, TEXT("deals_cut"),
                TEXT("RECKONER: Curious. You took Syndicate brass earlier this week, yet you choose to stand in the rain on this pier.")
            },
            {
                TEXT("clara_grudge"), 100, TEXT("grudge_high"),
                TEXT("CLARA: Half the harbor syndicates swore a blood grudge against you — and not one of them dared cross our line tonight.")
            }
        };
        return Mem;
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
