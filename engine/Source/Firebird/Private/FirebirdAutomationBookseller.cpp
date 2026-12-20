#include "FirebirdAutomation.h"
#include "FBMarketBell.h"
#include "FBHall.h"
#include "FBHound.h"
#include "FirebirdCharacter.h"
#include "EngineUtils.h"

// Same spawn, movement, weapon trace and enemy as the playable shortcut.
void UFirebirdAutomation::TickBookseller(AFirebirdCharacter* P)
{
    P->Input = FFirebirdInput();
    auto* Hall = AFBHall::Get(GetWorld());
    TActorIterator<AFBMarketBell> Bell(GetWorld());
    if (TotalT > 25.f || P->bDead)
    {
        Proof(TEXT("crossing_timeout"), false, FString::Printf(TEXT("stage %d at %s ammo %d hits %d"), Stage,
            *P->GetActorLocation().ToCompactString(), P->Drum, Bell ? Bell->RoundsHit : -1));
        Finish();
        return;
    }
    if (!Hall || Hall->bWaiting || !Bell) return;
    AFBHound* H = nullptr;
    for (TActorIterator<AFBHound> It(GetWorld()); It; ++It)
        if (It->IsAlive()) { H = *It; break; }

    const FVector DownStreet(-10000,-185,150);
    switch (Stage)
    {
    case 0:
        AimAt(P,DownStreet);
        if (P->GetActorLocation().X < -11300) P->Input.Move.Y = .8f;
        else
        {
            Proof(TEXT("bookseller"), Hall->Step==1 && Bell->Dressing==9 && P->Drum==6,
                FString::Printf(TEXT("step %d, %d props"), Hall->Step, Bell->Dressing));
            Shot(TEXT("01-stall"));
            Next(1);
        }
        break;
    case 1:
        AimAt(P,Bell->AimPoint());
        P->Input.bAimHeld = true;
        if (StageT > .25f) { P->Input.bFirePressed = true; Next(2); }
        break;
    case 2:
        AimAt(P,Bell->AimPoint());
        if (StageT > .15f)
        {
            Proof(TEXT("early_toll"), P->Drum == 5 && Bell->RoundsHit == 1 && !Bell->Saved(), Bell->AimPoint().ToCompactString());
            Shot(TEXT("02-bronze"));
            Next(3);
        }
        break;
    case 3:
        AimAt(P,Bell->AimPoint());
        if (H && H->State == EHollowState::Windup && H->WindupT >= .18f)
        {
            Shot(TEXT("03-blue"));
            P->Input.bFirePressed = true;
            Next(4);
        }
        break;
    case 4:
        if (H) AimAt(P,H->GetActorLocation());
        if (StageT > .20f)
        {
            Proof(TEXT("warning"), P->Drum==4 && Bell->RoundsHit==2 && Bell->Saved() && H && H->IsCracked(),
                FString::Printf(TEXT("drum %d, hits %d"), P->Drum, Bell->RoundsHit));
            Shot(TEXT("04-open"));
            Next(5);
        }
        break;
    case 5:
        if (H)
        {
            AimAt(P,H->GetActorLocation());
            if (P->ReleaseTarget() == H) P->Input.bFist = true;
            else P->Input.Move.Y = 1.f;
        }
        else
        {
            AimAt(P,DownStreet);
            if (Hall->Step == 1) P->Input.Move.Y=.8f;
            else
            {
                Proof(TEXT("book_route"), P->HallScore>0 && P->Health==P->MaxHealth && Hall->Step==2 &&
                    Hall->bLaneSafe && Hall->Left==5, FString::Printf(TEXT("step %d score %d left %d"), Hall->Step, P->HallScore, Hall->Left));
                Next(6);
            }
        }
        break;
    case 6:
        AimAt(P, FVector(-10220,600,208));
        if (StageT>.55f) { Shot(TEXT("05-red-shop")); Next(7); }
        break;
    default:
    {
        // Follow the physical flank from the lane, through the shop, around
        // the stair foot and back over the arch. No teleports or test floors.
        static const FVector Trail[] = {
            {-10210,-154,0}, {-10210,740,0}, {-10115,1180,0}, {-10115,1710,0},
            {-9340,1710,0}, {-9340,1510,0}, {-10220,1510,401}, {-10220,416,401},
            {-10425,407,401}
        };
        const FVector Here = P->GetActorLocation();
        const int32 I = Stage - 7;
        if (I < int32(UE_ARRAY_COUNT(Trail)))
        {
            const FVector To = Trail[I] - Here;
            AimAt(P, FVector(Trail[I].X, Trail[I].Y, Here.Z+48));
            if (To.Size2D() < 34.)
            {
                if (I==3) Shot(TEXT("06-rear-lane"));
                if (I==6)
                {
                    BeforeDelivery = P->Sparks;
                    Shot(TEXT("07-gallery"));
                }
                Next(Stage+1);
            }
            else P->Input.Move.Y = FMath::Clamp(float(To.Size2D()/215.),.27f,1.f);
        }
        else
        {
            AimAt(P,FVector(-10616,395,508));
            if (StageT < .45f) return;
            Proof(TEXT("desk"), Bell->Delivered() && Here.Z > 460. && P->Sparks == BeforeDelivery + 12,
                FString::Printf(TEXT("%s sparks %d to %d"), *Here.ToCompactString(), BeforeDelivery, P->Sparks));
            Shot(TEXT("08-delivery"));
            Finish();
        }
        break;
    }
    }
}
