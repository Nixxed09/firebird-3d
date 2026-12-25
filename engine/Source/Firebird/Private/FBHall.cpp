#include "FBHall.h"
#include "FBLevelRegistry.h"
#include "FBMarketBell.h"
#include "FBRivet.h"
#include "FBDeckRules.h"
#include "FBWorldDrama.h"
#include "FBAshgateWorld.h"
#include "Firebird.h"
#include "FirebirdSession.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "FBRoster.h"
#include "FBGiant.h"
#include "ForgeTitan.h"
#include "EmberProjectile.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "AIController.h"
#include "FBTactics.h"
#include "FBHeroes.h"
#include "FBDuelRules.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/CharacterMovementComponent.h"

// Twin Yards kickoff: start at the open porch near mid on your side (tagged FBBack), not the far
// back alley, which faced a rock wall and a dark stairwell (screen-duel-3, turns 1-16).
// Falls back to the old far start on a map built without porches.
// FB_RIVAL_HUMANAIM=1 gives the duel rival a reaction time by skill, aim that settles over about a
// second and a human turn rate. Off by default: in bot panels it made the rival harder, not fairer
// (docs/experiments/rival-humanaim.md), so it waits for a family test before it changes play.
static bool FBRivalHumanAim()
{
    static const bool bOn = FPlatformMisc::GetEnvironmentVariable(TEXT("FB_RIVAL_HUMANAIM")) == TEXT("1");
    return bOn;
}

static FVector FBTwinKickoff(UWorld* W, const FVector& Far)
{
    // The porch on this side: the FBBack whose X and Y signs match the far start, nearest to it.
    // Any porch distance works (tools/experiment.py moves them to test pace).
    const AActor* Best = nullptr;
    float BestD = BIG_NUMBER;
    if (W)
        for (TActorIterator<AActor> It(W); It; ++It)
        {
            const FVector L = It->GetActorLocation();
            if (!It->ActorHasTag(TEXT("FBBack")) || FMath::Sign(L.X) != FMath::Sign(Far.X) || FMath::Sign(L.Y) != FMath::Sign(Far.Y)) continue;
            const float D = FVector::Dist2D(L, Far);
            if (D < BestD) { BestD = D; Best = *It; }
        }
    if (!Best) return Far;
    FVector At(Best->GetActorLocation().X, Best->GetActorLocation().Y, Far.Z);
    return At;  // the rival spawns with AdjustIfPossibleButAlwaysSpawn
}

AFBHall::AFBHall()
{
    bReplicates = bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = .1f;
    SetNetUpdateFrequency(10.f);
}

AFBHall* AFBHall::Get(UWorld* World)
{
    if (World) for (TActorIterator<AFBHall> It(World); It; ++It) return *It;
    return nullptr;
}

bool AFBHall::IsTown(const UWorld* World) { return World && (World->GetMapName().Contains(TEXT("L_Town")) || World->GetMapName().Contains(TEXT("L_Barcelona")) || FBLevelRegistry::IsTownMap(World->GetMapName())); }

void AFBHall::BeginPlay()
{
    Super::BeginPlay();
    InitQuay();
    if (!HasAuthority()) { SetActorTickEnabled(false); ShowStep(); return; }
    if (const auto* S = UFirebirdSession::Get(this))
    {
        bRush = S->Activity == EFirebirdActivity::Rush;
        bMission = S->Activity == EFirebirdActivity::Furnace;
        bHorde = S->Activity == EFirebirdActivity::Horde;
        bMarch = S->Activity == EFirebirdActivity::March;
        bContract = S->Activity == EFirebirdActivity::Contract;
        bPatrol = S->Activity == EFirebirdActivity::Patrol;
        ContractIndex = FBContracts::ClampIndex(S->ContractIndex);
        bArena = S->Activity == EFirebirdActivity::Arena;
        bGiants = S->Activity == EFirebirdActivity::Giants;
        Together.Room = FBTogether::GameFor(S->Activity);
        if (Together.Room == EFBGame::Party)
        {
            Party.Format = FMath::Clamp(S->PartyFormat,0,int32(FBParty::Formats)-1);
            Party.CustomOrder = S->PartyOrder;
        }
        if (Defense()) Together.Game = Together.Room;
        bDuel = Together.Versus() || bArena || S->Activity == EFirebirdActivity::Duel;
        DuelTagGoal = FFBDuelRules::Get().Tags;
        if (Competitive() && GetNetMode() == NM_Standalone) RivalSkill = S->RivalSkill;
        if (RivalSkill && bDuel && !bArena && GetWorld()->GetMapName().EndsWith(TEXT("L_TownTwinDay")) && S->RivetOpponent >= 0)
        {
            RivetSeats[0] = S->RivetWatch;
            RivetSeats[1] = S->RivetOpponent;
            UE_LOG(LogFirebird, Display, TEXT("RIVET_START map=L_TownTwinDay left=%s right=%s skill=%d goal=%d"),
                FBRivet::Name(RivetSeats[0]), FBRivet::Name(RivetSeats[1]), RivalSkill, TagGoal());
        }
    }
    if (bMarch && GetWorld()->GetMapName().Contains(TEXT("L_TownRoad")))
    {
        GetWorld()->SpawnActor<AFBMarketBell>(FVector(-10530, 294, 377), FRotator::ZeroRotator);
        if (GetNetMode() == NM_Standalone && FParse::Param(FCommandLine::Get(), TEXT("FBBookseller")))
        {
            Step = 1;
            Pending = Left = 1;
            SpawnDelay = 1.2f;
        }
    }
    ShowStep();
}

// Offline Spark Rush uses a regular Firebird pawn. It has to see a Hollow,
// turn, move, reload, respawn and earn every point through the usual hit path.
FVector AFBHall::SteerDuelist(AFirebirdCharacter* Me, AFirebirdCharacter* Foe, float Dt, int32 Skill, FDuelMind& M, bool& bSees)
{
    auto& I = Me->Input;
    I = FFirebirdInput();
    UWorld* W = Me->GetWorld();
    const FVector Eye = Me->GetPawnViewLocation(), Them = Foe->GetPawnViewLocation();
    FCollisionQueryParams Q(SCENE_QUERY_STAT(FBDuelSight), false, Me);
    Q.AddIgnoredActor(Foe);
    FHitResult Hit;
    bSees = !W->LineTraceSingleByChannel(Hit, Eye, Them, ECC_Visibility, Q);
    M.Side += Dt;
    M.Since += Dt;
    const float Distance = Me->GetDistanceTo(Foe);
    // aim where the rival's controller aims: the middle of the body (not the head, which would double every hit)
    FVector Look = Foe->GetActorLocation();
    if (bSees)
    {
        I.Move.Y = Distance > 900 ? .85f : Distance < 360 ? -.5f : 0.f;
        // Up close a duelist who stands still and silent reads as broken (agent duels, 2026-12-20):
        // the nearer the foe, the quicker the first shot and the harder the sidestep. The pause
        // between bursts stays, so the rhythm can still be read and dodged.
        const float Near = 1.f - FMath::Clamp((Distance - 300.f) / 900.f, 0.f, 1.f);
        // A smooth sway is easy to track (screen-duel-2: the player hit 75% while the rival swayed).
        // From skill 2 up, close in, the rival runs a full sidestep and flips at uneven moments:
        // two out-of-step waves decide the side, so the next flip can't be timed.
        const float Sway = FMath::Sin(M.Side * 2.f) * FMath::Max(.12f + .15f * Skill, .55f * Near);
        const float Side = FMath::Sin(M.Side * 1.7f) + .8f * FMath::Sin(M.Side * 4.3f + 1.f);
        I.Move.X = Skill >= 2 && Near > .4f ? (Side >= 0.f ? 1.f : -1.f) * FMath::Lerp(.6f, 1.f, Near) : Sway;
        I.bDash = Skill == 4 && FMath::Fmod(M.Side, 3.f) < Dt;
        M.Seen += Dt;
        I.bAimHeld = Skill >= 3;
        // Reaction before the first shot, from shooter research (docs/SHOOTER_RESEARCH.md #2):
        // easy 0.5-0.7 s, medium 0.3-0.4 s, hard 0.22-0.28 s and never under 0.2 s.
        static const float Reaction[] = { .65f, .45f, .35f, .25f };
        const float OldFirst = 1.65f - .35f * Skill;   // before 2026-12-20: easy rivals waited ~1 s
        const float Answer = FBRivalHumanAim() ? Reaction[FMath::Clamp(Skill, 1, 4) - 1]
            : Skill <= 2 ? FMath::Max(.45f, OldFirst * (1.f - .5f * Near)) : OldFirst;
        I.bFireHeld = M.Seen > Answer && FMath::Fmod(M.Seen, 2.5f) < .48f + .51f * Skill;
        I.bFist = Distance < 160;
    }
    else
    {
        M.Seen = 0.f;
        // walk the ground the enemies use: round walls, up stairs, down to the tracks
        bool bWay = false;
        if (UFBTactics* T = UFBTactics::Get(Me))
        {
            T->Reach(Me->GetActorLocation());
            T->Reach(Foe->GetActorLocation());
            TArray<FVector> Way;
            if (T->Route(Me->GetActorLocation(), Foe->GetActorLocation(), Way))
                for (int32 k = 1; k < Way.Num() && !bWay; ++k)
                    if (FVector::Dist2D(Way[k], Me->GetActorLocation()) > 90.f) { Look = Way[k] + FVector(0, 0, 150); bWay = true; }
        }
        I.Move.Y = 1.f;
        if (!bWay) Look = FVector(Them.X, Them.Y, Eye.Z);
        // stuck against something: hop, and after a while try a sidestep
        if (M.Since > .6f)
        {
            const bool bStill = FVector::Dist2D(Me->GetActorLocation(), M.Was) < 40.f;
            M.Stuck = bStill ? M.Stuck + M.Since : 0.f;
            M.Was = Me->GetActorLocation();
            M.Since = 0.f;
            if (bStill) I.bJump = true;
        }
        if (M.Stuck > 1.5f) I.Move.X = FMath::Sin(M.Side * .7f) > 0 ? 1.f : -1.f;
    }
    if (!Me->Sparks) I.Move.Y = 1;
    return Look;
}

static FVector FBPickRivalSpawn(UWorld* W, bool bDuelMode)
{
    TArray<FVector> Existing;
    if (W)
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
            Existing.Add(It->GetActorLocation());

    TArray<FVector> Candidates;
    if (W)
    {
        for (TActorIterator<APlayerStart> It(W); It; ++It) Candidates.Add(It->GetActorLocation());
        if (AFBHall::IsTown(W) && Candidates.Num() < 4)
            for (const FVector& S : AFBHall::TownPlace(W).Sites) Candidates.Add(S);
    }
    if (!Candidates.IsEmpty())
    {
        FVector BestAt = Candidates[0];
        float BestDist = -1.f;
        for (const FVector& C : Candidates)
        {
            float Near = BIG_NUMBER;
            for (const FVector& E : Existing) Near = FMath::Min(Near, (float)FVector::Dist(C, E));
            if (Existing.IsEmpty()) Near = 1000.f;
            if (Near > BestDist) { BestDist = Near; BestAt = C; }
        }
        return BestAt;
    }
    const bool bTwin = W && W->GetMapName().Contains(TEXT("L_TownTwin"));
    const bool bSubway = W && W->GetMapName().Contains(TEXT("L_TownSubway"));
    const bool bSkylark = W && W->GetMapName().Contains(TEXT("L_Skylark"));
    return bSkylark ? FVector(2300, 0, 110) : bSubway ? FVector(-1840, -560, -662) : bTwin ? FBTwinKickoff(W, FVector(-1460, 180, 110)) : (bDuelMode ? FVector(-760, -220, 110) : FVector(-860, 170, 120));
}

void AFBHall::DriveOneBot(AFirebirdCharacter*& Slot, int32 BotSeat, FDuelMind& Mind, float Dt)
{
    UWorld* W = GetWorld();
    if (!W) return;
    if (!IsValid(Slot))
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        const FVector SpawnAt = FBPickRivalSpawn(W, bDuel);
        Slot = W->SpawnActor<AFirebirdCharacter>(SpawnAt, FRotator::ZeroRotator, Args);
        if (!Slot) return;
        Slot->PlayerIndex = BotSeat;
        Slot->bAutoDriven = true;
        const int32 BaseHero = UFirebirdSession::Get(this) ? UFirebirdSession::Get(this)->HeroIndex : 0;
        Slot->HeroIndex = uint8((BaseHero + BotSeat * 5) % FBHeroes::Count);
        Slot->ApplyHeroTraits(false);
        auto* Brain = W->SpawnActor<AAIController>();
        if (!Brain) { Slot->Destroy(); Slot = nullptr; return; }
        Brain->Possess(Slot);
        // The club controls its own view, including pitch. No AI focus tracking.
        if (RivetSeats[1] > FBRivet::Crown) Brain->SetActorTickEnabled(false);
    }
    if (RivetSeats[1] > FBRivet::Crown) return;
    auto* Brain = Cast<AAIController>(Slot->GetController());
    if (!Brain) return;
    auto& I = Slot->Input;
    I = FFirebirdInput();
    if (Slot->bDead || Winner >= 0 || Countdown || bWaiting)
    {
        Brain->ClearFocus(EAIFocusPriority::Gameplay);
        if (BotSeat == 1) Focus.Reset();
        return;
    }
    if (Together.Room == EFBGame::Flags)
    {
        // Offline practice. Navigate to public objectives, never to a hidden runner.
        if (Together.Game != EFBGame::Flags) return;
        const bool Gold = Together.IsSun(BotSeat);
        const bool Carry = (Gold ? Together.SunRunner : Together.MoonRunner) == BotSeat;
        const FVector FlagGoal = FBTogether::Flag(Carry ? Gold : !Gold);
        const FVector Here = Slot->GetActorLocation();
        FVector Next = FlagGoal;
        const int32 BotSkill = FMath::Clamp(RivalSkill,1,4);
        Mind.Since += Dt;
        Mind.Side += Dt;
        if (Mind.Since >= .55f)
        {
            Mind.Stuck = FVector::Dist2D(Mind.Was,Here) < 55.f ? Mind.Stuck + Mind.Since : 0.f;
            Mind.Was = Here;
            Mind.Since = 0.f;
            I.bJump = Mind.Stuck > 0.f;
        }
        FCollisionQueryParams PathQuery(SCENE_QUERY_STAT(FlagRoute),false,Slot);
        if (FVector::Dist2D(Here,FlagGoal) > 260.f &&
            (Mind.Stuck > 0.f || W->LineTraceTestByChannel(Here,FlagGoal,ECC_Visibility,PathQuery)))
        {
            if (UFBTactics* Grid = UFBTactics::Get(Slot))
            {
                Grid->Reach(Here);
                Grid->Reach(FlagGoal);
                TArray<FVector> Path;
                if (Grid->Route(Here,FlagGoal,Path))
                    for (int32 K=1; K<Path.Num(); ++K)
                        if (FVector::Dist2D(Here,Path[K]) > 105.f) { Next = Path[K]; break; }
            }
        }
        FVector AimPoint = Next;
        APawn* Human = W->GetFirstPlayerController() ? W->GetFirstPlayerController()->GetPawn() : nullptr;
        if (Human && Human != Slot && !Carry && Brain->LineOfSightTo(Human) &&
            Slot->GetDistanceTo(Human) < 450.f + 180.f*BotSkill)
        {
            AimPoint = Human->GetActorLocation();
            Mind.Seen += Dt;
            I.bFireHeld = Mind.Seen > 1.05f-.20f*BotSkill && FMath::Fmod(Mind.Seen,2.f)<.65f+.25f*BotSkill;
        }
        else Mind.Seen = 0.f;
        Brain->ClearFocus(EAIFocusPriority::Gameplay);
        Brain->bSetControlRotationFromPawnOrientation = false;
        const FRotator Want = (AimPoint-Here).Rotation();
        const FRotator Facing = FMath::RInterpConstantTo(Brain->GetControlRotation(),Want,Dt,250.f+60.f*BotSkill);
        Brain->SetControlRotation(Facing);
        const FVector Local = FRotator(0,Facing.Yaw,0).UnrotateVector((Next-Here).GetSafeNormal2D());
        I.Move = FVector2D(Local.Y,Local.X)*(.40f+.15f*BotSkill);
        if (Mind.Stuck > 1.f) I.Move.X = FMath::Sin(Mind.Side*2.f)>0.f ? 1.f : -1.f;
        I.bDash = BotSkill > 2 && FVector::Dist2D(Here,Next)>780.f && FMath::Fmod(Mind.Side,3.f)<Dt;
        return;
    }
    if (bDuel)
    {
        // Pick closest living opponent (supports both 1v1 Duel and 4-player Free For All with multiple AI bots!)
        AFirebirdCharacter* Target = nullptr;
        float BestD = BIG_NUMBER;
        for (TActorIterator<AFirebirdCharacter> It(W); It; ++It)
        {
            AFirebirdCharacter* Cand = *It;
            if (!Cand || Cand == Slot || Cand->bDead || !Cand->GetController()) continue;
            const float D = Slot->GetDistanceTo(Cand);
            if (D < BestD) { BestD = D; Target = Cand; }
        }
        if (!Target)
        {
            Brain->ClearFocus(EAIFocusPriority::Gameplay);
            Mind.Seen = 0;
            return;
        }
        bool bSees = false;
        const FVector Look = SteerDuelist(Slot, Target, Dt, RivalSkill, Mind, bSees);
        // Aim like a person (docs/SHOOTER_RESEARCH.md #2): on first sight the aim is off and settles
        // over about a second, so an easy rival's first shot misses; and the turn is rate-limited,
        // since bots read as bots mainly because they snap faster than people can turn.
        if (!FBRivalHumanAim())
        {
            if (bSees) Brain->SetFocus(Target);
            else Brain->SetFocalPoint(Look);
            return;
        }
        FVector Aim = Look;
        if (bSees)
        {
            const int32 S = FMath::Clamp(RivalSkill, 1, 4);
            const float Settle = FMath::Clamp(1.f - Mind.Seen / 1.1f, 0.f, 1.f);
            const float Spread = (170.f - 30.f * S) * Settle + 6.f * (4 - S);
            const FVector Wobble(FMath::Sin(Mind.Side * 1.9f), FMath::Cos(Mind.Side * 1.3f), .6f * FMath::Sin(Mind.Side * 2.7f));
            Aim = Target->GetActorLocation() + Wobble * Spread;
        }
        Brain->bSetControlRotationFromPawnOrientation = false;
        Brain->ClearFocus(EAIFocusPriority::Gameplay);
        const FRotator Want = (Aim - Slot->GetPawnViewLocation()).Rotation();
        const float TurnRate = 300.f + 90.f * FMath::Clamp(RivalSkill, 1, 4);   // degrees a second
        Brain->SetControlRotation(FMath::RInterpConstantTo(Brain->GetControlRotation(), Want, Dt, TurnRate));
        return;
    }
    AHollow* Pick = nullptr;
    float Best = BIG_NUMBER;
    for (auto& Weak : Enemies)
    {
        AHollow* H = Weak.Get();
        if (!H || !H->IsAlive() || !Brain->LineOfSightTo(H)) continue;
        float Weight = Slot->GetDistanceTo(H);
        if (H == Focus.Get()) Weight *= .55f;
        if (RivalSkill >= 3 && H->IsCracked()) Weight *= .35f;
        if (Weight < Best) { Pick = H; Best = Weight; }
    }
    if (Focus.Get() != Pick)
    {
        Focus = Pick;
        React = 1.25f - .27f * RivalSkill;
    }
    if (!Pick)
    {
        FVector Waypoint(0, 180.f * FMath::Sin(W->GetTimeSeconds()), 110);
        if (IsTown(W) && !TownPlace(W).Sites.IsEmpty())
        {
            const auto& Sites = TownPlace(W).Sites;
            Waypoint = Sites[int32(W->GetTimeSeconds() * 0.25f) % Sites.Num()];
        }
        Brain->SetFocalPoint(Waypoint);
        I.Move.Y = .75f;
        I.Move.X = .4f;
        return;
    }
    Brain->SetFocus(Pick);
    Sidestep += Dt;
    const float Distance = Slot->GetDistanceTo(Pick);
    I.Move.Y = Distance > 850.f ? .8f : Distance < 350.f ? -.55f : 0.f;
    I.Move.X = FMath::Sin(Sidestep * 2.4f) * (.1f + .12f * RivalSkill);
    I.bDash = RivalSkill == 4 && Pick->State == EHollowState::Windup && Pick->WindupT > .48f;
    React -= Dt;
    I.bFireHeld = React <= 0.f;
    I.bAimHeld = RivalSkill >= 3;
    if (!Slot->Sparks) { I.Move.Y = 1.f; I.bFist = Distance < 210.f; }
}

void AFBHall::DriveRival(float Dt)
{
    DriveOneBot(Rival, 1, RivalMind, Dt);
    if (bArena)
    {
        if (ExtraRivals.Num() < 2) ExtraRivals.SetNum(2);
        for (int32 k = 0; k < 2; ++k)
        {
            AFirebirdCharacter* Bot = ExtraRivals[k].Get();
            DriveOneBot(Bot, 2 + k, ExtraMinds[k], Dt);
            ExtraRivals[k] = Bot;
        }
    }
}

void AFBHall::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBHall, bRush);
    DOREPLIFETIME(AFBHall, bDuel);
    DOREPLIFETIME(AFBHall, Together);
    DOREPLIFETIME(AFBHall, Party);
    DOREPLIFETIME(AFBHall, bMission);
    DOREPLIFETIME(AFBHall, bHorde);
    DOREPLIFETIME(AFBHall, bMarch);
    DOREPLIFETIME(AFBHall, bLaneSafe);
    DOREPLIFETIME(AFBHall, QuayRelease);
    DOREPLIFETIME(AFBHall, bContract);
    DOREPLIFETIME(AFBHall, bPatrol);
    DOREPLIFETIME(AFBHall, DeckOffer);
    DOREPLIFETIME(AFBHall, DeckSerial);
    DOREPLIFETIME(AFBHall, bDeckDuel);
    DOREPLIFETIME(AFBHall, ContractIndex);
    DOREPLIFETIME(AFBHall, Step);
    DOREPLIFETIME(AFBHall, bArena);
    DOREPLIFETIME(AFBHall, DuelTagGoal);
    DOREPLIFETIME(AFBHall, bGiants);
    DOREPLIFETIME(AFBHall, Charge);
    DOREPLIFETIME(AFBHall, bWaiting);
    DOREPLIFETIME(AFBHall, Countdown);
    DOREPLIFETIME(AFBHall, Wave);
    DOREPLIFETIME(AFBHall, Left);
    DOREPLIFETIME(AFBHall, Winner);
    DOREPLIFETIME(AFBHall, Titan);
    DOREPLIFETIME(AFBHall, bFinale);
    DOREPLIFETIME(AFBHall, ReleasedBy);
    DOREPLIFETIME(AFBHall, HeldSeats);
    DOREPLIFETIME(AFBHall, LiftedSeats);
    DOREPLIFETIME(AFBHall, Lights);
    DOREPLIFETIME(AFBHall, LiftPack);
    DOREPLIFETIME(AFBHall, BleedPack);
}

void AFBHall::Multi_Flare_Implementation(FVector_NetQuantize At, bool bVictory)
{
    // no coloured rings: a win is heard (and in the town its lamps come on); someone arriving kicks up dust
    if (bVictory) FB::Sound2D(this, TEXT("release"));
    else AFBFx::Burst(GetWorld(), At, 4, FB::Limestone, 120.f, .5f, 5.f, 300.f, 0.f);
}

bool AFBHall::SpawnHollow(const TArray<AFirebirdCharacter*>& Players)
{
    // Inside the colonnades, clear of the waystone. Prefer sites away from the team.
    static const FVector Sites[] = {
        {-1160,240,118}, {920,-260,118}, {-380,-260,118}, {100,250,118},
        {-1160,-260,118}, {920,260,118}, {-420,260,118}, {120,-260,118}
    };
    const bool bTown = IsTown(GetWorld());
    const TArrayView<const FVector> Places = bTown ? MakeArrayView(TownPlace(GetWorld()).Sites) : MakeArrayView(Sites);
    for (int32 Pass = 0; Pass < 2; ++Pass)
    for (int32 i = 0; i < Places.Num(); ++i)
    {
        const int32 Index = SpawnIndex++ % Places.Num();
        const FVector Site = (bMission || bHorde || Defense()) ?
            FVector((Index%2 ? 1 : -1)*(Index<4 ? 1700 : 650), (Index%4<2 ? 1 : -1)*695, 115) : Places[Index];
        if (bTown && !Players.IsEmpty())
        {
            // they attack from 24 metres at most: come in near the fight, never on top of a player
            float Near = BIG_NUMBER;
            for (const auto* P : Players) Near = FMath::Min(Near, (float)FVector::Dist2D(P->GetActorLocation(), Site));
            if (Near < 800.f || (!Pass && Near > 2200.f)) continue;
        }
        if (!Pass && Players.ContainsByPredicate([Site](auto* P) { return FVector::Dist2D(P->GetActorLocation(), Site) < 590.f; })) continue;
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        UClass* SpawnClass = Defense() ? AHollow::StaticClass()
            : bGiants ? (Pending % 3 == 0 ? AHollow::StaticClass() : AFBGiant::StaticClass())
            : bHorde ? (Wave >= 3 && Pending % 5 == 0 ? AFBGiant::StaticClass() : AHollow::StaticClass())
            : FBRoster::Pick(Wave, bRush, Pending, Players.Num());
        AHollow* H = GetWorld()->SpawnActor<AHollow>(SpawnClass, Site, (-Site).Rotation(), Args);
        if (!H) continue;
        if (!Defense() && !bHorde && H->GetClass() == AHollow::StaticClass() && Wave >= 2 && Pending % 3 == 1) H->Arm(EFBKit::Rifle);     // a Warden
        if (bContract)
        {
            const FFBContractDef& C = Contract();
            const bool bSpawnRival = FBWorldDrama::State().bTurfWarActive && (Pending % 2 == 1) && C.RivalFaction != C.PrimaryFaction;
            H->SetFaction(static_cast<EFBFaction>(bSpawnRival ? C.RivalFaction : C.PrimaryFaction));
        }
        if (Defense())
        {
            H->bRaider = H->bUndead = true;
            H->Hp = H->MaxHp = 26.f + 5.f * Wave;
            H->GetCharacterMovement()->MaxWalkSpeed = 145.f + 28.f * Wave;
        }
        if (bHorde && H->GetClass() == AHollow::StaticClass())
        {
            H->bUndead = true;
            H->Hp = H->MaxHp = 24 + Wave*3;
            H->GetCharacterMovement()->MaxWalkSpeed = 220 + 37*Wave + (Pending%4 == 0 ? 115 : 0);
        }
        // the first wave teaches; after that they work as a team, and then they read you
        H->Skill = bRush ? 1 : FMath::Clamp(Wave - 1, 0, 2);
        H->Aggression = bHorde ? 1.8f : bRush ? 1.f : .75f + .18f * Wave;
        H->Alert();
        Enemies.Add(H);
        Multi_Flare(Site - FVector(0,0,90), false);
        return true;
    }
    return false;
}

void AFBHall::Credit(AFirebirdCharacter* Player)
{
    if (!HasAuthority() || !Player || Winner >= 0 || bWaiting) return;
    if (Together.Versus()) return; // Only objective wins award stars.
    ++Player->HallScore;
    // A fresh start for the next fight, so damage doesn't snowball the leader (rule set "fresh").
    if (bDuel && !bArena && FFBDuelRules::Get().bHealOnTag) Player->Health = Player->MaxHealth;
    if (IsRivet())
    {
        RivetTags.AppendChar(Player == Rival ? '2' : '1');
        UE_LOG(LogFirebird, Display, TEXT("RIVET_TAG frame=%llu tags=%s"), GFrameCounter, *RivetTags);
    }
    if (bFinale && Titan && !Titan->IsAlive()) ReleasedBy = Player->PlayerIndex + 1;
    Player->Sparks = FMath::Min(Player->MaxSparks, Player->Sparks + 3);
    if (Competitive() && Player->HallScore >= (bDuel ? TagGoal() : Goal)) EndRound(Player->PlayerIndex + 1);
}

void AFBHall::ResetField()
{
    Left = Pending = 0;
    for (auto& E : Enemies) if (E.IsValid() && E->IsAlive()) E->Destroy();
    Enemies.Reset();
    Titan = nullptr;
    for (TActorIterator<AEmberProjectile> It(GetWorld()); It; ++It) It->Destroy();
}

void AFBHall::EndRound(int32 Result)
{
    Winner = Result;
    if (Together.Room == EFBGame::Party) { ++Party.Serial; Party.Ballots = 0; }
    if (IsRivet()) FBRivet::Finish(this);
    Delay = Together.Room == EFBGame::Party ? 12.f : 10.f;
    Countdown = int32(Delay);
    ResetField();
    Multi_Flare(bContract ? Contract().BossAt : bMarch ? FVector(5100,0,500) : IsTown(GetWorld()) ? FVector(1200,0,260) : FVector(600,0,210), true);
    if (bMarch) { Step = Stops().Num(); ShowStep(); }        // the dome lights up last
    if (bContract)
    {
        Step = Contract().Stages.Num();
        const FString NodeStr(Contract().FireNodeId ? Contract().FireNodeId : TEXT(""));
        if (!NodeStr.IsEmpty())
            if (AFBAshgateWorld* WorldCtrl = AFBAshgateWorld::Get(GetWorld()))
                WorldCtrl->SetFireState(FName(*NodeStr), FName(Result == 0 ? TEXT("restored_guild") : TEXT("rebuilt_plain")), true);
        FBWorldDrama::RecordOutcome(Contract().Id, Result == 0);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hall_finished winner=%d wave=%d"), Winner, Wave);
    ForceNetUpdate();
}

bool AFBHall::OnSkylark() const
{
    return GetWorld()->GetMapName().EndsWith(TEXT("L_Skylark"));
}

void AFirebirdCharacter::Server_DeckAction_Implementation(uint8 Action, uint32 Serial)
{
    if (auto* Hall = AFBHall::Get(GetWorld())) Hall->DeckAction(this, Action, Serial);
}

void AFBHall::DeckAction(AFirebirdCharacter* Player, uint8 Action, uint32 Serial)
{
    if (!HasAuthority() || !OnSkylark() || !IsValid(Player) || !Player->IsPlayerControlled()) return;
    if ((DeckOffer || bDeckDuel) && Player != DeckHost.Get() && Player != DeckGuest.Get()) return;
    int32 Seats = 0;
    AFirebirdCharacter* Other = nullptr;
    bool Ready = true;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
        if (It->GetController())
        {
            ++Seats;
            Ready &= It->IsPlayerControlled() && !It->bDead;
            if (*It != Player) Other = *It;
        }
    const bool Recipient = Player == DeckGuest.Get() && Other == DeckHost.Get() && DeckRemaining > 0.f;
    const auto Decision = FBDeck::Decide(Action, Serial == DeckSerial, bPatrol, bDeckDuel,
        DeckOffer != 0, Recipient, GetNetMode() == NM_Standalone, Seats, Ready);
    if (Decision == FBDeck::Ignore) return;
    if (Decision == FBDeck::Return) { ReturnToPatrol(); return; }
    if (Decision == FBDeck::Offer)
    {
        DeckHost = Player;
        DeckGuest = Other;
        DeckOffer = Player->PlayerIndex + 1;
        DeckRemaining = FBDeck::OfferSeconds;
        ++DeckSerial;
        UE_LOG(LogFirebird, Display, TEXT("FB_DECK offer from=%d serial=%u"), DeckOffer, DeckSerial);
        ForceNetUpdate();
        return;
    }
    DeckOffer = 0;
    bPatrol = false;
    bDuel = bDeckDuel = bWaiting = true;
    Winner = -1;
    Wave = Countdown = 0;
    Delay = 0;
    ++DeckSerial;
    if (Decision == FBDeck::StartBot)
    {
        DeckHost = Player;
        RivalSkill = 2;
        RivalMind = FDuelMind();
        DriveRival(0.f);
        DeckGuest = Rival;
        if (!IsValid(Rival)) { ReturnToPatrol(); return; }
    }
    for (auto* Seat : { DeckHost.Get(), DeckGuest.Get() })
    {
        Seat->HallScore = 0;
        Seat->Health = Seat->MaxHealth;
        Seat->ForceNetUpdate();
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_DECK start bot=%d serial=%u"), RivalSkill, DeckSerial);
    ForceNetUpdate();
}

void AFBHall::ReturnToPatrol()
{
    if (bDeckDuel)
    {
        if (RivalSkill && IsValid(Rival))
        {
            if (auto* Brain = Cast<AAIController>(Rival->GetController())) Brain->Destroy();
            Rival->Destroy();
        }
        RivalSkill = 0;
        Rival = nullptr;
        for (auto* Seat : { DeckHost.Get(), DeckGuest.Get() })
            if (IsValid(Seat))
            {
                Seat->HallScore = 0;
                Seat->ForceNetUpdate();
            }
        bDuel = bDeckDuel = bWaiting = false;
        bPatrol = true;
        Winner = -1;
        Wave = Countdown = 0;
        Delay = 0;
    }
    DeckOffer = 0;
    DeckHost.Reset();
    DeckGuest.Reset();
    ++DeckSerial;
    UE_LOG(LogFirebird, Display, TEXT("FB_DECK patrol serial=%u"), DeckSerial);
    ForceNetUpdate();
}

void AFBHall::Tick(float Dt)
{
    Super::Tick(Dt);
    if (RivalSkill && (!bDeckDuel || DeckGuest.IsValid())) DriveRival(Dt);
    TArray<AFirebirdCharacter*> Players;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
        if (It->GetController()) Players.Add(*It);
    if (DeckOffer || bDeckDuel)
    {
        if (DeckOffer) DeckRemaining -= Dt;
        const bool Pair = Players.Num() == 2 && Players.Contains(DeckHost.Get()) && Players.Contains(DeckGuest.Get());
        if (FBDeck::MustReturn(bDeckDuel, Pair, DeckOffer ? DeckRemaining : Delay - Dt, Winner >= 0))
        {
            ReturnToPatrol();
            return;
        }
    }
    TickFallen(Dt, Players);
    if (Together.Versus()) { TickFriends(Dt, Players); return; }
    if (bPatrol)
    {
        if (bWaiting)
        {
            bWaiting = false;
            Countdown = 0;
            ForceNetUpdate();
        }
        return;
    }
    const int32 N = Players.Num();
    const bool bPair = N >= 2 || (!bDuel && GetNetMode() == NM_Standalone);
    if (Winner >= 0)
    {
        if (IsRivet()) return; // Keep the score up until the player chooses rematch or menu.
        Delay -= Dt;
        Countdown = FMath::Max(0, FMath::CeilToInt(Delay));
        if (Delay > 0) return;
    }
    if (Winner >= 0 || (Competitive() && !bPair && !bWaiting))
    {
        ResetField();
        for (auto* P : Players)
        {
            P->HallScore = 0;
            P->Blessings = 0;
            P->BellReadyAt = 0.f;
            P->BellHits = 0;
            P->ForceNetUpdate();
            if (bMarch && Winner >= 0) P->Client_SendTo(Stops()[0].Back + FVector(0, (P->PlayerIndex - 1.5f) * 110.f, 0), 0.f);
        }
        Winner = -1;
        bFinale = false;
        ReleasedBy = 0;
        bWaiting = true;
        Wave = Countdown = Charge = Step = Lights = 0;
        bLaneSafe = false;
        QuayRelease = -1.f;
        SyncQuay();
        HeldSeats = LiftedSeats = 0;
        if (Defense()) { Together.Core = 100; Together.Shield = 0; Together.Build = 0.f; }
        ShowStep();
        HoldTime = FlareIn = 0;
    }
    if (bWaiting)
    {
        if (!bPair || !N) return;
        bWaiting = false;
        if (IsRivet())
        {
            // A cooked yard may lack its editor-only FBBack markers. Start
            // both seats on opposing porches instead of inside the houses.
            for (auto* P : Players)
            {
                const float Side = P == Rival ? -1.f : 1.f;
                FVector At(650.f * Side, -585.f * Side, 110.f);
                FRotator Face(0, Side * 100.f, 0);
                if (GetWorld()->FindTeleportSpot(P, At, Face))
                {
                    P->Checkpoint = At;
                    P->CheckpointYaw = Face.Yaw;
                    P->TeleportOwned(At, Face.Yaw);
                }
                UE_LOG(LogFirebird, Display, TEXT("RIVET_START_POS seat=%d at=%s"), P->PlayerIndex, *P->GetActorLocation().ToString());
            }
        }
        Delay = (bMarch || bContract) ? 0.f : 4.f;
        if (bMarch && GetNetMode() == NM_Standalone && FParse::Param(FCommandLine::Get(), TEXT("FBQuay")))
        {
            Step = 3;
            Pending = Left = Stop().Foes;
            SpawnIndex = 0;
            SpawnDelay = 3.f;
            ShowStep();
            Players[0]->TeleportOwned(FVector(-7160,-2980,-303), 16.f);
        }
        if (bContract)
        {
            const FFBContractStage& S0 = ContractStage();
            Pending = S0.Foes ? S0.Foes + (N - 1) * FMath::Min(3, S0.Foes) : 0;
            Left = Pending + Enemies.Num();
        }
    }
    if (Defense()) { TickBase(Dt, Players); if (Winner >= 0) return; }
    if (bContract && !bFinale) { TickContract(Dt, Players); return; }
    if (bMarch && !bFinale) { TickMarch(Dt, Players); return; }
    if (Delay > 0.f)
    {
        if (OffersBlessing() && !Players.IsEmpty() &&
            !Players.ContainsByPredicate([this](const auto* P){ return !P->Choice(Wave); }))
            Delay = FMath::Min(Delay, 2.f);
        Delay -= Dt;
        Countdown = FMath::Max(0, FMath::CeilToInt(Delay));
        if (Delay > 0.f) return;
        if (!bRush && Wave > 0)
            for (auto* P : Players) if (!P->Choice(Wave)) P->GrantBlessing(Wave,1);
        if (!bFinale) ++Wave;
        Charge = 0;
        HoldTime = FlareIn = 0;
        Pending = bGiants ? (Wave == 1 ? 3 + (N - 1) * 2 : 0) : bHorde ? 4 + Wave*2 + (N-1)*3 : bFinale ? 0 : 1 + Wave * 2 + (N - 1) * 2;
        if (bHorde && Wave == 1) Lights = 2 + N;     // shared comebacks for the whole run
        if (bGiants && Wave >= 2)
        {
            // Giants' Gauntlet: Wave 2 = Forge Titan, Wave 3 = Iron Colossus, Finale = Belfry Giant (plus Giant Bruiser escorts in co-op!)
            bFinale = true;
            ReleasedBy = 0;
            Titan = nullptr;
            Pending = N >= 2 ? 1 + (N - 2) : (Wave >= 3 ? 1 : 0);
        }
        for (auto* P : Players)
        {
            if (!P->bDead) P->Health = Wave == 1 ? P->MaxHealth : FMath::Min(P->MaxHealth, P->Health + 25.f);
            P->Sparks = FMath::Max(Competitive() ? 120 : 50, P->Sparks);
        }
        SpawnDelay = 0.f;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hall_wave=%d players=%d rush=%d finale=%d"), Wave, N, bRush, bFinale);
    }
    if (bDuel) return;
    // Zombies ends when the team has no comebacks left (FBRespawn.cpp), not on one unlucky moment
    if (bMission && Charge < 100)
    {
        const FVector Site = Beacon();
        const bool Here = Players.ContainsByPredicate([Site](auto* P){
            return !P->bDead && FVector::Dist2D(P->GetActorLocation(),Site) <= 240;
        });
        if (Here)
        {
            HoldTime += Dt;
            Charge = FMath::Min(100,FMath::FloorToInt(HoldTime*25.f));
        }
        FlareIn -= Dt;
        if (Charge == 100) Multi_Flare(Site,true);
        else if (FlareIn <= 0)
        {
            Multi_Flare(Site,false);
            FlareIn = 1.f;
        }
    }
    if (bFinale)
    {
        if (ReleasedBy)
        {
            if (bGiants && Wave <= Waves)
            {
                // Advance to the next Colossal Giant Boss after a blessing breather!
                ResetField();
                bFinale = false;
                ReleasedBy = 0;
                Delay = 9.f;
                Countdown = 9;
                ForceNetUpdate();
                return;
            }
            EndRound(0);
            return;
        }
        if (!IsValid(Titan) || !Titan->IsAlive())
        {
            static const FVector Sites[] = {{-930,0,208},{820,0,208},{-520,230,208},{120,-240,208}};
            const FVector Site = bContract ? Contract().BossAt : bMarch ? FVector(5550,0,442) : IsTown(GetWorld()) ? TownPlace(GetWorld()).Boss[SpawnIndex % TownPlace(GetWorld()).Boss.Num()] : Sites[SpawnIndex % UE_ARRAY_COUNT(Sites)];
            ++SpawnIndex;
            FActorSpawnParameters Args;
            Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
            const FString MapName = GetWorld()->GetMapName();
            const EFBGiantBoss BossKind = bContract
                ? (Contract().BossKind == 1 ? EFBGiantBoss::IronColossus : Contract().BossKind == 2 ? EFBGiantBoss::BellGiant : EFBGiantBoss::ForgeTitan)
                : bGiants
                ? (Wave <= 2 ? EFBGiantBoss::ForgeTitan : Wave == 3 ? EFBGiantBoss::IronColossus : EFBGiantBoss::BellGiant)
                : (MapName.EndsWith(TEXT("L_TownDusk")) || MapName.EndsWith(TEXT("L_TownVault"))) ? EFBGiantBoss::IronColossus
                : (MapName.EndsWith(TEXT("L_TownFire")) || MapName.EndsWith(TEXT("L_TownAsh")) || MapName.EndsWith(TEXT("L_TownRoad"))) ? EFBGiantBoss::BellGiant
                : EFBGiantBoss::ForgeTitan;
            Titan = GetWorld()->SpawnActor<AForgeTitan>(AForgeTitan::StaticClass(),
                FTransform((bMarch ? FVector(-1,0,0) : (-Site).GetSafeNormal2D()).Rotation(),Site,FVector(2.f)),Args);
            if (!Titan) return;
            Titan->ConfigureBoss(BossKind, N);
            Enemies.Add(Titan);
            Left = 1;
            Multi_Flare(Site-FVector(0,0,150),false);
            ForceNetUpdate();
        }
        // In Giants' Gauntlet, also spawn Giant Bruiser escorts alongside the Boss!
        if (bGiants && Pending > 0)
        {
            SpawnDelay -= Dt;
            if (SpawnDelay <= 0.f && SpawnHollow(Players)) { --Pending; SpawnDelay = 2.5f; }
        }
        return;
    }
    Enemies.RemoveAll([](const auto& E) { return !E.IsValid() || !E->IsAlive(); });
    SpawnDelay -= Dt;
    if ((bRush || Pending > 0) && Enemies.Num() < (bHorde ? FMath::Min(10,4+Wave+N) : FMath::Min(6, 2 + N)) && SpawnDelay <= 0.f)
    {
        if (SpawnHollow(Players) && !bRush) --Pending;
        SpawnDelay = bHorde ? .38f : bRush ? .55f : .85f;
    }
    if (bRush) return;
    Left = Pending + Enemies.Num();
    if (Left == 0 && (!bMission || Charge == 100))
    {
        if (((bMission || Defense()) && Wave == Waves) || (bHorde && Wave == HordeWaves)) { EndRound(0); return; }
        if (!bHorde && Wave == Waves)
        {
            bFinale = true;
            if (bGiants) ++Wave;   // Wave 4 signals the 3rd & final Giant Boss (Belfry Giant)
            SpawnIndex = 0;
            for (TActorIterator<AEmberProjectile> It(GetWorld()); It; ++It) It->Destroy();
        }
            Delay = Defense() ? 9.f : bHorde && Wave > 3 ? 4.f : 9.f;
            Countdown = FMath::CeilToInt(Delay);
            ForceNetUpdate();
    }
}
