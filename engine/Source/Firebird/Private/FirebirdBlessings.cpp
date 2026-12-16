#include "FirebirdCharacter.h"
#include "Firebird.h"
#include "FBHall.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "Hollow.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"

namespace
{
    float HallClock(UWorld* World)
    {
        const auto* Clock = World->GetGameState();
        return Clock ? Clock->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
    }
    constexpr float BellReach = 950.f;
    FVector ToneDirection(FRotator Aim, int32 Tone)
    {
        Aim.Yaw += Tone * 7.f;
        return Aim.Vector();
    }
}

void AFirebirdCharacter::Server_Blessing_Implementation(int32 Wave, int32 Kind)
{
    const auto* Hall = AFBHall::Get(GetWorld());
    if (Hall && Hall->OffersBlessing() && Wave == Hall->Wave)
        GrantBlessing(Wave,Kind);
}

void AFirebirdCharacter::GrantBlessing(int32 Wave, int32 Kind)
{
    if (!HasAuthority() || Wave < 1 || Wave > 3 || Kind < 1 || Kind > 3 || Choice(Wave)) return;
    Blessings |= Kind << (2*(Wave-1));
    ForceNetUpdate();
    UE_LOG(LogFirebird,Display,TEXT("FB_BLESSING P%d wave=%d choice=%d rank=%d"),PlayerIndex+1,Wave,Kind,Rank(Kind));
}

float AFirebirdCharacter::BellRemaining() const
{
    return FMath::Max(0.f,BellReadyAt - HallClock(GetWorld()));
}

void AFirebirdCharacter::Server_RingBell_Implementation(FRotator Aim)
{
    const auto* Hall = AFBHall::Get(GetWorld());
    if (!Hall || Hall->Competitive() || Hall->Winner >= 0 || Hall->bWaiting || Hall->Countdown ||
        !Hall->Wave || bDead || BellRemaining() > 0.f) return;
    BellReadyAt = HallClock(GetWorld()) + BellDuration();
    const FVector Origin = GetPawnViewLocation();
    // Aim comes with the call, like a shot: the host hears where a guest looks a moment later than it hears the bell
    FCollisionQueryParams Query(SCENE_QUERY_STAT(BellChime),false,this);
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) Query.AddIgnoredActor(*It);
    FCollisionObjectQueryParams Solids;
    Solids.AddObjectTypesToQuery(ECC_WorldStatic);
    Solids.AddObjectTypesToQuery(ECC_WorldDynamic);
    TMap<AHollow*,int32> Contacts;
    for (int32 Tone=-3; Tone<=3; ++Tone)
    {
        FVector End = Origin + ToneDirection(Aim,Tone)*BellReach;
        FHitResult Wall,ToneHit;
        if (GetWorld()->LineTraceSingleByObjectType(Wall,Origin,End,Solids,Query)) End = Wall.ImpactPoint;
        if (GetWorld()->SweepSingleByObjectType(ToneHit,Origin,End,FQuat::Identity,
            FCollisionObjectQueryParams(ECC_Pawn),FCollisionShape::MakeSphere(31.f),Query))
            if (auto* H = Cast<AHollow>(ToneHit.GetActor()); H && H->IsAlive() && !H->IsCracked())
                ++Contacts.FindOrAdd(H);
    }
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT bell P%d hollows=%d"), PlayerIndex + 1, Contacts.Num());
    // One reaction per Hollow. Leave a cracked shell intact for a rescue.
    for (const auto& Pair : Contacts)
    {
        const float Force = 18.f + 4.f*FMath::Min(3,Pair.Value-1);
        const float Power = FMath::Min(Force,Pair.Key->Hp-1.f);
        if (Power <= 0) continue;
        Pair.Key->TakeHit(Power,Aim.Vector(),false,this);
        ++BellHits;
    }
    if (Contacts.Num())
    {
        // Even when the caster is empty, a hit buys one more chance at a rescue.
        if (Sparks <= 0) Sparks = 3;
        Client_HitConfirm(false);
    }
    Multi_Bell(Origin,Aim);
    ForceNetUpdate();
    UE_LOG(LogFirebird,Display,TEXT("FB_BELL P%d contacts=%d recovery=%.1f"),PlayerIndex+1,Contacts.Num(),BellDuration());
}

void AFirebirdCharacter::Multi_Bell_Implementation(FVector_NetQuantize Origin, FRotator Aim)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    if (IsLocallyControlled()) BellAnim=1.f;
    const FVector Start = FVector(Origin) - Aim.RotateVector(FVector(-48,21,12));
    FB::Sound(this,TEXT("release"),Start,.6f,.74f);
    FB::Sound(this,TEXT("caster_close"),Start,.65f,1.35f);
    for (int32 Tone=-3; Tone<=3; ++Tone)
    {
        const FVector D = ToneDirection(Aim,Tone);
        AFBFx::Spawn(GetWorld(),Start+D*50,D.Rotation(),FVector(48,3,3),
            Tone%2 ? FB::Aether : FB::Amber,4.f,.24f,0.f,0.f,D*3300.f,0.f);
    }
    AFBFx::Resonance(GetWorld(),Start+Aim.Vector()*135.f,FB::Aether,230.f,.34f,
        FRotator(90.f+Aim.Pitch,Aim.Yaw,0));
}
