// Living-Port World Drama & Probability Director (docs/CAMPAIGN_DESIGN.md Section 7).
// Loads engine/Content/Firebird/Data/Ashgate/ashgate-factions.json, tracks faction grudges,
// city wealth, water pressure, and Underground Ant-Kin mood, and rolls probability-driven
// Dispatch Board hotspots and 3-way turf-war flashpoints across Ashgate.
#include "FBWorldDrama.h"
#include "FBContract.h"
#include "FBAshgateWorld.h"
#include "Firebird.h"
#include "HAL/PlatformProcess.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"

namespace FBWorldDrama
{
    static FFBWorldDramaState GState;

    static int32 Clamp100(int32 V, int32 Lo = 0, int32 Hi = 100)
    {
        return FMath::Clamp(V, Lo, Hi);
    }

    static bool CanPersist()
    {
        return !FParse::Param(FCommandLine::Get(), TEXT("FBAuto")) &&
            !FParse::Param(FCommandLine::Get(), TEXT("FBAgent"));
    }

    static FString DramaSavePath()
    {
        return FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("FirebirdCoop"), TEXT("world_drama.ini"));
    }

    static FName FireNodeForContract(const FString& ContractId)
    {
        if (ContractId == TEXT("canton"))    return FName(TEXT("canton_silk_guildhouse"));
        if (ContractId == TEXT("bank"))      return FName(TEXT("square_south_arcade"));
        if (ContractId == TEXT("fire"))      return FName(TEXT("canal_sluice_bridge"));
        if (ContractId == TEXT("harbor"))    return FName(TEXT("harbor_west_customs"));
        if (ContractId == TEXT("twin"))      return FName(TEXT("hanseatic_sun_house"));
        if (ContractId == TEXT("greatfire")) return FName(TEXT("harbor_west_customs"));
        return NAME_None;
    }

    static void LoadFactionsJson(FFBWorldDramaState& S)
    {
        S.Tensions.Reset();
        S.ConvoyRoutes.Reset();
        S.SyndicateOffers.Reset();
        const FString JsonPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Ashgate/ashgate-factions.json"));
        FString Raw;
        if (!FFileHelper::LoadFileToString(Raw, *JsonPath))
        {
            UE_LOG(LogFirebird, Warning, TEXT("FB_DRAMA missing %s — using built-in faction defaults"), *JsonPath);
            return;
        }
        TSharedPtr<FJsonObject> Root;
        const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
        if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
        {
            UE_LOG(LogFirebird, Warning, TEXT("FB_DRAMA invalid JSON in %s"), *JsonPath);
            return;
        }
        const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
        if (!Root->TryGetArrayField(TEXT("pairwise_relations"), Arr))
            Root->TryGetArrayField(TEXT("initial_tensions"), Arr);
        if (Arr)
        {
            for (const TSharedPtr<FJsonValue>& Val : *Arr)
            {
                const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
                if (!Obj.IsValid()) continue;
                FFBFactionTension T;
                Obj->TryGetStringField(TEXT("a"), T.A);
                Obj->TryGetStringField(TEXT("b"), T.B);
                Obj->TryGetNumberField(TEXT("score"), T.Score);
                if (!Obj->TryGetStringField(TEXT("status"), T.State))
                    Obj->TryGetStringField(TEXT("state"), T.State);
                if (!Obj->TryGetStringField(TEXT("note"), T.Hook))
                    Obj->TryGetStringField(TEXT("hook"), T.Hook);
                S.Tensions.Add(MoveTemp(T));
            }
        }
        const TSharedPtr<FJsonObject>* SubObj = nullptr;
        if (Root->TryGetObjectField(TEXT("subterranean_faction"), SubObj) && SubObj && SubObj->IsValid())
        {
            int32 Mood = 0;
            if ((*SubObj)->TryGetNumberField(TEXT("starting_mood"), Mood))
                S.AntKinTrust = Mood;
        }
        const TArray<TSharedPtr<FJsonValue>>* ConvoyArr = nullptr;
        if (Root->TryGetArrayField(TEXT("convoy_routes"), ConvoyArr) && ConvoyArr)
        {
            for (const TSharedPtr<FJsonValue>& Val : *ConvoyArr)
            {
                const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
                if (!Obj.IsValid()) continue;
                FFBConvoyRouteDef R;
                Obj->TryGetStringField(TEXT("id"), R.Id);
                Obj->TryGetStringField(TEXT("map"), R.Map);
                Obj->TryGetStringField(TEXT("district"), R.District);
                Obj->TryGetStringField(TEXT("quarter"), R.Quarter);
                FString KindStr, TierStr;
                Obj->TryGetStringField(TEXT("kind"), KindStr);
                Obj->TryGetStringField(TEXT("faction_tier"), TierStr);
                R.bCartel = !KindStr.Equals(TEXT("smuggler"), ESearchCase::IgnoreCase);
                R.bSyndicateTier = !TierStr.Equals(TEXT("crew"), ESearchCase::IgnoreCase);
                Obj->TryGetStringField(TEXT("faction_name"), R.FactionName);
                Obj->TryGetStringField(TEXT("rival_gang_name"), R.RivalGangName);
                Obj->TryGetStringField(TEXT("route_name"), R.RouteName);
                Obj->TryGetStringField(TEXT("cargo"), R.Cargo);
                double Spd = 225.0;
                if (Obj->TryGetNumberField(TEXT("speed_cm_s"), Spd)) R.Speed = static_cast<float>(Spd);
                const TArray<TSharedPtr<FJsonValue>>* TintArr = nullptr;
                if (Obj->TryGetArrayField(TEXT("banner_tint"), TintArr) && TintArr && TintArr->Num() >= 3)
                    R.BannerColor = FLinearColor(float((*TintArr)[0]->AsNumber()), float((*TintArr)[1]->AsNumber()), float((*TintArr)[2]->AsNumber()));
                const TArray<TSharedPtr<FJsonValue>>* WpArr = nullptr;
                if (Obj->TryGetArrayField(TEXT("waypoints"), WpArr) && WpArr)
                {
                    for (const TSharedPtr<FJsonValue>& Wv : *WpArr)
                    {
                        const TArray<TSharedPtr<FJsonValue>>* Pt = nullptr;
                        if (Wv.IsValid() && Wv->TryGetArray(Pt) && Pt && Pt->Num() >= 3)
                            R.Waypoints.Add(FVector((*Pt)[0]->AsNumber(), (*Pt)[1]->AsNumber(), (*Pt)[2]->AsNumber()));
                    }
                }
                if (R.Waypoints.Num() >= 2) S.ConvoyRoutes.Add(MoveTemp(R));
            }
        }
        const TArray<TSharedPtr<FJsonValue>>* OfferArr = nullptr;
        if (Root->TryGetArrayField(TEXT("syndicate_offers"), OfferArr) && OfferArr)
        {
            for (const TSharedPtr<FJsonValue>& Val : *OfferArr)
            {
                const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
                if (!Obj.IsValid()) continue;
                FFBSyndicateOfferDef O;
                Obj->TryGetStringField(TEXT("id"), O.Id);
                Obj->TryGetStringField(TEXT("kind"), O.Kind);
                Obj->TryGetStringField(TEXT("broker_quarter"), O.BrokerQuarter);
                Obj->TryGetStringField(TEXT("broker_name"), O.BrokerName);
                Obj->TryGetStringField(TEXT("title"), O.Title);
                Obj->TryGetStringField(TEXT("pitch"), O.Pitch);
                Obj->TryGetStringField(TEXT("accept_tag"), O.AcceptTag);
                Obj->TryGetStringField(TEXT("decline_tag"), O.DeclineTag);
                Obj->TryGetNumberField(TEXT("spark_cost"), O.SparkCost);
                double Dur = 16.0;
                if (Obj->TryGetNumberField(TEXT("duration_sec"), Dur)) O.DurationSec = static_cast<float>(Dur);
                Obj->TryGetNumberField(TEXT("grudge_delta_accept"), O.GrudgeAccept);
                Obj->TryGetNumberField(TEXT("grudge_delta_decline"), O.GrudgeDecline);
                Obj->TryGetNumberField(TEXT("watch_delta_accept"), O.WatchAccept);
                Obj->TryGetNumberField(TEXT("watch_delta_decline"), O.WatchDecline);
                Obj->TryGetNumberField(TEXT("antkin_delta_accept"), O.AntKinAccept);
                if (!O.Id.IsEmpty() && !O.Title.IsEmpty()) S.SyndicateOffers.Add(MoveTemp(O));
            }
        }
        UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA loaded %d tensions, %d convoy_routes, %d syndicate_offers from ashgate-factions.json (antkin=%d)"),
            S.Tensions.Num(), S.ConvoyRoutes.Num(), S.SyndicateOffers.Num(), S.AntKinTrust);
    }

    FFBWorldDramaState& State()
    {
        EnsureLoaded();
        return GState;
    }

    void EnsureLoaded()
    {
        if (GState.bLoaded) return;
        GState.bLoaded = true;
        LoadFactionsJson(GState);
        LoadSavedState();
        if (GState.Headline.IsEmpty())
            RollNextShift(0);
    }

    void SaveState()
    {
        if (!CanPersist()) return;
        const FFBWorldDramaState& S = GState;
        FString Out = FString::Printf(
            TEXT("shift=%d\r\ncanton_trust=%d\r\nfire_trust=%d\r\nwatch_trust=%d\r\nantkin_trust=%d\r\ngrudge=%d\r\nrebuilder=%d\r\nwater=%d\r\ngold=%d\r\nhot=%d\r\nturf_war=%d\r\nconvoys_hit=%d\r\nconvoys_pass=%d\r\ndeals_cut=%d\r\ndeals_defied=%d\r\nlast_note=%s\r\n"),
            S.ShiftNumber, S.CantonTrust, S.FireBrigadeTrust, S.WatchTrust, S.AntKinTrust,
            S.SyndicateGrudge, S.RebuilderReadiness, S.WaterPressure, S.GoldFlow,
            S.HotContractIndex, S.bTurfWarActive ? 1 : 0,
            S.ConvoysIntercepted, S.ConvoysPassed, S.DealsCut, S.DealsDefied,
            *S.LastOutcomeNote.Replace(TEXT("\r"), TEXT(" ")).Replace(TEXT("\n"), TEXT(" ")));
        if (!S.ClearedContracts.IsEmpty())
        {
            TArray<FString> Sorted = S.ClearedContracts.Array();
            Sorted.Sort();
            Out += FString::Printf(TEXT("cleared=%s\r\n"), *FString::Join(Sorted, TEXT(",")));
        }
        for (const auto& Pair : S.FireStates)
            if (!Pair.Key.IsNone() && !Pair.Value.IsNone())
                Out += FString::Printf(TEXT("fire_%s=%s\r\n"), *Pair.Key.ToString(), *Pair.Value.ToString());
        FFileHelper::SaveStringToFile(Out, *DramaSavePath());
    }

    void LoadSavedState()
    {
        if (!CanPersist()) return;
        FString Raw;
        if (!FFileHelper::LoadFileToString(Raw, *DramaSavePath())) return;
        FFBWorldDramaState& S = GState;
        int32 Val = 0;
        if (FParse::Value(*Raw, TEXT("shift="), Val)) S.ShiftNumber = FMath::Max(1, Val);
        if (FParse::Value(*Raw, TEXT("canton_trust="), Val)) S.CantonTrust = Clamp100(Val, -100, 100);
        if (FParse::Value(*Raw, TEXT("fire_trust="), Val)) S.FireBrigadeTrust = Clamp100(Val, -100, 100);
        if (FParse::Value(*Raw, TEXT("watch_trust="), Val)) S.WatchTrust = Clamp100(Val, -100, 100);
        if (FParse::Value(*Raw, TEXT("antkin_trust="), Val)) S.AntKinTrust = Clamp100(Val, -100, 100);
        if (FParse::Value(*Raw, TEXT("grudge="), Val)) S.SyndicateGrudge = Clamp100(Val);
        if (FParse::Value(*Raw, TEXT("rebuilder="), Val)) S.RebuilderReadiness = Clamp100(Val);
        if (FParse::Value(*Raw, TEXT("water="), Val)) S.WaterPressure = Clamp100(Val);
        if (FParse::Value(*Raw, TEXT("gold="), Val)) S.GoldFlow = Clamp100(Val);
        if (FParse::Value(*Raw, TEXT("convoys_hit="), Val)) S.ConvoysIntercepted = FMath::Max(0, Val);
        if (FParse::Value(*Raw, TEXT("convoys_pass="), Val)) S.ConvoysPassed = FMath::Max(0, Val);
        if (FParse::Value(*Raw, TEXT("deals_cut="), Val)) S.DealsCut = FMath::Max(0, Val);
        if (FParse::Value(*Raw, TEXT("deals_defied="), Val)) S.DealsDefied = FMath::Max(0, Val);
        TArray<FString> Lines;
        Raw.ParseIntoArrayLines(Lines, true);
        for (const FString& Line : Lines)
        {
            if (Line.StartsWith(TEXT("last_note=")))
                S.LastOutcomeNote = Line.Mid(10).TrimStartAndEnd();
            else if (Line.StartsWith(TEXT("cleared=")))
            {
                TArray<FString> Ids;
                Line.Mid(8).ParseIntoArray(Ids, TEXT(","), true);
                for (const FString& Cid : Ids)
                {
                    const FString Clean = Cid.TrimStartAndEnd().ToLower();
                    if (!Clean.IsEmpty()) S.ClearedContracts.Add(Clean);
                }
            }
            else if (Line.StartsWith(TEXT("fire_")))
            {
                FString K, V;
                if (Line.Mid(5).Split(TEXT("="), &K, &V))
                {
                    const FName Node(*K.TrimStartAndEnd());
                    const FName Phase(*V.TrimStartAndEnd());
                    if (!Node.IsNone() && AFBAshgateWorld::IsValidFirePhase(Phase))
                        S.FireStates.Add(Node, Phase);
                }
            }
        }
        RollNextShift(0);
        UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA restored world_drama.ini shift=%d fire_nodes=%d"), S.ShiftNumber, S.FireStates.Num());
    }

    void ResetState()
    {
        GState = FFBWorldDramaState();
        GState.bLoaded = true;
        LoadFactionsJson(GState);
        RollNextShift(0);
        SaveState();
    }

    void SetSavedFireState(FName NodeId, FName Phase)
    {
        EnsureLoaded();
        if (NodeId.IsNone() || !AFBAshgateWorld::IsValidFirePhase(Phase)) return;
        GState.FireStates.Add(NodeId, Phase);
        SaveState();
    }

    void ApplySavedFireStatesToWorld(UWorld* World)
    {
        EnsureLoaded();
        AFBAshgateWorld* Ash = AFBAshgateWorld::Get(World);
        if (!Ash || !Ash->HasAuthority()) return;
        for (const auto& Pair : GState.FireStates)
            Ash->SetFireState(Pair.Key, Pair.Value, false);
    }

    void RollNextShift(int32 SeedOverride)
    {
        EnsureLoaded();
        FFBWorldDramaState& S = GState;
        const int32 Num = FBContracts::Count();
        if (Num <= 0) return;

        // Weighted probability roll driven by live world state (Gold Flow, Syndicate Grudge,
        // Water Pressure, Rebuilder Readiness, and Underground Ant-Kin tunnel friction!)
        TArray<int32> Weights;
        Weights.SetNumZeroed(Num);
        for (int32 i = 0; i < Num; ++i)
        {
            const FString Id(FBContracts::Get(i).Id);
            int32 W = 20;
            if (Id == TEXT("canton"))
                W += S.SyndicateGrudge / 2 + FMath::Max(0, 40 - S.CantonTrust) / 2;
            else if (Id == TEXT("bank"))
                W += S.GoldFlow / 2 + S.SyndicateGrudge / 3;
            else if (Id == TEXT("fire"))
                W += S.RebuilderReadiness / 2 + FMath::Max(0, 100 - S.WaterPressure) / 2;
            else if (Id == TEXT("harbor"))
                W += S.GoldFlow / 2 + S.SyndicateGrudge / 2;
            else if (Id == TEXT("antkin"))
                W += S.RebuilderReadiness / 2 + FMath::Max(0, 30 - S.AntKinTrust);
            else if (Id == TEXT("twin"))
                W += S.SyndicateGrudge / 2 + S.RebuilderReadiness / 3;
            else if (Id == TEXT("greatfire"))
                W += S.RebuilderReadiness / 2 + S.ClearedContracts.Num() * 14;
            Weights[i] = FMath::Max(5, W);
        }

        int32 TotalW = 0;
        for (int32 W : Weights) TotalW += W;

        FRandomStream Rng(SeedOverride ? SeedOverride : (S.ShiftNumber * 7919 + S.SyndicateGrudge * 31 + S.RebuilderReadiness * 17 + 1893));
        int32 Pick = Rng.RandRange(0, FMath::Max(0, TotalW - 1));
        int32 Chosen = 0;
        for (int32 i = 0; i < Num; ++i)
        {
            if (Pick < Weights[i]) { Chosen = i; break; }
            Pick -= Weights[i];
        }
        S.HotContractIndex = Chosen;

        // 3-Way Turf War triggers when syndicate grudge is hot, or on Canton / Twin / Underground Ant-Kin clashes
        const FString HotId(FBContracts::Get(Chosen).Id);
        S.bTurfWarActive = (HotId == TEXT("canton") || HotId == TEXT("antkin") || HotId == TEXT("twin") || S.SyndicateGrudge >= 35 || Rng.FRand() < 0.55f);

        if (HotId == TEXT("canton"))
            S.Headline = S.bTurfWarActive
                ? TEXT("HOT DISPATCH: RED-LANTERN RUNNERS & HARBOR SYNDICATE CLASHING IN CANTON  •  3-WAY TURF WAR")
                : TEXT("HOT DISPATCH: MOON-GATE LOCKED IN CANTON QUARTER  •  ELDER LIN REQUESTS WATCH BACKUP");
        else if (HotId == TEXT("bank"))
            S.Headline = TEXT("HOT DISPATCH: GOLD BULLION TRANSFER AT TOWN SQUARE  •  SYNDICATE HEIST CREW SPOTTED");
        else if (HotId == TEXT("fire"))
            S.Headline = TEXT("HOT DISPATCH: CANAL WATER PRESSURE DROPPING  •  CAPTAIN VANE CALLS FOR BRIDGE COVER");
        else if (HotId == TEXT("harbor"))
            S.Headline = TEXT("HOT DISPATCH: GOLD BARGE DOCKED UNDER MOORING SPIRE  •  RIVAL CREWS SWARMING PIERS");
        else if (HotId == TEXT("twin"))
            S.Headline = TEXT("HOT DISPATCH: RHENISH CELLAR CARTEL HIT TWIN YARDS AT CURFEW  •  DEFEND YOUR HOME BLOCK");
        else if (HotId == TEXT("greatfire"))
            S.Headline = TEXT("ACT III FLASHPOINT: THE SKYLARK DESCENDS OVER HARBOR QUAY  •  ALL SIX QUARTERS RALLYING");
        else
            S.Headline = TEXT("HOT DISPATCH: DEEP TREMORS UNDER CENTRAL STATION  •  ANT-KIN CLASHING WITH REBUILDER SAPPERS");

        UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA shift=%d hot=%s turf_war=%d grudge=%d rebuilder=%d antkin=%d"),
            S.ShiftNumber, *HotId, S.bTurfWarActive ? 1 : 0, S.SyndicateGrudge, S.RebuilderReadiness, S.AntKinTrust);
    }

    void RecordOutcome(const FString& ContractId, bool bWon)
    {
        EnsureLoaded();
        FFBWorldDramaState& S = GState;
        const int32 Sign = bWon ? 1 : -1;

        if (ContractId == TEXT("canton"))
        {
            S.CantonTrust = Clamp100(S.CantonTrust + 20 * Sign, -100, 100);
            S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + (bWon ? 15 : -5));
            S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + (bWon ? -10 : 12));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: CANTON HOSTAGES FREED  •  GUILD TRUST +20  •  HARBOR SYNDICATE HOLDS A GRUDGE")
                : TEXT("LAST SHIFT: CANTON RAIDERS ESCAPED  •  REBUILDER READINESS ROSE");
        }
        else if (ContractId == TEXT("bank"))
        {
            S.WatchTrust = Clamp100(S.WatchTrust + 18 * Sign, -100, 100);
            S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + (bWon ? 20 : -5));
            S.GoldFlow = Clamp100(S.GoldFlow + (bWon ? 10 : -15));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: ASSAY BANK SAVED  •  WATCH TRUST +18  •  SYNDICATE GRUDGE SPIKED")
                : TEXT("LAST SHIFT: GOLD VAULT BREACHED  •  PORT BULLION FLOW DROPPED");
        }
        else if (ContractId == TEXT("fire"))
        {
            S.FireBrigadeTrust = Clamp100(S.FireBrigadeTrust + 25 * Sign, -100, 100);
            S.WaterPressure = Clamp100(S.WaterPressure + 20 * Sign);
            S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + (bWon ? -14 : 18));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: CANAL SLUICES RESTORED  •  FIRE BRIGADE TRUST +25  •  WATER PRESSURE HIGH")
                : TEXT("LAST SHIFT: CANAL PUMPS SABOTAGED  •  FIRE DANGER RISING");
        }
        else if (ContractId == TEXT("harbor"))
        {
            S.WatchTrust = Clamp100(S.WatchTrust + 15 * Sign, -100, 100);
            S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + (bWon ? 18 : -5));
            S.GoldFlow = Clamp100(S.GoldFlow + (bWon ? 12 : -18));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: HARBOR PIERS HELD  •  AIRSHIP TETHER SAFE  •  PIER SYNDICATE REMEMBERS")
                : TEXT("LAST SHIFT: HARBOR BULLION LOOTED  •  SYNDICATE GAINED STRENGTH");
        }
        else if (ContractId == TEXT("antkin"))
        {
            S.AntKinTrust = Clamp100(S.AntKinTrust + 30 * Sign, -100, 100);
            S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + (bWon ? -15 : 18));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: BURIED SEALS DEFENDED  •  ANT-KIN TRUST +30  •  UNDERWAY SHORTCUTS UNBARRED")
                : TEXT("LAST SHIFT: REBUILDER DRILLS BREACHED STRATUM -1  •  ANT-KIN GROW HOSTILE");
        }
        else if (ContractId == TEXT("twin"))
        {
            S.WatchTrust = Clamp100(S.WatchTrust + 18 * Sign, -100, 100);
            S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + (bWon ? 15 : -5));
            S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + (bWon ? -12 : 14));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: TWIN YARDS HELD  •  SUN HOUSE RESTORED  •  CELLAR CARTEL DRIVEN BACK")
                : TEXT("LAST SHIFT: SUN HOUSE BURNED  •  REBUILDERS CLAIMED THE HOME BLOCK");
        }
        else if (ContractId == TEXT("greatfire"))
        {
            S.WatchTrust = Clamp100(S.WatchTrust + 25 * Sign, -100, 100);
            S.CantonTrust = Clamp100(S.CantonTrust + 20 * Sign, -100, 100);
            S.FireBrigadeTrust = Clamp100(S.FireBrigadeTrust + 25 * Sign, -100, 100);
            S.AntKinTrust = Clamp100(S.AntKinTrust + 20 * Sign, -100, 100);
            S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + (bWon ? -40 : 25));
            S.LastOutcomeNote = bWon
                ? TEXT("LAST SHIFT: THE GREAT FIRE BROKEN  •  ALL SIX QUARTERS STAND  •  THE SKYLARK FLED THE BAY")
                : TEXT("LAST SHIFT: HARBOR QUAY BURNING  •  THE RECKONER'S RESET ENGINE ADVANCES");
        }

        if (bWon && !ContractId.IsEmpty())
        {
            S.ClearedContracts.Add(ContractId.ToLower());
            const int32 Idx = FBContracts::FindById(ContractId);
            if (Idx != INDEX_NONE && FBContracts::Get(Idx).ChronicleHeadline && FBContracts::Get(Idx).ChronicleHeadline[0])
                PushEvent(FBContracts::Get(Idx).ChronicleHeadline);
        }

        // Persist building restoration vs. plain Rebuilder takeover for the contract's landmark node!
        const FName FireNode = FireNodeForContract(ContractId);
        if (!FireNode.IsNone())
            S.FireStates.Add(FireNode, FName(bWon ? TEXT("restored_guild") : TEXT("rebuilt_plain")));
        if (!S.LastOutcomeNote.IsEmpty())
            PushEvent(S.LastOutcomeNote);

        ++S.ShiftNumber;
        RollNextShift(0);
        SaveState();
    }

    void PushEvent(const FString& Line)
    {
        EnsureLoaded();
        if (Line.IsEmpty()) return;
        FFBWorldDramaState& S = GState;
        S.RecentEvents.Insert(Line, 0);
        while (S.RecentEvents.Num() > 6) S.RecentEvents.Pop();
    }

    void AdjustTension(const FString& FactionA, const FString& FactionB, int32 Delta)
    {
        EnsureLoaded();
        if (Delta == 0) return;
        FFBWorldDramaState& S = GState;
        for (FFBFactionTension& T : S.Tensions)
        {
            const bool bMatch = (T.A.Equals(FactionA, ESearchCase::IgnoreCase) && T.B.Equals(FactionB, ESearchCase::IgnoreCase))
                || (T.A.Equals(FactionB, ESearchCase::IgnoreCase) && T.B.Equals(FactionA, ESearchCase::IgnoreCase))
                || (FactionB.IsEmpty() && (T.A.Equals(FactionA, ESearchCase::IgnoreCase) || T.B.Equals(FactionA, ESearchCase::IgnoreCase)));
            if (!bMatch) continue;
            T.Score = Clamp100(T.Score + Delta, -100, 100);
            T.State = T.Score <= -40 ? TEXT("grudge") : T.Score < 0 ? TEXT("tension") : T.Score >= 30 ? TEXT("deal") : TEXT("guarded");
        }
    }

    void RecordConvoyOutcome(const FString& FactionName, const FString& QuarterKey, bool bIntercepted, bool bBetrayed, bool bSafePassage)
    {
        EnsureLoaded();
        FFBWorldDramaState& S = GState;
        if (bIntercepted)
        {
            ++S.ConvoysIntercepted;
            const int32 GrudgeSpike = bBetrayed ? 24 : 14;
            S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + GrudgeSpike);
            S.WatchTrust = Clamp100(S.WatchTrust + (bBetrayed ? 4 : 10), -100, 100);
            S.GoldFlow = Clamp100(S.GoldFlow + 8);
            AdjustTension(QuarterKey, FString(), bBetrayed ? -15 : -8);
            S.bTurfWarActive = S.bTurfWarActive || S.SyndicateGrudge >= 35;
            const FString Note = bBetrayed
                ? FString::Printf(TEXT("TRUCE BROKEN! %s CONVOY SMASHED  •  BLOOD GRUDGE +%d"), *FactionName.ToUpper(), GrudgeSpike)
                : FString::Printf(TEXT("INTERCEPTED %s CONVOY  •  GRUDGE +%d  •  CONTRABAND SEIZED"), *FactionName.ToUpper(), GrudgeSpike);
            PushEvent(Note);
            S.LastOutcomeNote = Note;
            UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA convoy_intercepted faction=%s betrayed=%d grudge=%d"), *FactionName, bBetrayed ? 1 : 0, S.SyndicateGrudge);
        }
        else
        {
            ++S.ConvoysPassed;
            if (bSafePassage)
            {
                S.SyndicateGrudge = Clamp100(S.SyndicateGrudge - 8);
                S.GoldFlow = Clamp100(S.GoldFlow + 6);
                AdjustTension(QuarterKey, FString(), 10);
                PushEvent(FString::Printf(TEXT("SAFE PASSAGE HONORED: %s CONVOY CLEARED BRIDGE"), *FactionName.ToUpper()));
            }
            else
            {
                S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + 4);
                S.RebuilderReadiness = Clamp100(S.RebuilderReadiness + 4);
                PushEvent(FString::Printf(TEXT("%s CONVOY SLIPPED ACROSS  •  UNDERWORLD TREASURY UP"), *FactionName.ToUpper()));
            }
            UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA convoy_passed faction=%s safe=%d grudge=%d"), *FactionName, bSafePassage ? 1 : 0, S.SyndicateGrudge);
        }
        SaveState();
    }

    void RecordSyndicateDeal(const FString& BrokerName, const FString& DealTitle, bool bAccepted, int32 GrudgeDelta, int32 WatchDelta, int32 AntKinDelta)
    {
        EnsureLoaded();
        FFBWorldDramaState& S = GState;
        if (bAccepted) ++S.DealsCut;
        else ++S.DealsDefied;
        S.SyndicateGrudge = Clamp100(S.SyndicateGrudge + GrudgeDelta);
        S.WatchTrust = Clamp100(S.WatchTrust + WatchDelta, -100, 100);
        S.AntKinTrust = Clamp100(S.AntKinTrust + AntKinDelta, -100, 100);
        S.bTurfWarActive = S.bTurfWarActive || S.SyndicateGrudge >= 35;
        const FString Note = bAccepted
            ? FString::Printf(TEXT("DEAL CUT WITH %s: %s"), *BrokerName.ToUpper(), *DealTitle.ToUpper())
            : FString::Printf(TEXT("DEFIED %s: %s  •  WATCH TRUST %+d"), *BrokerName.ToUpper(), *DealTitle.ToUpper(), WatchDelta);
        PushEvent(Note);
        UE_LOG(LogFirebird, Display, TEXT("FB_DRAMA syndicate_deal broker=%s accepted=%d grudge=%d watch=%d antkin=%d"),
            *BrokerName, bAccepted ? 1 : 0, S.SyndicateGrudge, S.WatchTrust, S.AntKinTrust);
        SaveState();
    }

    FString StatusLine()
    {
        const FFBWorldDramaState& S = State();
        return FString::Printf(TEXT("SHIFT %d   •   SYNDICATE GRUDGE %d%%   •   WATER %d%%   •   ANT-KIN %s   •   FIRE RISK %d%%"),
            S.ShiftNumber, S.SyndicateGrudge, S.WaterPressure,
            S.AntKinTrust >= 20 ? TEXT("ALLIED") : S.AntKinTrust <= -15 ? TEXT("HOSTILE") : TEXT("WATCHFUL"),
            S.RebuilderReadiness);
    }
}
