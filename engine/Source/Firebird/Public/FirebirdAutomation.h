#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FirebirdAutomation.generated.h"

class AFirebirdCharacter;
class AHollow;

// Everything behind -FBAuto: a scripted run through the feel range that drives
// the Firebird through the same FFirebirdInput a player fills, measures each
// move (did the coyote jump land? did the dash clear the gap? did the release
// heal?), takes key shots, optionally dumps every frame for a video, writes a
// JSON summary and quits.
//   -FBAuto -FBScenario=feel|nodash -FBOut="<dir>" [-FBFrames]
// Run with -BENCHMARK -FPS=30 so every frame is exactly 1/30 s (video-true).
// Gameplay classes never read the command line; this subsystem owns it.
UCLASS()
class FIREBIRD_API UFirebirdAutomation : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& InWorld) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override;
    virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
    virtual bool IsTickable() const override { return bActive; }

private:
    void Shot(const FString& Name);
    void Proof(const FString& Key, bool bOk, const FString& Detail);
    void Next(int32 To);
    void AimAt(AFirebirdCharacter* P, const FVector& Target);
    float SelfSeen = 0.f, SelfStuck = 0.f, SelfLogT = 0.f, SelfFirstSight = -1.f, SelfLiveAt = -1.f;   // -FBSelf duel numbers
    void Finish();
    AHollow* HollowAt(int32 Index) const;

    bool bActive = false;
    bool bFrames = false;
    FString Scenario = TEXT("feel");
    FString OutDir;
    int32 Stage = 0;
    float StageT = 0.f;
    bool bEmptying = true;      // the gun test: firing the cylinder empty
    int32 LoadShots = 0;
    float TotalT = 0.f;
    static int32 Frame;
    static TArray<FString> VideoKeys;
    int32 HurtsAtWindup = 0;
    float HealthBeforeRelease = 0.f;
    float DodgeWatchT = -1.f;
    int32 Hurts = 0;
    float LastHealth = 100.f;
    float FinishT = -1.f;
    bool bShotTaken = false;
    bool bDashedB = false;
    // co-op scenario (-FBScenario=coop -FBPlayers=N): each process plays its own Firebird
    void TickCoop(AFirebirdCharacter* P, float DeltaSeconds);
    void TickMotion(AFirebirdCharacter* P, float DeltaSeconds);
    UPROPERTY() AFirebirdCharacter* MotionModel = nullptr;
    FVector MotionFoot = FVector::ZeroVector;
    FVector MotionHand = FVector::ZeroVector;
    void TickController(AFirebirdCharacter* P);
    void TickFriends(AFirebirdCharacter* P);
    void TickFrontend(AFirebirdCharacter* P);   // -FBScenario=frontend: the title menu and the pause menu
    void TickGun(AFirebirdCharacter* P, float DeltaSeconds);   // -FBScenario=gun: the sidearm's poses, for a person to judge
    void TickCarry(AFirebirdCharacter* P, class AFBHall* Hall);   // -FBCarry: hall bots fight with every gun in turn
    void ProveCarry(AFirebirdCharacter* P);
    void TickArms(AFirebirdCharacter* P, float DeltaSeconds);  // -FBScenario=arms: every weapon in the table (FirebirdAutomationArms.cpp)
    void TickBody(AFirebirdCharacter* P, float DeltaSeconds);  // -FBScenario=body: the body gym, every joint measured as men fall (FirebirdAutomationBody.cpp)
    void TickTown(AFirebirdCharacter* P, float DeltaSeconds);  // -FBScenario=town: pictures and safe places (FirebirdAutomationTown.cpp)
    void TickAshgate(AFirebirdCharacter* P, float DeltaSeconds); // -FBScenario=ashgate: live Day<->Night, breachable gates, marks & vents (FirebirdAutomationAshgate.cpp)
    void TickContract(AFirebirdCharacter* P, float DeltaSeconds); // -FBScenario=contract: Dispatch Board & Canton Hostage Rescue (FirebirdAutomationContract.cpp)
    void TickStoryParity(AFirebirdCharacter* P); // -FBScenario=story_parity: packaged runtime check for JSON contracts, levels, 8/8 portraits & radio voices
    void TickUnderworld(AFirebirdCharacter* P, float DeltaSeconds); // -FBScenario=underworld: Rolling Bridge Convoys, Timed Syndicate Offers & [U] Ledger
    void TickKinds(AFirebirdCharacter* P, float DeltaSeconds); // -FBScenario=kinds: Hound and Bellkeeper answered (FirebirdAutomationKinds.cpp)
    void TickMarket(AFirebirdCharacter* P, float Dt);
    void TickBookseller(AFirebirdCharacter* P);
    int32 BeforeDelivery = 0;
    void TickQuay(AFirebirdCharacter* P, class AFBHall* Hall);
    void TickFinishes(AFirebirdCharacter* P);
    TWeakObjectPtr<class AFBHound> MarketHound;
    FName NearForeleg;
    bool bPaving = false, bCharged = false;
    void TickBrains(AFirebirdCharacter* P, float DeltaSeconds); // -FBScenario=brains: the bad guys' bodies, hit zones and wits (FirebirdAutomationBrains.cpp)
    // -FBScenario=train on L_TrainingYard: run the Drill Yard over a grid of jump and dash timings and keep the
    // fastest (FirebirdAutomationTrain.cpp, docs/TRAINING_COURSE.md)
    void TickTrain(AFirebirdCharacter* P, float DeltaSeconds);
    struct FTrainRun { int32 Try = 0; float Lead = 0.f, DashDelay = 0.f; float JumpedAt = -1.f; int32 Dashes = 0; bool bLedge = false, bDitch = false, bGap = false;
        float RunT = 0.f, WaitT = 0.f, LongT = 0.f, FireT = 0.f; bool bWaiting = true; };
    FTrainRun Tr;
    TArray<FString> TrainRows;
    float TrainBest = -1.f;
    float FrontT = 0.f;
    float FrontValue = 0.f;
    int32 HoverRow = 0, HoverAsked = -1, HoverBad = 0, HoverFirst = 0, HoverWait = 0;   // the mouse-over-rows check
    int32 MouseFrames = 0;
    double MaxTurnError = 0.0;
    FKey FrontKey;
    int32 FrontKeyFrames = 0;
    bool bControllerCaseStarted = false;
    FVector ControllerStart = FVector::ZeroVector;
    int32 WantPlayers = 1;
    int32 MaxHollowsSeen = 0;
    bool bSawBoundMark = false;
    int32 MaxTeammatesSeen = 0;
    float TeammateTravel = 0.f;
    float TeammateArtMotion = 0.f;
    TMap<TWeakObjectPtr<AFirebirdCharacter>, FVector> TeammateFeet;
    FVector LastTeammatePos = FVector::ZeroVector;
    bool bTeammatePosSet = false;
    float StrafeT = 0.f;
    float StrafeDirX = 1.f;
    int32 DownsSeen = 0;
    bool bWasDead = false;
    bool bFightShot = false;
    bool bSawFan = false;
    bool bSawPulse = false;
    bool bSawGold = false;
    int32 PickedWave = 0;
    bool bShotBell = false;
    TArray<FString> Proofs;
    TArray<FString> Shots;
    bool bAllOk = true;
};
