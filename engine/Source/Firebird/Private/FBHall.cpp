#include "FBHall.h"
#include "Firebird.h"
#include "FirebirdSession.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "FBRoster.h"
#include "ForgeTitan.h"
#include "EmberProjectile.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "AIController.h"
#include "GameFramework/CharacterMovementComponent.h"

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

bool AFBHall::IsTown(const UWorld* World) { return World && World->GetMapName().Contains(TEXT("L_Town")); }

TArrayView<const FVector> AFBHall::TownSites()
{
    // the square, both arcades and the palace steps; each has cover near it
    static const FVector At[] = {
        {1150,-350,118}, {1300,1300,118}, {700,-1700,118}, {1950,350,118}, {-250,1650,118}, {300,-1250,118},
        {-600,-1700,118}, {900,620,118}, {-700,560,118}, {-1500,1650,118}, {1900,-1050,118}, {-300,-900,118},
        {3150,-700,352}, {3150,700,352}, {-1600,-1200,118}, {-1500,300,118}
    };
    return At;
}

void AFBHall::BeginPlay()
{
    Super::BeginPlay();
    if (!HasAuthority()) { SetActorTickEnabled(false); ShowStep(); return; }
    if (const auto* S = UFirebirdSession::Get(this))
    {
        bRush = S->Activity == EFirebirdActivity::Rush;
        bMission = S->Activity == EFirebirdActivity::Furnace;
        bHorde = S->Activity == EFirebirdActivity::Horde;
        bMarch = S->Activity == EFirebirdActivity::March;
        bArena = S->Activity == EFirebirdActivity::Arena;
        bDuel = bArena || S->Activity == EFirebirdActivity::Duel;
        if (Competitive() && GetNetMode() == NM_Standalone) RivalSkill = S->RivalSkill;
    }
    ShowStep();
}

// Offline Spark Rush uses a regular Firebird pawn. It has to see a Hollow,
// turn, move, reload, respawn and earn every point through the usual hit path.
void AFBHall::DriveRival(float Dt)
{
    if (!IsValid(Rival))
    {
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
        Rival = GetWorld()->SpawnActor<AFirebirdCharacter>(bDuel ? FVector(-760,-220,110) : FVector(-860,170,120),FRotator::ZeroRotator,Args);
        if (!Rival) return;
        Rival->PlayerIndex = 1;
        Rival->bAutoDriven = true;
        auto* Brain = GetWorld()->SpawnActor<AAIController>();
        if (!Brain) { Rival->Destroy(); Rival = nullptr; return; }
        Brain->Possess(Rival);
    }
    auto* Brain = Cast<AAIController>(Rival->GetController());
    if (!Brain) return;
    auto& I = Rival->Input;
    I = FFirebirdInput();
    if (Rival->bDead || Winner >= 0 || Countdown || bWaiting)
    {
        Brain->ClearFocus(EAIFocusPriority::Gameplay);
        Focus.Reset();
        return;
    }
    if (bDuel)
    {
        auto* PC = GetWorld()->GetFirstPlayerController();
        auto* Target = PC ? Cast<AFirebirdCharacter>(PC->GetPawn()) : nullptr;
        if (!Target || Target->bDead)
        {
            Brain->ClearFocus(EAIFocusPriority::Gameplay);
            React = 0;
            return;
        }
        Sidestep += Dt;
        const float Distance = Rival->GetDistanceTo(Target);
        const bool Visible = Brain->LineOfSightTo(Target);
        if (Visible) Brain->SetFocus(Target);
        else Brain->SetFocalPoint(FVector(0, 260*FMath::Sin(Sidestep), 105));
        I.Move.Y = !Visible || Distance > 900 ? .85f : Distance < 360 ? -.5f : 0.f;
        I.Move.X = FMath::Sin(Sidestep*2.f)*(.12f+.15f*RivalSkill);
        I.bDash = RivalSkill == 4 && FMath::Fmod(Sidestep,3.f) < Dt;
        React = Visible ? React + Dt : 0.f;
        I.bAimHeld = RivalSkill >= 3;
        I.bFireHeld = React > 1.65f-.35f*RivalSkill &&
            FMath::Fmod(React,2.5f) < .48f+.51f*RivalSkill;
        I.bFist = Visible && Distance < 160;
        if (!Rival->Sparks) I.Move.Y = 1;
        return;
    }
    AHollow* Pick = nullptr;
    float Best = BIG_NUMBER;
    for (auto& Weak : Enemies)
    {
        AHollow* H = Weak.Get();
        if (!H || !H->IsAlive() || !Brain->LineOfSightTo(H)) continue;
        float Weight = Rival->GetDistanceTo(H);
        if (H == Focus.Get()) Weight *= .55f;
        if (RivalSkill >= 3 && H->IsCracked()) Weight *= .35f;
        if (Weight < Best) { Pick = H; Best = Weight; }
    }
    if (Focus.Get() != Pick)
    {
        Focus = Pick;
        React = 1.25f - .27f*RivalSkill;
    }
    if (!Pick)
    {
        const FVector Waypoint(0,180.f*FMath::Sin(GetWorld()->GetTimeSeconds()),110);
        Brain->SetFocalPoint(Waypoint);
        I.Move.Y = .75f;
        I.Move.X = .4f;
        return;
    }
    Brain->SetFocus(Pick);
    Sidestep += Dt;
    const float Distance = Rival->GetDistanceTo(Pick);
    I.Move.Y = Distance > 850.f ? .8f : Distance < 350.f ? -.55f : 0.f;
    I.Move.X = FMath::Sin(Sidestep*2.4f)*(.1f+.12f*RivalSkill);
    I.bDash = RivalSkill == 4 && Pick->State == EHollowState::Windup && Pick->WindupT > .48f;
    React -= Dt;
    I.bFireHeld = React <= 0.f;
    I.bAimHeld = RivalSkill >= 3;
    if (!Rival->Sparks) { I.Move.Y = 1.f; I.bFist = Distance < 210.f; }
}

void AFBHall::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBHall, bRush);
    DOREPLIFETIME(AFBHall, bDuel);
    DOREPLIFETIME(AFBHall, bMission);
    DOREPLIFETIME(AFBHall, bHorde);
    DOREPLIFETIME(AFBHall, bMarch);
    DOREPLIFETIME(AFBHall, Step);
    DOREPLIFETIME(AFBHall, bArena);
    DOREPLIFETIME(AFBHall, Charge);
    DOREPLIFETIME(AFBHall, bWaiting);
    DOREPLIFETIME(AFBHall, Countdown);
    DOREPLIFETIME(AFBHall, Wave);
    DOREPLIFETIME(AFBHall, Left);
    DOREPLIFETIME(AFBHall, Winner);
    DOREPLIFETIME(AFBHall, Titan);
    DOREPLIFETIME(AFBHall, bFinale);
    DOREPLIFETIME(AFBHall, ReleasedBy);
}

void AFBHall::Multi_Flare_Implementation(FVector_NetQuantize At, bool bVictory)
{
    if (IsTown(GetWorld()))     // real people in a real town: no coloured rings. A win is heard, and its lamps come on.
    {
        if (bVictory) FB::Sound2D(this, TEXT("release"));
        return;
    }
    const FLinearColor Tint = bVictory ? FLinearColor(.15f,.85f,1.f) : FB::Crimson;
    AFBFx::Resonance(GetWorld(), At, Tint, bVictory ? 550.f : 155.f, .8f);
    AFBFx::Burst(GetWorld(), At, bVictory ? 26 : 6, Tint, 260.f, .85f, 6.f, -180.f);
    if (bVictory) FB::Sound2D(this, TEXT("release"));
}

bool AFBHall::SpawnHollow(const TArray<AFirebirdCharacter*>& Players)
{
    // Inside the colonnades, clear of the waystone. Prefer sites away from the team.
    static const FVector Sites[] = {
        {-1160,240,118}, {920,-260,118}, {-380,-260,118}, {100,250,118},
        {-1160,-260,118}, {920,260,118}, {-420,260,118}, {120,-260,118}
    };
    const bool bTown = IsTown(GetWorld());
    const TArrayView<const FVector> Places = bTown ? TownSites() : MakeArrayView(Sites);
    for (int32 Pass = 0; Pass < 2; ++Pass)
    for (int32 i = 0; i < Places.Num(); ++i)
    {
        const int32 Index = SpawnIndex++ % Places.Num();
        const FVector Site = (bMission || bHorde) ?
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
        AHollow* H = GetWorld()->SpawnActor<AHollow>(bHorde ? AHollow::StaticClass() : FBRoster::Pick(Wave, bRush, Pending, Players.Num()), Site, (-Site).Rotation(), Args);
        if (!H) continue;
        if (bHorde)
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
    ++Player->HallScore;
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
    Delay = 10.f;
    Countdown = 10;
    ResetField();
    Multi_Flare(bMarch ? FVector(5100,0,500) : IsTown(GetWorld()) ? FVector(1200,0,260) : FVector(600,0,210), true);
    if (bMarch) { Step = Stops().Num(); ShowStep(); }        // the dome lights up last
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hall_finished winner=%d wave=%d"), Winner, Wave);
    ForceNetUpdate();
}

void AFBHall::Tick(float Dt)
{
    Super::Tick(Dt);
    if (RivalSkill) DriveRival(Dt);
    TArray<AFirebirdCharacter*> Players;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
        if (It->GetController()) Players.Add(*It);
    const int32 N = Players.Num();
    const bool bPair = N >= 2 || (!bDuel && GetNetMode() == NM_Standalone);
    if (Winner >= 0)
    {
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
        Wave = Countdown = Charge = Step = 0;
        ShowStep();
        HoldTime = FlareIn = 0;
    }
    if (bWaiting)
    {
        if (!bPair || !N) return;
        bWaiting = false;
        Delay = bMarch ? 0.f : 4.f;
    }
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
        Pending = bHorde ? 4 + Wave*2 + (N-1)*3 : bFinale ? 0 : 1 + Wave * 2 + (N - 1) * 2;
        for (auto* P : Players)
        {
            if (!P->bDead) P->Health = Wave == 1 ? P->MaxHealth : FMath::Min(P->MaxHealth, P->Health + 25.f);
            P->Sparks = FMath::Max(Competitive() ? 120 : 50, P->Sparks);
        }
        SpawnDelay = 0.f;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hall_wave=%d players=%d rush=%d finale=%d"), Wave, N, bRush, bFinale);
    }
    if (bDuel) return;
    if (bHorde && N && !Players.ContainsByPredicate([](auto* P){ return !P->bDead; }))
    {
        EndRound(5); // team wiped
        return;
    }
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
        if (ReleasedBy) { EndRound(0); return; }
        if (!IsValid(Titan) || !Titan->IsAlive())
        {
            static const FVector Sites[] = {{-930,0,208},{820,0,208},{-520,230,208},{120,-240,208}};
            static const FVector Town[] = {{1500,400,208},{-650,0,208},{1450,-500,208},{200,1150,208}};
            const FVector Site = bMarch ? FVector(5550,0,442) : (IsTown(GetWorld()) ? Town : Sites)[SpawnIndex++ % UE_ARRAY_COUNT(Sites)];
            FActorSpawnParameters Args;
            Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
            Titan = GetWorld()->SpawnActor<AForgeTitan>(AForgeTitan::StaticClass(),
                FTransform((bMarch ? FVector(-1,0,0) : (-Site).GetSafeNormal2D()).Rotation(),Site,FVector(2.f)),Args);
            if (!Titan) return;
            Titan->Hp = Titan->MaxHp = 720.f + 420.f*(N-1);
            Enemies.Add(Titan);
            Left = 1;
            Multi_Flare(Site-FVector(0,0,150),false);
            ForceNetUpdate();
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
        if ((bMission && Wave == Waves) || (bHorde && Wave == HordeWaves)) { EndRound(0); return; }
        if (!bHorde && Wave == Waves)
        {
            bFinale = true;
            SpawnIndex = 0;
            for (TActorIterator<AEmberProjectile> It(GetWorld()); It; ++It) It->Destroy();
        }
            Delay = bHorde && Wave > 3 ? 4.f : 9.f;
            Countdown = FMath::CeilToInt(Delay);
            ForceNetUpdate();
    }
}
