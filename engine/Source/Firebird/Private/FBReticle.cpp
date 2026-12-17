// The reticle and everything that sits round it: the circle, the reload arc, the hit ticks, the damage numbers.
// It has its own file so the rest of the HUD can be restyled without touching it. Phoenix asked for: modern, round,
// thin, see-through, and out of the way of what you are shooting at.
#include "FirebirdHUD.h"
#include "FBHudStyle.h"
#include "FirebirdCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "GameFramework/PlayerController.h"
#include "GlobalRenderResources.h"

// A line through these points, Wide pixels across, its edges fading out over Soft more.
static void FBRibbon(UCanvas* Canvas, TConstArrayView<FVector2D> Pts, float Wide, float Soft, const FLinearColor& C)
{
    if (Pts.Num() < 2 || C.A <= .01f) return;
    const float Off[4] = { -Wide * .5f - Soft * .5f, -Wide * .5f + Soft * .5f, Wide * .5f - Soft * .5f, Wide * .5f + Soft * .5f };
    TArray<FCanvasUVTri> Tris;
    auto Side = [&](int32 k) { const FVector2D D = (Pts[FMath::Min(k + 1, Pts.Num() - 1)] - Pts[FMath::Max(k - 1, 0)]).GetSafeNormal(); return FVector2D(-D.Y, D.X); };
    for (int32 k = 0; k + 1 < Pts.Num(); ++k)
        for (int32 j = 0; j < 3; ++j)
        {
            const FLinearColor In(C.R, C.G, C.B, j == 0 ? 0.f : C.A), Out(C.R, C.G, C.B, j == 2 ? 0.f : C.A);
            const FVector2D A = Pts[k] + Side(k) * Off[j], B = Pts[k] + Side(k) * Off[j + 1], E = Pts[k + 1] + Side(k + 1) * Off[j], F = Pts[k + 1] + Side(k + 1) * Off[j + 1];
            FCanvasUVTri T;
            T.V0_Pos = A; T.V1_Pos = B; T.V2_Pos = F; T.V0_Color = In; T.V1_Color = Out; T.V2_Color = Out; Tris.Add(T);
            T.V0_Pos = A; T.V1_Pos = F; T.V2_Pos = E; T.V0_Color = In; T.V1_Color = Out; T.V2_Color = In; Tris.Add(T);
        }
    FCanvasTriangleItem Item(Tris, GWhiteTexture);
    Item.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(Item);
}

void AFirebirdHUD::DrawAim(AFirebirdCharacter* P, bool bRescue)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY, Cx = W * .5f, Cy = H * .5f, S = Sc;
    const FFBWeaponDef& D = P->Weapon();
    if (D.bScope && P->AimBlend > .7f) DrawScope(P, FMath::Clamp((P->AimBlend - .7f) / .15f, 0.f, 1.f));

    // A thin broken circle with a pin point in it. The circle opens with the shot cone, so it always says honestly
    // where the next shot can land; nothing thick or solid ever sits on what you are aiming at.
    // Cream; gold when a rescue is ready.
    const FLinearColor Ch = bRescue ? FBUI::Gold : FLinearColor(0.98f, 0.95f, 0.88f);
    const float TanHalf = FMath::Tan(FMath::DegreesToRadians(0.5f * GetOwningPlayerController()->PlayerCameraManager->GetFOVAngle()));
    auto Pixels = [&](float Degrees) { return FMath::Tan(FMath::DegreesToRadians(Degrees)) / TanHalf * Cx; };
    const float Hair = FMath::Max(1.f, 1.15f * S);
    // the engine's own lines are solid and jagged, so these are ribbons whose edges fade out over a pixel
    auto Arc = [&](float R, float Middle, float Span, const FLinearColor& C, float Alpha, float Wide)
    {
        const int32 N = FMath::Max(4, FMath::CeilToInt(Span / 4.f));
        TArray<FVector2D> Pts;
        for (int32 k = 0; k <= N; ++k) { const float A = FMath::DegreesToRadians(Middle - Span * .5f + Span * k / N); Pts.Add(FVector2D(Cx + FMath::Cos(A) * R, Cy + FMath::Sin(A) * R)); }
        FBRibbon(Canvas, Pts, Wide + 1.5f * S, 1.5f * S, FLinearColor(0, 0, 0, .28f * Alpha));
        FBRibbon(Canvas, Pts, Wide, 1.f, FBUI::A(C, Alpha));
    };
    // down the sights the sights do the aiming: the circle goes, and a shotgun keeps a faint one
    const bool bShot = D.Pellets > 1;
    const float Fade = bShot ? 1.f - .65f * P->AimBlend : FMath::Max(0.f, 1.f - 1.4f * P->AimBlend);
    const float Ring = bShot ? Pixels(D.PelletCone + P->SpreadDeg) : 9.f * S + Pixels(P->SpreadDeg);
    const float Span = bShot ? 62.f : D.bAuto ? 34.f : D.BoltSpeed > 0.f ? 66.f : 50.f;
    for (int32 q = 0; q < 4; ++q) Arc(Ring, q * 90.f, Span, Ch, .70f * Fade, Hair);
    if (const float Dot = FMath::Max(0.f, 1.f - 1.4f * P->AimBlend); Dot > 0.f)
    {
        const float E = FMath::Max(2.f, FMath::RoundToFloat(2.f * S)), X = FMath::RoundToFloat(Cx - E * .5f), Y = FMath::RoundToFloat(Cy - E * .5f);
        DrawRect(FLinearColor(0, 0, 0, .18f * Dot), X - 1, Y - 1, E + 2, E + 2);
        DrawRect(FBUI::A(Ch, .75f * Dot), X, Y, E, E);
    }

    // everything else keeps to the outside of the circle, and lets the fight show through
    const float Outer = FMath::Max(bShot ? 20.f * S : Ring, 17.f * S);
    if (P->IsReloading())
    {
        const float Pr = 1.f - P->ReloadT / P->LoadLength;
        if (Pr > .02f) Arc(Outer + 11.f * S, -90.f + 180.f * Pr, 360.f * Pr, FBUI::Gold, .42f, Hair);
    }
    if (P->HitMarker > 0.f || P->KillMarker > 0.f || P->CritMarker > 0.f)
    {
        // cream for a hit, gold for a weak spot, ember for the one that ended it: four small ticks in the gaps of the circle
        const bool bEnd = P->KillMarker > 0.f, bWeak = P->CritMarker > 0.f;
        const FLinearColor Mk = bEnd ? FBUI::Ember : bWeak ? FBUI::Gold : FBUI::Cream;
        const float Left = FMath::Max3(P->HitMarker, P->KillMarker, P->CritMarker), A = (bEnd ? .80f : .60f) * FMath::Clamp(Left / .10f, 0.f, 1.f);
        const float R0 = Outer * .72f, R1 = R0 + (bEnd ? 9.f : bWeak ? 7.f : 5.f) * S;
        for (int32 k = 0; k < 4; ++k)
        {
            const float Sx = (k & 1) ? .7071f : -.7071f, Sy = (k & 2) ? .7071f : -.7071f;
            const FVector2D Line[] = { FVector2D(Cx + Sx * R0, Cy + Sy * R0), FVector2D(Cx + Sx * R1, Cy + Sy * R1) };
            FBRibbon(Canvas, Line, Hair + 1.5f * S, 1.5f * S, FLinearColor(0, 0, 0, .28f * A));
            FBRibbon(Canvas, Line, Hair, 1.f, FBUI::A(Mk, A));
        }
    }

    // what each hit did: small and see-through, rising well to the side of the place it landed
    for (const AFirebirdCharacter::FDamageNumber& N : P->DamageNumbers)
    {
        const FVector Sp = Project(N.At + FVector(0, 0, 18));
        if (Sp.Z <= 0.f) continue;
        const float Pop = 1.f + .2f * FMath::Max(0.f, 1.f - N.T / .1f);
        const float Alpha = FMath::Clamp((.8f - N.T) / .4f, 0.f, 1.f);
        const FLinearColor C = N.bWeak ? FBUI::Gold : FBUI::Cream;
        Txt(FString::FromInt(FMath::Max(1, FMath::RoundToInt(N.Amount))), FMath::RoundToFloat((N.bWeak ? 17.f : 14.f) * Pop), FBUI::A(C, .55f * Alpha),
            Sp.X + 72.f * S, Sp.Y - (18.f + 40.f * N.T) * S, 1);
    }
}
