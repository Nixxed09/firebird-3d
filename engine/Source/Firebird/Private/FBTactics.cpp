#include "FBTactics.h"
#include "Hollow.h"
#include "FBBellkeeper.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "EngineUtils.h"
#include "NavigationData.h"
#include "NavigationSystem.h"

FBox AFBNavGround::Next(ForceInit);

UFBTactics* UFBTactics::Get(const UObject* Context)
{
    const UWorld* W = Context ? Context->GetWorld() : nullptr;
    return W ? W->GetSubsystem<UFBTactics>() : nullptr;
}

// ---------------------------------------------------------------- the squad
// Loaded when first met, a new kind froze the match for a fifth of a second, on the host and on guests.
void UFBTactics::OnWorldBeginPlay(UWorld& InWorld)
{
    Super::OnWorldBeginPlay(InWorld);
    const double Began = FPlatformTime::Seconds();
    auto Keep = [this](const FString& Path) { if (UObject* O = LoadObject<UObject>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet)) Warm.Add(O); };
    const TCHAR* Kinds[][2] = { { TEXT("SK_FB_Husk"), TEXT("Husk") }, { TEXT("SK_FB_Risen"), TEXT("Risen") }, { TEXT("SK_FB_ClockHound"), TEXT("ClockHound") }, { TEXT("SK_FB_Keeper"), TEXT("Keeper") }, { TEXT("SK_FB_Titan"), TEXT("Titan") } };
    for (const auto& K : Kinds)
    {
        Keep(FString::Printf(TEXT("/Game/Firebird/BadGuys/%s.%s"), K[0], K[0]));
        for (const TCHAR* N : { TEXT("Idle"), TEXT("Fwd"), TEXT("Back"), TEXT("Left"), TEXT("Right"), TEXT("Brace"), TEXT("Windup"), TEXT("Throw"), TEXT("Slam"), TEXT("Impact"), TEXT("Cracked"), TEXT("Release"), TEXT("Fall") })
        {
            // only giants slam the ground and take a landing; the others never had those clips
            const bool bGiantMove = !FCString::Strcmp(N, TEXT("Slam")) || !FCString::Strcmp(N, TEXT("Impact"));
            if (bGiantMove && FCString::Strcmp(K[1], TEXT("Titan"))) continue;
            Keep(FString::Printf(TEXT("/Game/Firebird/BadGuys/Clips/A_%s_%s.A_%s_%s"), K[1], N, K[1], N));
        }
    }
    if (AHollow::MenMade())
        for (const TCHAR* Who : { TEXT("Torchman"), TEXT("Warden") })
        {
            Keep(FString::Printf(TEXT("/Game/FirebirdMen/SK_FB_%s.SK_FB_%s"), Who, Who));
            for (const TCHAR* N : { TEXT("Idle"), TEXT("Fwd"), TEXT("Back"), TEXT("Left"), TEXT("Right"), TEXT("Brace"), TEXT("Windup"), TEXT("Throw"), TEXT("Cracked"), TEXT("Release"), TEXT("Fall") })
                Keep(FString::Printf(TEXT("/Game/FirebirdMen/Clips/A_%s_%s.A_%s_%s"), Who, N, Who, N));
        }
    if (AHollow::PeopleMade())
        for (const TCHAR* Who : { TEXT("Titan"), TEXT("Officer"), TEXT("Risen"), TEXT("Firebird") })
        {
            Keep(FString::Printf(TEXT("/Game/FirebirdMen/SK_FB_%s.SK_FB_%s"), Who, Who));
            for (const TCHAR* N : { TEXT("Idle"), TEXT("Fwd"), TEXT("Back"), TEXT("Left"), TEXT("Right"), TEXT("Brace"), TEXT("Windup"), TEXT("Throw"), TEXT("Slam"), TEXT("Impact"), TEXT("Cracked"), TEXT("Release"), TEXT("Fall") })
                Keep(FString::Printf(TEXT("/Game/FirebirdMen/Clips/A_%s_%s.A_%s_%s"), Who, N, Who, N));
        }
    Keep(TEXT("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Small_Simple.NS_Fire_Small_Simple"));
    UE_LOG(LogFirebird, Display, TEXT("FB_ART bad guys ready: %d assets in %.2f s"), Warm.Num(), FPlatformTime::Seconds() - Began);
}

void UFBTactics::Join(AHollow* H)
{
    Members.AddUnique(H);
    Reach(H->GetActorLocation());
}

void UFBTactics::Leave(AHollow* H)
{
    Drop(H);
    Members.Remove(H);
}

const TArray<TWeakObjectPtr<AHollow>>& UFBTactics::Squad()
{
    Members.RemoveAll([](const auto& M) { return !M.IsValid() || !M->IsAlive(); });
    return Members;
}

int32 UFBTactics::Fighters()
{
    int32 N = 0;
    for (const auto& M : Squad()) if (M->State != EHollowState::Idle && !M->IsA<AFBBellkeeper>()) ++N;
    return N;
}

int32 UFBTactics::Doing(EFBTactic Tactic, const AHollow* Except)
{
    int32 N = 0;
    for (const auto& M : Squad()) if (M.Get() != Except && M->State != EHollowState::Idle && M->Tactic == Tactic) ++N;
    return N;
}

FFBKnown* UFBTactics::Know(AFirebirdCharacter* P)
{
    if (FFBKnown* K = Known.FindByPredicate([P](const FFBKnown& K) { return K.Who == P; })) return K;
    FFBKnown& K = Known.AddDefaulted_GetRef();
    K.Who = P;
    K.At = P->GetActorLocation();
    K.Shots = P->GetBodyShotSerial();
    return &K;
}

void UFBTactics::Saw(AFirebirdCharacter* P)
{
    FFBKnown* K = Know(P);
    K->At = P->GetActorLocation();
    K->Velocity = P->GetVelocity();
    K->SeenAt = GetWorld()->GetTimeSeconds();
}

// once a frame, whoever asks first: gunfire tells everyone where you are
void UFBTactics::Listen()
{
    if (HeardFrame == GFrameCounter) return;
    HeardFrame = GFrameCounter;
    Known.RemoveAll([](const FFBKnown& K) { return !K.Who.IsValid(); });
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        FFBKnown* K = Know(*It);
        if (It->GetBodyShotSerial() == K->Shots) continue;
        K->Shots = It->GetBodyShotSerial();
        K->HeardAt = GetWorld()->GetTimeSeconds();
        K->At = It->GetActorLocation();
    }
}

FFBKnown* UFBTactics::Quarry(const AHollow* H)
{
    Listen();
    FFBKnown* Best = nullptr;
    double BestScore = BIG_NUMBER;
    const double Now = GetWorld()->GetTimeSeconds();
    for (FFBKnown& K : Known)
    {
        if (!K.Who.IsValid() || K.Who->bDead) continue;
        // near and recently seen first; a stale trail is worth a longer walk to a fresh one
        const double Score = FVector::Dist(K.At, H->GetActorLocation()) + 120. * FMath::Min(Now - FMath::Max(K.SeenAt, K.HeardAt), 8.);
        if (Score < BestScore) { BestScore = Score; Best = &K; }
    }
    return Best;
}

int32 UFBTactics::Attacking()
{
    const double Now = GetWorld()->GetTimeSeconds();
    Turns.RemoveAll([Now](const FTurn& T) { return !T.Who.IsValid() || !T.Who->IsAlive() || T.Until < Now; });
    return Turns.Num();
}

bool UFBTactics::Claim(AHollow* H, float Seconds)
{
    const double Now = GetWorld()->GetTimeSeconds();
    int32 Players = 0;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) Players += !It->bDead;
    const int32 Most = 1 + FMath::Clamp(H->Skill, 0, 2) + FMath::Max(0, Players - 1);
    if (Now < NextTurnAt || Attacking() >= Most) return false;
    Turns.Add({ H, Now + Seconds });
    NextTurnAt = Now + FMath::FRandRange(.22f, .45f) - .05f * H->Skill;
    MostAttacking = FMath::Max(MostAttacking, Turns.Num());
    return true;
}

void UFBTactics::Drop(AHollow* H) { Turns.RemoveAll([H](const FTurn& T) { return T.Who == H; }); }

// ---------------------------------------------------------------- the ground
void UFBTactics::Reach(const FVector& At)
{
    if (Floor && Floor->Box.IsInside(FBox::BuildAABB(At, FVector(1200, 1200, 150)))) return;
    auto* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
    if (!Nav) return;
    const FBox Here = FBox::BuildAABB(At, FVector(4000, 4000, 900));
    if (Floor)
    {
        Floor->Box += Here;
        Nav->OnNavigationBoundsUpdated(Floor);
    }
    else
    {
        AFBNavGround::Next = Here;
        FActorSpawnParameters Args;
        Args.ObjectFlags |= RF_Transient;
        Floor = GetWorld()->SpawnActor<AFBNavGround>(AFBNavGround::StaticClass(), FTransform::Identity, Args);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_NAV ground %s"), Floor ? *Floor->Box.ToString() : TEXT("missing"));
}

static const ANavigationData* NavOf(const UWorld* W)
{
    auto* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(W);
    return Nav ? Nav->GetDefaultNavDataInstance() : nullptr;
}

bool UFBTactics::Ready() const { return NavOf(GetWorld()) != nullptr; }

bool UFBTactics::Ground(FVector& At, float Wide) const
{
    const ANavigationData* Data = NavOf(GetWorld());
    FNavLocation Spot;
    if (!Data || !Data->ProjectPoint(At, Spot, FVector(Wide, Wide, 260.f))) return false;
    At = Spot.Location;
    return true;
}

bool UFBTactics::Straight(const FVector& From, const FVector& To) const
{
    const ANavigationData* Data = NavOf(GetWorld());
    FVector A = From, B = To, Stop;
    return Data && Ground(A, 80.f) && Ground(B, 80.f) && FMath::Abs(A.Z - B.Z) < 60.f && !Data->Raycast(A, B, Stop, nullptr);
}

bool UFBTactics::Route(const FVector& From, const FVector& To, TArray<FVector>& Out, bool* bWhole) const
{
    Out.Reset();
    const ANavigationData* Data = NavOf(GetWorld());
    FVector A = From, B = To;
    if (!Data || !Ground(A, 200.f) || !Ground(B, 300.f)) return false;
    FPathFindingQuery Query(this, *Data, A, B);
    Query.SetAllowPartialPaths(true);
    const FPathFindingResult Result = Data->FindPath(Data->GetConfig(), Query);
    if (!Result.IsSuccessful() || !Result.Path.IsValid()) return false;
    for (const FNavPathPoint& P : Result.Path->GetPathPoints()) Out.Add(P.Location);
    if (bWhole) *bWhole = !Result.Path->IsPartial();
    return Out.Num() > 1;
}

bool UFBTactics::Blocked(const FVector& From, const FVector& To) const
{
    FHitResult Hit;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(FBTactics), false);
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
    for (const auto& M : Members) if (M.IsValid()) Q.AddIgnoredActor(M.Get());
    return GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_WorldStatic, Q);
}

bool UFBTactics::Taken(const FVector& At, const AHollow* Except, float Gap) const
{
    for (const auto& M : Members)
        if (M.IsValid() && M.Get() != Except && M->IsAlive()
            && (FVector::Dist2D(M->GetActorLocation(), At) < Gap || (M->HasSpot() && FVector::Dist2D(M->Spot, At) < Gap))) return true;
    return false;
}

bool UFBTactics::FindCover(AHollow* H, const FVector& Threat, FVector& Out)
{
    const FVector Me = H->GetActorLocation(), Eye = Threat + FVector(0, 0, 55);
    float Best = -BIG_NUMBER;
    const float Turn = FMath::FRand() * TWO_PI;
    for (int32 I = 0; I < 30; ++I)
    {
        const float Far = I < 10 ? 260.f : I < 20 ? 520.f : 850.f;
        const float A = Turn + TWO_PI * (I % 10) / 10.f + I * .21f;
        FVector Spot = Me + FVector(FMath::Cos(A), FMath::Sin(A), 0) * Far;
        if (!Ground(Spot, 60.f)) continue;
        const float ToThreat = FVector::Dist2D(Spot, Threat);
        if (ToThreat < 420.f || ToThreat > 2300.f || Taken(Spot, H, 170.f)) continue;
        // hidden standing is best; hidden once it braces low will do
        if (!Blocked(Eye, Spot + FVector(0, 0, 95))) continue;
        const bool bTall = Blocked(Eye, Spot + FVector(0, 0, 165));
        // a step to the side must open the view, or it is a dead end and not a firing place
        const FVector Side = FVector::CrossProduct((Threat - Spot).GetSafeNormal2D(), FVector::UpVector);
        bool bPeek = !bTall;
        for (float S : { -190.f, 190.f })
        {
            FVector Step = Spot + Side * S;
            if (!bPeek && Ground(Step, 50.f) && !Blocked(Eye, Step + FVector(0, 0, 140))) bPeek = true;
        }
        const float Score = (bTall ? 260.f : 0.f) + (bPeek ? 420.f : 0.f) - Far * .7f - FMath::Abs(ToThreat - 950.f) * .35f + FMath::FRand() * 120.f;
        if (Score > Best) { Best = Score; Out = Spot; }
    }
    return Best > -BIG_NUMBER;
}

bool UFBTactics::FindFlank(AHollow* H, const FVector& Threat, const FVector& Facing, FVector& Out)
{
    // the side it is already nearer to, unless a friend is taking that side
    const FVector Front = Facing.GetSafeNormal2D();
    const FVector Right = FVector::CrossProduct(FVector::UpVector, Front);
    const FVector Mine = (H->GetActorLocation() - Threat).GetSafeNormal2D();
    float Side = FVector::DotProduct(Mine, Right) >= 0 ? 1.f : -1.f;
    for (const auto& M : Members)
        if (M.IsValid() && M.Get() != H && M->IsAlive() && M->Tactic == EFBTactic::Flank && M->HasSpot()
            && FVector::DotProduct(M->Spot - Threat, Right) * Side > 0) { Side = -Side; break; }
    for (int32 Try = 0; Try < 2; ++Try, Side = -Side)
        for (float Angle : { 105.f, 80.f, 130.f })
            for (float Far : { 780.f, 560.f })
            {
                FVector Spot = Threat + Front.RotateAngleAxis(Angle * Side, FVector::UpVector) * Far;
                if (!Ground(Spot, 120.f) || Taken(Spot, H, 220.f) || Blocked(Threat + FVector(0, 0, 55), Spot + FVector(0, 0, 140))) continue;
                Out = Spot;
                return true;
            }
    return false;
}
