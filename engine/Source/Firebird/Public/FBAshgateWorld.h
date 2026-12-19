#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBAshgateWorld.generated.h"

struct FFBAshgateGateDef
{
    FName Id;
    FName From;
    FName To;
    int32 Stratum = 0;
    bool bVertical = false;
    TArray<FName> OpenHours;
};

struct FFBAshgateSliceDef
{
    FName Id;
    FString Name;
    FName Mode;
    FName Dome = FName(TEXT("realm"));
    FName Hour = FName(TEXT("day"));
    TArray<FName> Districts;
    TArray<int32> Strata;
};

struct FFBAshgateFireNodeDef
{
    FName Id;
    FString Name;
    FName District;
    FName Quarter;
    FName Contract;
    FName StoryCause;
    FName CulpritFaction;
    FName FramedFaction;
    FString ExtinguishHook;
};

USTRUCT()
struct FFBAshgateFireNodeState
{
    GENERATED_BODY()

    UPROPERTY()
    FName NodeId = NAME_None;

    UPROPERTY()
    FName Phase = FName(TEXT("intact"));
};

// Runtime 3D Seam Solver & Slice Controller for Ashgate (docs/WORLD_PLAN.md Step 2).
// Loads canonical Content/Firebird/Data/Ashgate/ashgate-world.json, replicates ActiveSliceId
// across LAN, opens/shuts named AFBGate actors, and synchronizes AFBRealmSkyActor.
UCLASS()
class FIREBIRD_API AFBAshgateWorld : public AActor
{
    GENERATED_BODY()
public:
    AFBAshgateWorld();

    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static AFBAshgateWorld* Get(UWorld* World);
    static FString DefaultWorldJsonPath();
    static FString DefaultFireStatesJsonPath();

    bool LoadGraph(const FString& Path = FString());
    bool LoadFireStates(const FString& Path = FString());
    bool ApplySlice(FName SliceId, bool bPlayFx = true);
    void ApplyCustomSlice(const TArray<FName>& Districts, const TArray<int32>& Strata, FName Hour, FName DomeId = FName(TEXT("realm")), bool bPlayFx = true);
    bool SetNamedGate(FName GateId, bool bShut);

    // Step 3: Runtime FBHour:<hours> prop & route socket solver + persistent player marks (FFBMatchMarks)
    void SetHour(FName NewHour, bool bPlayFx = true);
    void CycleHour(bool bPlayFx = true);
    void ToggleDayNight(bool bPlayFx = true);
    void ApplyHourPieces(FName Hour);
    void RecordBreachedGate(FName GateId);
    void RecordLitLantern(FName LanternActorName);
    void ClearMatchMarks();
    bool IsGateBreached(FName GateId) const { return BreachedGates.Contains(GateId); }

    // Node 6 Primitive: Runtime FBState:<node_id>:<phase> Fire & Rebuilding state engine (replicated over LAN)
    // Phases: intact | burning | charred | rebuilt_plain | restored_guild
    bool SetFireState(FName NodeId, FName Phase, bool bPlayFx = true);
    FName GetFireState(FName NodeId) const;
    const FFBAshgateFireNodeDef* GetFireNodeDef(FName NodeId) const { return FireNodeDefs.Find(NodeId); }
    TArray<FName> GetAllFireNodeIds() const;
    void ApplyDynamicWorldPieces();
    static bool IsValidFirePhase(FName Phase);

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Slice, Category = "Firebird|World")
    FName ActiveSliceId = NAME_None;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Hour, Category = "Firebird|World")
    FName ActiveHour = FName(TEXT("day"));

    UPROPERTY(VisibleAnywhere, ReplicatedUsing = OnRep_Marks, Category = "Firebird|World")
    TArray<FName> BreachedGates;

    UPROPERTY(VisibleAnywhere, ReplicatedUsing = OnRep_Marks, Category = "Firebird|World")
    TArray<FName> LitLanternNames;

    UPROPERTY(VisibleAnywhere, ReplicatedUsing = OnRep_FireStates, Category = "Firebird|World")
    TArray<FFBAshgateFireNodeState> FireNodeStates;

private:
    UFUNCTION()
    void OnRep_Slice();

    UFUNCTION()
    void OnRep_Hour();

    UFUNCTION()
    void OnRep_Marks();

    UFUNCTION()
    void OnRep_FireStates();

    static double HourNameToLocalSolar(FName Hour);
    static bool ActorMatchesHour(const AActor* Actor, FName Hour, bool& OutHasHourTag);
    bool ActorMatchesFireState(const AActor* Actor, bool& OutHasFireTag) const;

    bool bLoaded = false;
    bool bFireStatesLoaded = false;
    TMap<FName, FFBAshgateGateDef> GateDefs;
    TMap<FName, FFBAshgateSliceDef> SliceDefs;
    TMap<FName, FFBAshgateFireNodeDef> FireNodeDefs;
};
