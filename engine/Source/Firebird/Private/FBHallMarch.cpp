// The town mission, TAKE BACK THE TOWN (docs/LEVELS.md, "The bigger town"): gate road, market, canal,
// square, palace steps, and the Titan under the burning dome. The host runs it; everyone sees the same
// goal, marker and count. The finale itself is the hall's own Titan fight (FBHall.cpp).
#include "FBHall.h"
#include "Firebird.h"
#include "FBRoster.h"
#include "FBHound.h"
#include "FBMarketBell.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"

const TArray<FFBStop>& AFBHall::Stops()
{
    static const TArray<FFBStop> All = {
        { TEXT("REACH THE TOWN GATE"), {-11450,0,20}, 0, 1, {-14600,0,110}, {}, TEXT("RILEY: ASHGATE IS BURNING. THE REBUILDERS LIT IT. PUSH IN.") },                          // safe: look at the dome
        { TEXT("ENTER THE MARKET"), {-10500,-185,20}, 1, 1, {-11900,0,110}, { {-9650,-185,118}, {-9300,-165,118} }, TEXT("RILEY: SHOOT THE BELL WHEN IT FLASHES BLUE. OR DODGE!") },
        { TEXT("CLEAR THE MARKET"), {-7900,0,20}, 7, 1, {-10900,-60,110},
            { {-9000,60,118}, {-8600,-60,118}, {-8000,160,118}, {-8800,1600,118}, {-9300,1650,118}, {-7800,-350,118}, {-7800,430,118} }, TEXT("RILEY: FLANK THROUGH THE RED SHOP. STAIRS OUT BACK.") },
        { TEXT("CROSS THE CANAL"), {-4300,0,20}, 6, 2, {-7750,0,110},
            { {-5900,0,262}, {-3950,450,118}, {-3950,-500,118}, {-4100,1600,118}, {-4100,-1700,118}, {-4100,-1100,118}, {-3900,0,118} },
            TEXT("ODO: SOUTH STAIRS! SHOOT THE RED LOCK TO DROP MY FREIGHT BRIDGE.") },
        { TEXT("TAKE THE INNER GATE"), {-2700,0,20}, 4, 2, {-4650,0,130}, { {-3440,60,118}, {-2650,300,118}, {-2500,-450,118}, {-4050,-1900,118} },
            TEXT("ODO: THEY'RE CARTING OFF MY BELLS! STOP THEM AT THE GATE.") },
        { TEXT("WIN THE SQUARE"), {1500,0,20}, 12, 3, {-2900,0,110},
            { {1150,-350,118}, {1300,1300,118}, {700,-1700,118}, {1950,350,118}, {-250,1650,118}, {300,-1250,118}, {-600,-1700,118}, {900,620,118},
              {-700,560,118}, {-1500,1650,118}, {1900,-1050,118}, {-300,-900,118} }, TEXT("RILEY: A WHOLE CREW HOLDS THE SQUARE. USE THE ARCHES.") },
        { TEXT("CLIMB THE PALACE STEPS"), {3150,0,250}, 5, 3, {1700,-200,110}, { {3150,-700,352}, {3150,700,352}, {3250,0,352}, {3150,-1700,352}, {3150,1700,352} }, TEXT("ODO: I CAN SEE THE SQUARE LAMPS FROM UP HERE. KEEP GOING.") },
        { TEXT("FIGHT INTO THE DOME"), {4700,0,250}, 5, 3, {3200,0,350}, { {5200,-750,352}, {5200,750,352}, {4700,-900,352}, {4700,900,352}, {5900,0,352} },
            TEXT("RILEY: INTO THE DOME. WHATEVER LEADS THEM IS IN THERE.") },
    };
    return All;
}

void AFBHall::ShowStep()
{
    // every computer runs this: old return places are behind us, and a fall off the map brings you to this leg
    ForgetBacks();
    if (bMarch)
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            if (It->PlayerIndex >= 0) { It->Checkpoint = LegStart(It->PlayerIndex); It->CheckpointYaw = 0.f; }
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
        for (const FName& Tag : It->Tags)
        {
            FString Leg = Tag.ToString();
            if (Leg.RemoveFromStart(TEXT("Relit"))) It->SetActorHiddenInGame(bMarch && Step <= FCString::Atoi(*Leg));
        }
}

bool AFBHall::SpawnOnMarch(const TArray<AFirebirdCharacter*>& Players)
{
    const TArray<FVector>& Sites = Stop().Sites;
    for (int32 Pass = 0; Pass < 2; ++Pass)
    for (int32 i = 0; i < Sites.Num(); ++i)
    {
        const FVector Site = Sites[SpawnIndex++ % Sites.Num()];
        // A successful warning keeps the two rear-lane posts empty.
        if (Step == 2 && bLaneSafe && Site.Y > 1400.f) continue;
        float Near = BIG_NUMBER;
        for (const auto* P : Players) if (!P->bDead) Near = FMath::Min(Near, (float)FVector::Dist2D(P->GetActorLocation(), Site));
        if (Near < (Pass ? 600.f : 850.f) || (!Pass && Near > 2300.f)) continue;      // never on top of anyone, and near enough to fight
        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        UClass* Kind = Step == 1 ? AFBHound::StaticClass() : FBRoster::Pick(Stop().Level, false, Pending, Players.Num());
        AHollow* H = GetWorld()->SpawnActor<AHollow>(Kind, Site, FRotator(0, 180, 0), Args);
        if (!H) continue;
        if (H->GetClass() == AHollow::StaticClass() && Stop().Level >= 2 && Pending % 3 == 1) H->Arm(EFBKit::Rifle);        // a Warden
        H->Skill = FMath::Clamp(Stop().Level - 1, 0, 2);
        H->Aggression = .75f + .18f * Stop().Level;
        H->Alert();
        Enemies.Add(H);
        Multi_Flare(Site - FVector(0, 0, 90), false);
        return true;
    }
    return false;
}

void AFBHall::TickMarch(float Dt, const TArray<AFirebirdCharacter*>& Players)
{
    if (Delay > 0.f)            // time to choose a blessing; nothing stops while you do
    {
        Delay -= Dt;
        Countdown = FMath::Max(0, FMath::CeilToInt(Delay));
        if (Delay <= 0.f) for (auto* P : Players) if (Wave > 0 && Wave <= 3 && !P->Choice(Wave)) P->GrantBlessing(Wave, 1);
    }
    float Front = -BIG_NUMBER;
    for (const auto* P : Players) if (!P->bDead) Front = FMath::Max(Front, (float)P->GetActorLocation().X);
    Enemies.RemoveAll([](const auto& E) { return !E.IsValid() || !E->IsAlive(); });

    // one that is far from everybody would leave the team hunting an empty street: bring it back into the fight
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
    if (Pending > 0 && SpawnDelay <= 0.f && Enemies.Num() < FMath::Min(7, 2 + Stop().Level + Players.Num()))
    {
        if (SpawnOnMarch(Players)) --Pending;
        SpawnDelay = .7f;
    }
    Left = Pending + Enemies.Num();
    if (Left || Front < Stop().At.X - 150.f) return;

    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT march_step=%d done players=%d"), Step, Players.Num());
    Multi_Flare(Stop().At + FVector(0, 0, 120), true);
    if (Step == Stops().Num() - 1)
    {
        bFinale = true;
        Wave = 3;
        SpawnIndex = 0;
        Delay = 5.f;
        Countdown = 5;
        ForceNetUpdate();
        return;
    }
    // after the market, the inner gate and the square: a blessing
    const int32 Gift = Step == 2 ? 1 : Step == 4 ? 2 : Step == 5 ? 3 : 0;
    if (Gift)
    {
        for (auto* P : Players) if (Wave > 0 && !P->Choice(Wave)) P->GrantBlessing(Wave, 1);
        Wave = Gift;
        Delay = 12.f;
        Countdown = 12;
    }
    ++Step;
    ShowStep();
    // One clean tell for the whole party before the market fills up.
    Pending = Stop().Foes;
    bLaneSafe = false;
    if (Step == 2)
        for (TActorIterator<AFBMarketBell> It(GetWorld()); It; ++It)
            if (It->Saved())
            {
                bLaneSafe = true;
                Pending -= 2;
                break;
            }
    if (Step != 1) Pending += (Players.Num() - 1) * FMath::Min(3, Stop().Foes);
    Left = Pending;
    SpawnIndex = 0;
    SpawnDelay = .5f;
    for (auto* P : Players)
    {
        if (!P->bDead) P->Health = FMath::Min(P->MaxHealth, P->Health + 25.f);
        P->Sparks = FMath::Max(50, P->Sparks);
    }
    ForceNetUpdate();
}
