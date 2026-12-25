#include "FBAshgateWorld.h"
#include "FBWorldDrama.h"
#include "FBGate.h"
#include "FBRealmSkyActor.h"
#include "Firebird.h"
#include "FirebirdHUD.h"
#include "Engine/World.h"
#include "Engine/PointLight.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Net/UnrealNetwork.h"
#include "HAL/IConsoleManager.h"

namespace
{
    FAutoConsoleCommandWithWorldAndArgs CmdApplySlice(
        TEXT("fb.slice"),
        TEXT("Apply a canonical Ashgate 3D slice from ashgate-world.json: fb.slice <central_station_day|central_station_night|square_and_subway|underway_full|hold_the_square|...>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World || Args.IsEmpty()) return;
            AFBAshgateWorld* W = AFBAshgateWorld::Get(World);
            if (!W) W = World->SpawnActor<AFBAshgateWorld>();
            if (W) W->ApplySlice(FName(*Args[0].ToLower()), true);
        }));

    FAutoConsoleCommandWithWorldAndArgs CmdSetGate(
        TEXT("fb.gate"),
        TEXT("Open or shut a named Ashgate portal gate live: fb.gate <gate_id> <open|shut>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World || Args.Num() < 2) return;
            AFBAshgateWorld* W = AFBAshgateWorld::Get(World);
            if (!W) W = World->SpawnActor<AFBAshgateWorld>();
            if (W) W->SetNamedGate(FName(*Args[0].ToLower()), Args[1].ToLower() != TEXT("open"));
        }));

    FAutoConsoleCommandWithWorld CmdListGates(
        TEXT("fb.gates"),
        TEXT("List all named AFBGate actors in the current level and their Open/Shut states."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
        {
            if (!World) return;
            int32 N = 0;
            for (TActorIterator<AFBGate> It(World); It; ++It)
            {
                ++N;
                UE_LOG(LogFirebird, Display, TEXT("FB_GATE %s (%s <-> %s, stratum=%d) state=%s"),
                    *It->GateId.ToString(), *It->FromDistrict.ToString(), *It->ToDistrict.ToString(),
                    It->Stratum, It->IsShut() ? TEXT("SHUT") : TEXT("OPEN"));
            }
            UE_LOG(LogFirebird, Display, TEXT("FB_GATES total=%d"), N);
        }));

    FAutoConsoleCommandWithWorldAndArgs CmdSetHour(
        TEXT("fb.hour"),
        TEXT("Switch live Ashgate hour in-place (sky + FBHour pieces + hour-gated portals): fb.hour <dawn|day|dusk|night>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World || Args.IsEmpty()) return;
            AFBAshgateWorld* W = AFBAshgateWorld::Get(World);
            if (!W) W = World->SpawnActor<AFBAshgateWorld>();
            if (W) W->SetHour(FName(*Args[0].ToLower()), true);
        }));

    FAutoConsoleCommandWithWorld CmdShowMarks(
        TEXT("fb.marks"),
        TEXT("Log persistent player marks (breached shortcuts & relit street lanterns) in the current match."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
        {
            if (const AFBAshgateWorld* W = AFBAshgateWorld::Get(World))
            {
                UE_LOG(LogFirebird, Display, TEXT("FB_MARKS hour=%s slice=%s breached=%d lit_lanterns=%d"),
                    *W->ActiveHour.ToString(), *W->ActiveSliceId.ToString(), W->BreachedGates.Num(), W->LitLanternNames.Num());
            }
        }));

    FAutoConsoleCommandWithWorld CmdClearMarks(
        TEXT("fb.clearmarks"),
        TEXT("Reset persistent player marks (breached gates & relit lanterns)."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
        {
            if (AFBAshgateWorld* W = AFBAshgateWorld::Get(World)) W->ClearMatchMarks();
        }));

    FAutoConsoleCommandWithWorldAndArgs CmdSetFireState(
        TEXT("fb.firestate"),
        TEXT("Set live Fire & Rebuilding phase for an Ashgate node: fb.firestate <node_id> <intact|burning|charred|rebuilt_plain|restored_guild>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World || Args.Num() < 2) return;
            AFBAshgateWorld* W = AFBAshgateWorld::Get(World);
            if (!W) W = World->SpawnActor<AFBAshgateWorld>();
            if (W) W->SetFireState(FName(*Args[0].ToLower()), FName(*Args[1].ToLower()), true);
        }));

    FAutoConsoleCommandWithWorld CmdListFireStates(
        TEXT("fb.firestates"),
        TEXT("List all Ashgate Fire & Rebuilding nodes and their current live phases."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
        {
            if (!World) return;
            AFBAshgateWorld* W = AFBAshgateWorld::Get(World);
            if (!W) W = World->SpawnActor<AFBAshgateWorld>();
            if (!W) return;
            const TArray<FName> Ids = W->GetAllFireNodeIds();
            for (const FName& Id : Ids)
            {
                const FFBAshgateFireNodeDef* Def = W->GetFireNodeDef(Id);
                UE_LOG(LogFirebird, Display, TEXT("FB_FIRESTATE %s district=%s quarter=%s cause=%s phase=%s"),
                    *Id.ToString(),
                    Def ? *Def->District.ToString() : TEXT("?"),
                    Def ? *Def->Quarter.ToString() : TEXT("?"),
                    Def ? *Def->StoryCause.ToString() : TEXT("?"),
                    *W->GetFireState(Id).ToString());
            }
            UE_LOG(LogFirebird, Display, TEXT("FB_FIRESTATES total=%d"), Ids.Num());
        }));
}

AFBAshgateWorld::AFBAshgateWorld()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = false;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFBAshgateWorld::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBAshgateWorld, ActiveSliceId);
    DOREPLIFETIME(AFBAshgateWorld, ActiveHour);
    DOREPLIFETIME(AFBAshgateWorld, BreachedGates);
    DOREPLIFETIME(AFBAshgateWorld, LitLanternNames);
    DOREPLIFETIME(AFBAshgateWorld, FireNodeStates);
}

AFBAshgateWorld* AFBAshgateWorld::Get(UWorld* World)
{
    if (World) for (TActorIterator<AFBAshgateWorld> It(World); It; ++It) return *It;
    return nullptr;
}

FString AFBAshgateWorld::DefaultWorldJsonPath()
{
    return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Ashgate/ashgate-world.json"));
}

FString AFBAshgateWorld::DefaultFireStatesJsonPath()
{
    return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Ashgate/ashgate-fire-states.json"));
}

void AFBAshgateWorld::BeginPlay()
{
    Super::BeginPlay();
    LoadGraph();
    LoadFireStates();
    FBWorldDrama::ApplySavedFireStatesToWorld(GetWorld());
    if (!ActiveSliceId.IsNone())
    {
        ApplySlice(ActiveSliceId, false);
    }
    else if (const UWorld* W = GetWorld())
    {
        const FString M = W->GetMapName();
        if (M.EndsWith(TEXT("L_TownSubwayDay"))) ApplySlice(FName(TEXT("central_station_day")), false);
        else if (M.EndsWith(TEXT("L_TownSubwayNight"))) ApplySlice(FName(TEXT("central_station_night")), false);
        else if (M.EndsWith(TEXT("L_TownTwinDay"))) ApplySlice(FName(TEXT("twin_yards_day")), false);
        else if (M.EndsWith(TEXT("L_TownTwinNight"))) ApplySlice(FName(TEXT("twin_yards_night")), false);
        else if (M.EndsWith(TEXT("L_TownCantonDay"))) ApplySlice(FName(TEXT("canton_row_day")), false);
        else if (M.EndsWith(TEXT("L_TownCantonNight"))) ApplySlice(FName(TEXT("canton_row_night")), false);
        else if (M.EndsWith(TEXT("L_TownHarborDay"))) ApplySlice(FName(TEXT("harbor_quay_day")), false);
        else if (M.EndsWith(TEXT("L_TownHarborNight"))) ApplySlice(FName(TEXT("harbor_quay_night")), false);
        else ApplyDynamicWorldPieces();
    }
}

void AFBAshgateWorld::OnRep_Slice()
{
    if (!bLoaded) LoadGraph();
    if (!ActiveSliceId.IsNone()) ApplySlice(ActiveSliceId, true);
}

void AFBAshgateWorld::OnRep_Hour()
{
    ApplyHourPieces(ActiveHour);
}

void AFBAshgateWorld::OnRep_Marks()
{
    ApplyDynamicWorldPieces();
    if (UWorld* W = GetWorld())
        for (TActorIterator<AFBGate> It(W); It; ++It)
            if (BreachedGates.Contains(It->GateId)) It->SetShut(false, false);
}

void AFBAshgateWorld::OnRep_FireStates()
{
    if (!bFireStatesLoaded) LoadFireStates();
    ApplyDynamicWorldPieces();
}

bool AFBAshgateWorld::IsValidFirePhase(FName Phase)
{
    const FString P = Phase.ToString().ToLower();
    return P == TEXT("intact") || P == TEXT("burning") || P == TEXT("charred")
        || P == TEXT("rebuilt_plain") || P == TEXT("restored_guild");
}

FName AFBAshgateWorld::GetFireState(FName NodeId) const
{
    for (const FFBAshgateFireNodeState& S : FireNodeStates)
        if (S.NodeId == NodeId) return S.Phase;
    return FName(TEXT("intact"));
}

TArray<FName> AFBAshgateWorld::GetAllFireNodeIds() const
{
    TArray<FName> Out;
    FireNodeDefs.GetKeys(Out);
    Out.Sort(FNameLexicalLess());
    return Out;
}

bool AFBAshgateWorld::ActorMatchesFireState(const AActor* Actor, bool& OutHasFireTag) const
{
    OutHasFireTag = false;
    if (!Actor) return true;
    // Tag format: FBState:<node_id>:<phase1,phase2,...>
    // If an actor carries multiple FBState tags, all must be satisfied.
    for (const FName& Tag : Actor->Tags)
    {
        const FString S = Tag.ToString();
        if (!S.StartsWith(TEXT("FBState:"))) continue;
        OutHasFireTag = true;
        const FString Rest = S.Mid(8);
        FString NodeStr, PhaseListStr;
        if (!Rest.Split(TEXT(":"), &NodeStr, &PhaseListStr)) return false;
        const FString ActivePhase = GetFireState(FName(*NodeStr.TrimStartAndEnd().ToLower())).ToString().ToLower();
        TArray<FString> Allowed;
        PhaseListStr.ParseIntoArray(Allowed, TEXT(","), true);
        bool bMatched = false;
        for (const FString& P : Allowed)
        {
            if (P.TrimStartAndEnd().ToLower() == ActivePhase) { bMatched = true; break; }
        }
        if (!bMatched) return false;
    }
    return true;
}

bool AFBAshgateWorld::ActorMatchesHour(const AActor* Actor, FName Hour, bool& OutHasHourTag)
{
    OutHasHourTag = false;
    if (!Actor) return true;
    const FString Want = Hour.ToString().ToLower();
    for (const FName& Tag : Actor->Tags)
    {
        const FString S = Tag.ToString();
        if (!S.StartsWith(TEXT("FBHour:"))) continue;
        OutHasHourTag = true;
        TArray<FString> Parts;
        S.Mid(7).ParseIntoArray(Parts, TEXT(","), true);
        for (const FString& P : Parts)
            if (P.TrimStartAndEnd().ToLower() == Want) return true;
    }
    return !OutHasHourTag;
}

void AFBAshgateWorld::ApplyDynamicWorldPieces()
{
    UWorld* W = GetWorld();
    if (!W) return;
    static const FName NoColTag(TEXT("FBNoCol"));
    int32 Shown = 0, Hidden = 0, FireTagged = 0;
    for (TActorIterator<AActor> It(W); It; ++It)
    {
        if (Cast<AFBGate>(*It)) continue;
        bool bHasHourTag = false;
        bool bHasFireTag = false;
        const bool bHourOk = ActorMatchesHour(*It, ActiveHour, bHasHourTag);
        const bool bFireOk = ActorMatchesFireState(*It, bHasFireTag);
        if (!bHasHourTag && !bHasFireTag) continue;
        if (bHasFireTag) ++FireTagged;
        const bool bActive = bHourOk && bFireOk;
        const bool bNoCol = It->ActorHasTag(NoColTag);
        It->SetActorHiddenInGame(!bActive);
        It->SetActorEnableCollision(bActive && !bNoCol);
        if (APointLight* Pl = Cast<APointLight>(*It))
            if (Pl->GetLightComponent()) Pl->GetLightComponent()->SetVisibility(bActive);
        if (bActive) ++Shown; else ++Hidden;
    }
    // Persistent Player Marks: lanterns ignited by players stay lit across hour shifts!
    for (TActorIterator<APointLight> It(W); It; ++It)
    {
        if (LitLanternNames.Contains(It->GetFName()) && It->GetLightComponent())
            It->GetLightComponent()->SetVisibility(true);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_HOUR_PIECES hour=%s shown=%d hidden=%d fire_tagged=%d lit_marks=%d breached_marks=%d"),
        *ActiveHour.ToString(), Shown, Hidden, FireTagged, LitLanternNames.Num(), BreachedGates.Num());
}

void AFBAshgateWorld::ApplyHourPieces(FName Hour)
{
    ActiveHour = Hour;
    ApplyDynamicWorldPieces();
}

bool AFBAshgateWorld::SetFireState(FName NodeId, FName Phase, bool bPlayFx)
{
    if (!bFireStatesLoaded) LoadFireStates();
    const FName CleanNode(*NodeId.ToString().ToLower());
    const FName CleanPhase(*Phase.ToString().ToLower());
    if (CleanNode.IsNone() || !IsValidFirePhase(CleanPhase))
    {
        UE_LOG(LogFirebird, Warning, TEXT("FB_FIRESTATE invalid node='%s' or phase='%s'"),
            *NodeId.ToString(), *Phase.ToString());
        return false;
    }
    bool bUpdated = false;
    for (FFBAshgateFireNodeState& S : FireNodeStates)
    {
        if (S.NodeId == CleanNode)
        {
            S.Phase = CleanPhase;
            bUpdated = true;
            break;
        }
    }
    if (!bUpdated)
    {
        FFBAshgateFireNodeState Entry;
        Entry.NodeId = CleanNode;
        Entry.Phase = CleanPhase;
        FireNodeStates.Add(Entry);
    }

    ApplyDynamicWorldPieces();
    UE_LOG(LogFirebird, Display, TEXT("FB_FIRESTATE %s -> %s"), *CleanNode.ToString(), *CleanPhase.ToString());

    if (bPlayFx)
    {
        if (UWorld* W = GetWorld())
        {
            if (APlayerController* PC = W->GetFirstPlayerController())
            {
                if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                {
                    const FFBAshgateFireNodeDef* Def = FireNodeDefs.Find(CleanNode);
                    const FString Label = Def ? Def->Name : CleanNode.ToString();
                    Hud->Say(FString::Printf(TEXT("ASHGATE: %s — %s"), *Label.ToUpper(), *CleanPhase.ToString().ToUpper()), 3.2f, FBUI::Gold);
                }
            }
        }
    }
    if (HasAuthority()) ForceNetUpdate();
    return true;
}

bool AFBAshgateWorld::LoadFireStates(const FString& InPath)
{
    const FString Path = InPath.IsEmpty() ? DefaultFireStatesJsonPath() : InPath;
    FString Raw;
    if (!FFileHelper::LoadFileToString(Raw, *Path))
    {
        UE_LOG(LogFirebird, Warning, TEXT("AFBAshgateWorld: cannot open %s"), *Path);
        return false;
    }
    TSharedPtr<FJsonObject> Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) || !Root.IsValid())
        return false;

    FireNodeDefs.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Root->TryGetArrayField(TEXT("fire_nodes"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const TSharedPtr<FJsonObject>* O = nullptr;
            if (!V.IsValid() || !V->TryGetObject(O)) continue;
            FFBAshgateFireNodeDef N;
            N.Id = FName(*(*O)->GetStringField(TEXT("id")).ToLower());
            (*O)->TryGetStringField(TEXT("name"), N.Name);
            FString Tmp;
            if ((*O)->TryGetStringField(TEXT("district"), Tmp)) N.District = FName(*Tmp.ToLower());
            if ((*O)->TryGetStringField(TEXT("quarter"), Tmp)) N.Quarter = FName(*Tmp.ToLower());
            if ((*O)->TryGetStringField(TEXT("contract"), Tmp)) N.Contract = FName(*Tmp);
            if ((*O)->TryGetStringField(TEXT("story_cause"), Tmp)) N.StoryCause = FName(*Tmp.ToLower());
            if ((*O)->TryGetStringField(TEXT("culprit_faction"), Tmp)) N.CulpritFaction = FName(*Tmp.ToLower());
            if ((*O)->TryGetStringField(TEXT("framed_faction"), Tmp)) N.FramedFaction = FName(*Tmp.ToLower());
            (*O)->TryGetStringField(TEXT("extinguish_hook"), N.ExtinguishHook);
            FireNodeDefs.Add(N.Id, MoveTemp(N));
        }
    }

    bFireStatesLoaded = true;
    UE_LOG(LogFirebird, Display, TEXT("FB_ASHGATE loaded %d fire_nodes from %s"), FireNodeDefs.Num(), *Path);
    return true;
}

void AFBAshgateWorld::SetHour(FName NewHour, bool bPlayFx)
{
    if (!bLoaded) LoadGraph();
    ActiveHour = NewHour;

    // Drive the single True-Earth Sky Clock FIRST so lanterns & skylight bounce update,
    // then apply FBHour:/FBState: geometry pieces and persistent player marks.
    if (UWorld* W = GetWorld())
    {
        if (AFBRealmSkyActor* Sky = AFBRealmSkyActor::Get(W))
            Sky->SetDomeAndLocalHour(Sky->DomeId, HourNameToLocalSolar(NewHour));

        ApplyHourPieces(NewHour);

        // Re-evaluate hour-gated portals while honoring persistent BreachedGates marks
        const FFBAshgateSliceDef* S = SliceDefs.Find(ActiveSliceId);
        for (TActorIterator<AFBGate> It(W); It; ++It)
        {
            AFBGate* Gate = *It;
            if (BreachedGates.Contains(Gate->GateId)) { Gate->SetShut(false, false); continue; }
            const FFBAshgateGateDef* Def = GateDefs.Find(Gate->GateId);
            if (!Def)
            {
                if (Gate->bBreachable)
                {
                    const bool bDayOpen = (NewHour == FName(TEXT("dawn")) || NewHour == FName(TEXT("day")));
                    Gate->SetShut(!bDayOpen, bPlayFx);
                }
                continue;
            }
            if (Def->OpenHours.IsEmpty()) continue;
            const bool bSliceOk = !S || (S->Districts.Contains(Def->From) && S->Districts.Contains(Def->To));
            Gate->SetShut(!(bSliceOk && Def->OpenHours.Contains(NewHour)), bPlayFx);
        }
        if (bPlayFx)
        {
            if (APlayerController* PC = W->GetFirstPlayerController())
                if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                    Hud->Say(FString::Printf(TEXT("ASHGATE SKY CLOCK  •  %s"), *NewHour.ToString().ToUpper()), 2.8f, FBUI::Gold);
        }
    }
    if (HasAuthority()) ForceNetUpdate();
}

void AFBAshgateWorld::CycleHour(bool bPlayFx)
{
    static const FName Order[] = { FName(TEXT("dawn")), FName(TEXT("day")), FName(TEXT("dusk")), FName(TEXT("night")) };
    int32 Idx = 1; // default Day
    for (int32 i = 0; i < 4; ++i)
        if (ActiveHour == Order[i]) { Idx = i; break; }
    SetHour(Order[(Idx + 1) % 4], bPlayFx);
}

void AFBAshgateWorld::ToggleDayNight(bool bPlayFx)
{
    const bool bCurrentlyNight = ActiveHour == FName(TEXT("night")) || ActiveHour == FName(TEXT("fire"));
    SetHour(bCurrentlyNight ? FName(TEXT("day")) : FName(TEXT("night")), bPlayFx);
}

void AFBAshgateWorld::RecordBreachedGate(FName GateId)
{
    if (GateId.IsNone() || BreachedGates.Contains(GateId)) return;
    BreachedGates.Add(GateId);
    if (HasAuthority()) ForceNetUpdate();
}

void AFBAshgateWorld::RecordLitLantern(FName LanternActorName)
{
    if (LanternActorName.IsNone() || LitLanternNames.Contains(LanternActorName)) return;
    LitLanternNames.Add(LanternActorName);
    if (HasAuthority()) ForceNetUpdate();
}

void AFBAshgateWorld::ClearMatchMarks()
{
    BreachedGates.Reset();
    LitLanternNames.Reset();
    if (!ActiveSliceId.IsNone()) ApplySlice(ActiveSliceId, false);
    if (HasAuthority()) ForceNetUpdate();
}

bool AFBAshgateWorld::LoadGraph(const FString& InPath)
{
    const FString Path = InPath.IsEmpty() ? DefaultWorldJsonPath() : InPath;
    FString Raw;
    if (!FFileHelper::LoadFileToString(Raw, *Path))
    {
        UE_LOG(LogFirebird, Warning, TEXT("AFBAshgateWorld: cannot open %s"), *Path);
        return false;
    }
    TSharedPtr<FJsonObject> Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) || !Root.IsValid())
        return false;

    GateDefs.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Root->TryGetArrayField(TEXT("gates"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const TSharedPtr<FJsonObject>* O = nullptr;
            if (!V.IsValid() || !V->TryGetObject(O)) continue;
            FFBAshgateGateDef G;
            G.Id = FName(*(*O)->GetStringField(TEXT("id")));
            G.From = FName(*(*O)->GetStringField(TEXT("from")));
            G.To = FName(*(*O)->GetStringField(TEXT("to")));
            G.Stratum = static_cast<int32>((*O)->GetNumberField(TEXT("stratum")));
            (*O)->TryGetBoolField(TEXT("vertical"), G.bVertical);
            if (const TArray<TSharedPtr<FJsonValue>>* Hrs = nullptr; (*O)->TryGetArrayField(TEXT("open_hours"), Hrs))
                for (const auto& H : *Hrs) G.OpenHours.Add(FName(*H->AsString()));
            GateDefs.Add(G.Id, MoveTemp(G));
        }
    }

    SliceDefs.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Root->TryGetArrayField(TEXT("slices"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const TSharedPtr<FJsonObject>* O = nullptr;
            if (!V.IsValid() || !V->TryGetObject(O)) continue;
            FFBAshgateSliceDef S;
            S.Id = FName(*(*O)->GetStringField(TEXT("id")));
            S.Name = (*O)->GetStringField(TEXT("name"));
            S.Mode = FName(*(*O)->GetStringField(TEXT("mode")));
            S.Dome = FName(*(*O)->GetStringField(TEXT("dome")));
            S.Hour = FName(*(*O)->GetStringField(TEXT("hour")));
            if (const TArray<TSharedPtr<FJsonValue>>* Ds = nullptr; (*O)->TryGetArrayField(TEXT("districts"), Ds))
                for (const auto& D : *Ds) S.Districts.Add(FName(*D->AsString()));
            if (const TArray<TSharedPtr<FJsonValue>>* Ss = nullptr; (*O)->TryGetArrayField(TEXT("strata"), Ss))
                for (const auto& St : *Ss) S.Strata.Add(static_cast<int32>(St->AsNumber()));
            SliceDefs.Add(S.Id, MoveTemp(S));
        }
    }

    bLoaded = true;
    UE_LOG(LogFirebird, Display, TEXT("FB_ASHGATE loaded %d gates, %d slices from %s"), GateDefs.Num(), SliceDefs.Num(), *Path);
    return true;
}

double AFBAshgateWorld::HourNameToLocalSolar(FName Hour)
{
    return AFBRealmSkyActor::CanonicalHourToLocalSolar(Hour);
}

bool AFBAshgateWorld::ApplySlice(FName SliceId, bool bPlayFx)
{
    if (!bLoaded) LoadGraph();
    const FFBAshgateSliceDef* S = SliceDefs.Find(SliceId);
    if (!S)
    {
        UE_LOG(LogFirebird, Warning, TEXT("FB_ASHGATE unknown slice '%s'"), *SliceId.ToString());
        return false;
    }
    ActiveSliceId = SliceId;
    ApplyCustomSlice(S->Districts, S->Strata, S->Hour, S->Dome, bPlayFx);
    if (HasAuthority()) ForceNetUpdate();
    return true;
}

void AFBAshgateWorld::ApplyCustomSlice(const TArray<FName>& Districts, const TArray<int32>& Strata, FName Hour, FName DomeId, bool bPlayFx)
{
    UWorld* W = GetWorld();
    if (!W) return;

    ActiveHour = Hour;
    int32 Opened = 0, ShutCount = 0;
    for (TActorIterator<AFBGate> It(W); It; ++It)
    {
        AFBGate* Gate = *It;
        const FFBAshgateGateDef* Def = GateDefs.Find(Gate->GateId);
        const FName From = Def ? Def->From : Gate->FromDistrict;
        const FName To = Def ? Def->To : Gate->ToDistrict;
        const int32 Str = Def ? Def->Stratum : Gate->Stratum;
        const bool bVert = Def ? Def->bVertical : Gate->bVertical;

        const bool bBothIn = Districts.Contains(From) && Districts.Contains(To);
        const bool bStratumOk = Strata.Contains(Str) || (bVert && Strata.Num() > 1);
        const bool bHourOk = !Def || Def->OpenHours.IsEmpty() || Def->OpenHours.Contains(Hour);
        const bool bOpen = BreachedGates.Contains(Gate->GateId) || (bBothIn && bStratumOk && bHourOk);

        Gate->SetShut(!bOpen, bPlayFx);
        if (bOpen) ++Opened;
        else ++ShutCount;
    }

    if (AFBRealmSkyActor* Sky = AFBRealmSkyActor::Get(W))
    {
        Sky->SetDomeAndLocalHour(DomeId, HourNameToLocalSolar(Hour));
    }

    ApplyHourPieces(Hour);

    UE_LOG(LogFirebird, Display, TEXT("FB_ASHGATE slice=%s hour=%s dome=%s gates_open=%d gates_shut=%d"),
        *ActiveSliceId.ToString(), *Hour.ToString(), *DomeId.ToString(), Opened, ShutCount);
}

bool AFBAshgateWorld::SetNamedGate(FName GateId, bool bShut)
{
    UWorld* W = GetWorld();
    if (!W) return false;
    bool bFound = false;
    for (TActorIterator<AFBGate> It(W); It; ++It)
    {
        if (It->GateId == GateId)
        {
            It->SetShut(bShut, true);
            bFound = true;
            UE_LOG(LogFirebird, Display, TEXT("FB_GATE %s -> %s"), *GateId.ToString(), bShut ? TEXT("SHUT") : TEXT("OPEN"));
        }
    }
    return bFound;
}
