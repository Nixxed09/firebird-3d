#include "FirebirdAutomation.h"
#include "FirebirdCharacter.h"
#include "FBHound.h"
#include "FBMoment.h"
#include "FBFx.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#if WITH_EDITOR
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshModel.h"
#include "ShaderCompiler.h"
#endif

// One round through normal input. Hold the subject broadside until the
// shot to make the affected joint, mechanism and first stride repeatable.
void UFirebirdAutomation::TickMarket(AFirebirdCharacter* P, float Dt)
{
    FFirebirdInput& I = P->Input;
    I = FFirebirdInput();
    const FVector Table(-10865, -345, 82);
    auto At = [&](float T) { return StageT >= T && StageT < T + Dt; };
    if (Stage == 0)
    {
        if (StageT <= Dt * 1.5f)
        {
#if WITH_EDITOR
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
            const bool bApplied = FBMoment::ApplySpec(P, TEXT("market_hound"), false);
            for (TActorIterator<AFBHound> It(GetWorld()); It; ++It)
                if (It->ActorHasTag(TEXT("FBMarketHound"))) MarketHound = *It;
            Proof(TEXT("bookmark"), bApplied && MarketHound.IsValid(), TEXT("market_hound"));
            int32 Count = 0;
            for (TActorIterator<AActor> It(GetWorld()); It; ++It)
                if (It->ActorHasTag(TEXT("FB_Breakfast")))
                    if (const auto* Root = Cast<UPrimitiveComponent>(It->GetRootComponent()); Root && !Root->IsCollisionEnabled()) ++Count;
            Proof(TEXT("market_dressing"), Count == 22, FString::Printf(TEXT("%d props"), Count));
        }
        AimAt(P, Table);
        if (At(2.3f)) Shot(TEXT("01-dawn"));
        if (StageT > 2.7f) Next(1);
        return;
    }
    AFBHound* H = MarketHound.Get();
    if (!H || !H->IsAlive() || TotalT > 16.f)
    {
        Proof(TEXT("charge"), false, TEXT("subject missing or timed out"));
        Finish();
        return;
    }
    auto* M = H->GetMesh();
    if (Stage == 1)
    {
        const FVector Right = M->GetBoneLocation(TEXT("fore_upper_R"));
        const FVector Left = M->GetBoneLocation(TEXT("fore_upper_L"));
        const FVector Eye = P->GetActorLocation();
        const bool bRight = FVector::DistSquared(Eye, Right) < FVector::DistSquared(Eye, Left);
        NearForeleg = bRight ? TEXT("fore_upper_R") : TEXT("fore_upper_L");
        const FVector Knee = M->GetBoneLocation(bRight ? TEXT("fore_lower_R") : TEXT("fore_lower_L"));
        const FVector Leg = FMath::Lerp(bRight ? Right : Left, Knee, .65);
        AimAt(P, FMath::Lerp(Table, Leg, FMath::SmoothStep(0.f, .72f, StageT)));
        if (At(.8f)) Shot(TEXT("02-ready"));
        I.bAimHeld = StageT > .9f;
        if (StageT > 1.55f)
        {
            I.bFirePressed = true;
            H->bHoldFire = true;
            H->GetCharacterMovement()->DisableMovement();
            Next(2);
        }
        return;
    }
    if (Stage == 2)
    {
        for (TActorIterator<AFBFx> It(GetWorld()); It; ++It)
            if (It->HasBounced() && It->GetActorLocation().Z < 20.f) bPaving = true;
        I.bAimHeld = StageT < .42f;
        if (At(.07f)) Shot(TEXT("03-contact"));
        if (At(.23f)) Shot(TEXT("04-paving"));
        if (StageT > .7f)
        {
            Proof(TEXT("sixgun_leg"), P->Drum == 5 && H->DamagedJoint() == NearForeleg && H->ImpactMarkCount() == 1,
                FString::Printf(TEXT("drum=%d hp=%.1f joint=%s"), P->Drum, H->Hp, *H->DamagedJoint().ToString()));
            Proof(TEXT("paving_skip"), bPaving, TEXT("bounced within 20 cm of street"));
            FLinearColor Seat = FLinearColor::Black, Turn = FLinearColor::Black, Dent = FLinearColor::Black;
            float Radius = 0.f;
            for (int32 Slot = 0; Slot < M->GetNumMaterials(); ++Slot)
                if (auto* Mat = Cast<UMaterialInstanceDynamic>(M->GetMaterial(Slot)))
                    if (Mat->GetVectorParameterValue(FName(TEXT("GearSeat")), Seat) &&
                        Mat->GetVectorParameterValue(FName(TEXT("GearY")), Turn) &&
                        Mat->GetVectorParameterValue(FName(TEXT("ImpactA")), Dent) &&
                        Mat->GetScalarParameterValue(FName(TEXT("GearRadius")), Radius)) break;
            Proof(TEXT("gear"), FMath::IsNearlyEqual(FVector(Turn.R, Turn.G, Turn.B).Size(), .2846, .015),
                FString::Printf(TEXT("seat %s turn %s"), *Seat.ToString(), *Turn.ToString()));
#if WITH_EDITOR
            // A valid material parameter can still miss all of the real
            // vertices after a reimport. Check the authored rim and plate.
            int32 Rim = 0, Plate = 0;
            const auto* Model = M->GetSkeletalMeshAsset()->GetImportedModel();
            if (Model && Model->LODModels.Num())
                for (const auto& Section : Model->LODModels[0].Sections)
                    for (const auto& V : Section.SoftVertices)
                    {
                        const FVector Rest(V.Position);
                        const FVector Rel = Rest - FVector(Seat.R, Seat.G, Seat.B);
                        const double R = FVector2D(Rel.Y, Rel.Z).Size();
                        const double Face = FMath::Abs(Rel.X * FMath::Sign(Seat.R) - 1.6);
                        if (FMath::Abs(Face - .5) < .025 && R > .67 * Radius && R < Radius + .05) ++Rim;
                        if (FVector::DistSquared(Rest, FVector(Dent.R, Dent.G, Dent.B)) < 36.) ++Plate;
                    }
            Proof(TEXT("mesh_contact"), Rim >= 88 && Plate > 0,
                FString::Printf(TEXT("%d rim vertices, %d near dent"), Rim, Plate));
#endif
            H->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
            H->bHoldFire = false;
            H->Alert();
            Next(3);
        }
        return;
    }
    AimAt(P, H->GetActorLocation());
    if (H->State == EHollowState::Windup && H->WindupT > AFBHound::LockAt + .05f)
    {
        I.Move.X = 1.f;
        if (!bDashedB)
        {
            const auto* Anim = Cast<UFBHollowAnim>(M->GetAnimInstance());
            Proof(TEXT("guard_pose"), Anim && Anim->Pose.GuardUpper == H->DamagedJoint()
                && FMath::Abs(Anim->Pose.GuardBend) > 6.f && FMath::Abs(Anim->Pose.GuardRoll) > 3.f,
                Anim ? FString::Printf(TEXT("bend %.1f roll %.1f"), Anim->Pose.GuardBend, Anim->Pose.GuardRoll) : TEXT("no animation"));
            Shot(TEXT("05-brace"));
            I.bDash = true;
            bDashedB = true;
        }
    }
    const float Speed = H->GetVelocity().Size2D();
    if (!bCharged && Speed > 950.f)
    {
        bCharged = true;
        Shot(TEXT("06-charge"));
        Proof(TEXT("reduced_thrust"), FMath::IsNearlyEqual(Speed, 1320.f, 15.f), FString::Printf(TEXT("%.1f cm/s"), Speed));
    }
    if (H->IsCracked())
    {
        Shot(TEXT("07-skid"));
        Proof(TEXT("charge"), bCharged && bDashedB && H->Hp > H->CrackBelow && P->Health == P->MaxHealth, TEXT("dodge after lock and miss"));
        Finish();
    }
}
