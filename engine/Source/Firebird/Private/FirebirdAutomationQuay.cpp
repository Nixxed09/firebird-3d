// The actual solo bookmark. Walk with the pawn's normal acceleration and collision.
#include "FirebirdAutomation.h"
#include "FirebirdCharacter.h"
#include "FBHall.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

void UFirebirdAutomation::TickQuay(AFirebirdCharacter* P, AFBHall* Hall)
{
    const FVector Here = P->GetActorLocation();
    if (TotalT > 19.f || P->bDead || !Hall->QuayAvailable())
    {
        Proof(TEXT("quay_exit"), false, FString::Printf(TEXT("stage=%d at %s"), Stage, *Here.ToCompactString()));
        Finish();
        return;
    }
    auto Blocked = [&]()
    {
        FHitResult Hit;
        return GetWorld()->SweepSingleByChannel(Hit, FVector(-6840,-2620,-287), FVector(-4950,-2620,-287),
            FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(34.f, 92.f),
            FCollisionQueryParams(SCENE_QUERY_STAT(QuayPath), false, P));
    };
    if (Stage == 0)
    {
        if (StageT < .5f) return;
        Proof(TEXT("quay_raised"), Hall->bMarch && Hall->Step == 3 && Hall->QuayRelease < 0.f &&
            P->WeaponKind() == 0 && P->Drum == 6 && Blocked(), Here.ToCompactString());
        Shot(TEXT("01-freight"));
        Next(1);
        return;
    }
    if (Stage == 1)
    {
        for (TActorIterator<AActor> It(GetWorld()); It; ++It)
            if (It->ActorHasTag(TEXT("QuayPin")) && It->GetActorLocation().X < -6000)
            {
                AimAt(P, It->GetActorLocation());
                P->Input.bAimHeld = true;
                if (StageT > .5f)
                {
                    Shot(TEXT("02-lock"));
                    P->Input.bFirePressed = true;
                    Next(2);
                }
                return;
            }
        return;
    }
    if (Stage == 2)
    {
        AimAt(P, FVector(-5900,-2620,30));
        if (StageT > .82f && !Shots.Contains(TEXT("03-falling")))
        {
            Shot(TEXT("03-falling"));
            Proof(TEXT("quay_shot"), Hall->QuayRelease >= 0.f && !Hall->bQuayDown && P->Drum == 5,
                FString::Printf(TEXT("rounds=%d release=%.2f"), P->Drum, Hall->QuayRelease));
        }
        if (!Hall->bQuayDown) return;
        Proof(TEXT("quay_seated"), !Blocked() && StageT > 1.5f && StageT < 2.f,
            FString::Printf(TEXT("clear at %.2fs"), StageT));
        Shot(TEXT("04-crossing"));
        Next(3);
        return;
    }
    const FVector2D Route[] = {{-6820,-2960}, {-6800,-2620}, {-4990,-2620}, {-4990,-2940},
                               {-4610,-2930}, {-4610,-1830}, {-4200,-1790}};
    const int32 Index = Stage - 3;
    const FVector2D To = Route[Index] - FVector2D(Here);
    if (Index == 2 && Here.X > -5900 && !Shots.Contains(TEXT("05-deck")))
    {
        FHitResult Below;
        GetWorld()->LineTraceSingleByChannel(Below, Here, Here - FVector(0,0,130), ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(QuayFloor), false, P));
        Proof(TEXT("quay_deck"), Below.GetActor() && Below.GetActor()->ActorHasTag(TEXT("QuayEast"))
            && P->GetCharacterMovement()->IsMovingOnGround(), Here.ToCompactString());
        Shot(TEXT("05-deck"));
    }
    if (To.Size() < 46.f)
    {
        if (Index + 1 == UE_ARRAY_COUNT(Route))
        {
            Proof(TEXT("quay_exit"), Here.Z > 80 && P->Drum == 5 && Hall->bQuayDown, Here.ToCompactString());
            Shot(TEXT("06-quay"));
            Finish();
            return;
        }
        Next(Stage + 1);
        return;
    }
    const bool Climb = Index == 5;
    AimAt(P, Here + (Climb ? FVector(0,1200,250) : FVector(1200,0,50)));
    const FVector2D Move = To / FMath::Max(145., To.Size());
    P->Input.Move = Climb ? FVector2D(-Move.X, Move.Y) : FVector2D(Move.Y, Move.X);
}
