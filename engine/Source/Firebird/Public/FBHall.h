#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBContract.h"
#include "FBTogether.h"
#include "FBParty.h"
#include "FBRivetPolicy.h"
#include "FBHall.generated.h"

class AFirebirdCharacter;
class AHollow;
class AForgeTitan;

// One leg of the town mission: who holds it, how far to push, and where you come back if you fall.
struct FFBStop
{
    const TCHAR* Goal;          // what the player is told to do
    FVector At;                 // the marker; the leg is done once the way is clear and someone is this far east
    int32 Foes;
    int32 Level;                // 1 to 3: which enemies, and how sharp they are
    FVector Back;               // where the fallen return during this leg
    TArray<FVector> Sites;
    const TCHAR* Radio;         // one short line as the leg begins, never in the middle of a fight
};

// One part of the town, walled off as its own level (tools/editor/build_town.py, "closed").
struct FFBPlace
{
    const TCHAR* Map;
    FBox2D Edge;                // nobody can leave this
    TArray<FVector> Sites;      // enemies
    TArray<FVector> Boss;       // the Titan
    TArray<FVector2D> Guns;     // empty: the square's own
};

// Only the host advances the round. Late arrivals get the same objective and results.
UCLASS()
class FIREBIRD_API AFBHall : public AActor
{
    GENERATED_BODY()
public:
    AFBHall();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static AFBHall* Get(UWorld* World);
    // The golden town (L_Town, L_TownFire, L_TownAsh) is far bigger than the hall, so it has its own places.
    static bool IsTown(const UWorld* World);
    static const FFBPlace& TownPlace(const UWorld* World);
    static constexpr int32 DuelGoal = 3;
    UPROPERTY(Replicated) bool bMission = false;
    UPROPERTY(Replicated) bool bHorde = false;
    UPROPERTY(Replicated) bool bArena = false;
    UPROPERTY(Replicated) bool bGiants = false;
    UPROPERTY(Replicated) int32 Charge = 0;
    static constexpr int32 HordeWaves = 5;
    // Duel tags to win come from FFBDuelRules (set on the server, replicated for the HUD).
    UPROPERTY(Replicated) int32 DuelTagGoal = DuelGoal;
    int32 TagGoal() const { return bArena ? 8 : DuelTagGoal; }
    static const TArray<FFBStop>& Stops();          // the town mission, from the gate road to the burning palace
    UPROPERTY(Replicated) bool bMarch = false;
    UPROPERTY(Replicated) bool bLaneSafe = false;
    UPROPERTY(Replicated) bool bContract = false;
    UPROPERTY(Replicated) bool bPatrol = false;
    UPROPERTY(Replicated) int32 DeckOffer = 0; // inviting player number, 1-based
    UPROPERTY(Replicated) bool bDeckDuel = false;
    UPROPERTY(Replicated) uint32 DeckSerial = 0;
    bool OnSkylark() const;
    void DeckAction(AFirebirdCharacter* Player, uint8 Action, uint32 Serial);
    UPROPERTY(Replicated) int32 ContractIndex = 0;
    UPROPERTY(ReplicatedUsing = ShowStep) int32 Step = 0;
    UPROPERTY(ReplicatedUsing = SyncQuay) float QuayRelease = -1.f;
    UFUNCTION() void SyncQuay();
    bool TripQuay(AActor* Pin);
    bool QuayAvailable() const { return !QuayParts.IsEmpty(); }
    bool bQuayDown = false;
    UFUNCTION() void ShowStep();        // every place you take back lights up again (LILA_ALIGNMENT.md, Resonance)
    const FFBStop& Stop() const { return Stops()[FMath::Clamp(Step, 0, Stops().Num() - 1)]; }
    const FFBContractDef& Contract() const;
    const FFBContractStage& ContractStage() const;
    FVector LegStart(int32 Seat) const { return Stop().Back + FVector(0, (Seat - 1.5f) * 110.f, 0); }
    FVector BackFor(int32 Seat) const { return Seat >= 0 && Seat < 4 && !Backs[Seat].IsZero() ? Backs[Seat] : LegStart(Seat); }
    // where a fallen player returns: FBRespawn.cpp
    UFUNCTION(NetMulticast, Reliable) void Multi_Back(AFirebirdCharacter* Who, FVector_NetQuantize At, float Yaw);
    FVector Beacon() const { if (bContract) return ContractStage().At; if (bMarch) return Stop().At; return FVector(Wave == 1 ? 1000 : Wave == 2 ? -1000 : 0,0,8); }
    bool Competitive() const { return bRush || bDuel; }
    // Together, a fallen player stays down until a friend lifts them or the wait runs out (FBRespawn.cpp)
    static constexpr float BleedOut = 10.f;
    static constexpr float LiftTime = 2.5f;
    static constexpr float LiftReach = 220.f;
    UPROPERTY(Replicated) int32 HeldSeats = 0;      // one bit per seat: stay down, a friend can still lift you
    UPROPERTY(Replicated) int32 LiftedSeats = 0;    // one bit per seat: you get up where you fell, keeping what you carry
    UPROPERTY(Replicated) int32 Lights = 0;         // Zombies: comebacks the team has left; none left and one more fall is the end
    UPROPERTY(Replicated) uint32 LiftPack = 0;      // 4x uint8 (0..255): teammate revive progress per seat
    UPROPERTY(Replicated) uint32 BleedPack = 0;     // 4x uint8 (0..255): bleed-out time remaining per seat
    bool Liftable() const { return !Competitive() && !bWaiting && Winner < 0; }
    bool Holding(int32 Seat) const { return Seat >= 0 && Seat < 31 && (HeldSeats >> Seat & 1); }
    bool Lifted(int32 Seat) const { return Seat >= 0 && Seat < 31 && (LiftedSeats >> Seat & 1); }
    float LiftProgress(int32 Seat) const { return Seat >= 0 && Seat < 4 ? float((LiftPack >> (Seat * 8)) & 0xFFu) / 255.f : 0.f; }
    float BleedRemaining(int32 Seat) const { return Seat >= 0 && Seat < 4 ? float((BleedPack >> (Seat * 8)) & 0xFFu) / 255.f : 0.f; }
    UPROPERTY(Replicated) FFBTogether Together;
    UPROPERTY(Replicated) FFBParty Party;
    void PartyPress(int32 Seat, int32 Serial, int32 Button, int32 Beat);
    bool Defense() const { return Together.Room == EFBGame::Defense; }
    bool DuelLive() const { return bDuel && (!Together.Versus() || Together.Game == EFBGame::Flags) && !bWaiting && !Countdown && Winner < 0 && Wave > 0; }
    UPROPERTY(Replicated) bool bDuel = false;
    static constexpr int32 Goal = 10;
    static constexpr int32 Waves = 3;
    void Credit(AFirebirdCharacter* Player);
    bool OffersBlessing() const { return !Competitive() && Wave > 0 && Wave <= 3 && Countdown > 0 && !bWaiting && Winner < 0; }

    UPROPERTY(Replicated) bool bRush = false;
    int32 RivalSkill = 0;
    int32 RivetSeats[2] = {FBRivet::None, FBRivet::None};
    FBRivet::Mind RivetMinds[2];
    FString RivetTags;
    bool IsRivet() const { return RivetSeats[1] != FBRivet::None; }
    UPROPERTY() AFirebirdCharacter* Rival = nullptr;
    UPROPERTY() TArray<TObjectPtr<AFirebirdCharacter>> ExtraRivals;
    UPROPERTY(Replicated) bool bWaiting = true;
    UPROPERTY(Replicated) int32 Countdown = 0;
    UPROPERTY(Replicated) int32 Wave = 0;
    UPROPERTY(Replicated) int32 Left = 0;
    UPROPERTY(Replicated) int32 Winner = -1; // 0 for team, otherwise player number
    UPROPERTY(Replicated) AForgeTitan* Titan = nullptr;
    UPROPERTY(Replicated) bool bFinale = false;
    UPROPERTY(Replicated) int32 ReleasedBy = 0;
    UFUNCTION(NetMulticast, Unreliable) void Multi_Flare(FVector_NetQuantize At, bool bVictory);

    // One duelist's head, shared by the computer rival and the self-play test bot (-FBSelf): when it
    // cannot see the other, it walks the walkable ground round walls and up stairs to them; when it
    // can, it faces them, strafes and fires. Sets Me->Input and returns the point to look at.
    struct FDuelMind { float Side = 0.f, Seen = 0.f, Stuck = 0.f, Since = 0.f; FVector Was = FVector::ZeroVector; };
    static FVector SteerDuelist(AFirebirdCharacter* Me, AFirebirdCharacter* Foe, float Dt, int32 Skill, FDuelMind& Mind, bool& bSees);

private:
    struct FQuayPart
    {
        TWeakObjectPtr<AActor> Actor;
        FTransform Rest;
        bool West;
    };
    TArray<FQuayPart> QuayParts;
    TArray<TWeakObjectPtr<AActor>> QuayPins, QuayLights;
    FVector WestPivot = FVector::ZeroVector, EastPivot = FVector::ZeroVector;
    FTimerHandle QuayTimer;
    void InitQuay();
    void MoveQuay();
    TWeakObjectPtr<AFirebirdCharacter> DeckHost, DeckGuest;
    float DeckRemaining = 0.f;
    void ReturnToPatrol();
    struct FFallen { float For = 0.f, Lift = 0.f, ClearIn = 0.f; bool bSent = false, bHeld = false; FVector DiedAt = FVector::ZeroVector, To = FVector::ZeroVector; };
    struct FUsed { TWeakObjectPtr<AFirebirdCharacter> Who; FVector At; double When; };
    TMap<TWeakObjectPtr<AFirebirdCharacter>, FFallen> Fallen;
    TArray<FUsed> Used;
    FVector Backs[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
    float DieIn = 8.f;
    int32 DieTurn = 0;
    void TickFallen(float Dt, const TArray<AFirebirdCharacter*>& Players);
    bool PickBack(AFirebirdCharacter* Who, const TArray<AFirebirdCharacter*>& Players, FVector& OutAt, float& OutYaw);
    void ForgetBacks();
    void DriveRival(float Dt);
    void DriveOneBot(AFirebirdCharacter*& Slot, int32 BotSeat, FDuelMind& Mind, float Dt);
    FDuelMind RivalMind;
    FDuelMind ExtraMinds[2];
    TWeakObjectPtr<AHollow> Focus;
    float React = 0.f;
    float Sidestep = 0.f;
    void ResetField();
    int32 FriendTurn = 0;
    int32 NextLeg = 1;
    void TickFriends(float Dt, const TArray<AFirebirdCharacter*>& Players);
    void TickBase(float Dt, const TArray<AFirebirdCharacter*>& Players);
    void TickMarch(float Dt, const TArray<AFirebirdCharacter*>& Players);
    void TickContract(float Dt, const TArray<AFirebirdCharacter*>& Players);
    bool SpawnOnMarch(const TArray<AFirebirdCharacter*>& Players);
    float LostFor = 0.f;
    void EndRound(int32 Result);
    bool SpawnHollow(const TArray<AFirebirdCharacter*>& Players);
    TArray<TWeakObjectPtr<AHollow>> Enemies;
    int32 Pending = 0, SpawnIndex = 0;
    float HoldTime = 0.f, FlareIn = 0.f;
    float Delay = 0.f, SpawnDelay = 0.f;
};
