// The weapon half of the play HUD: where the shot can land, what it did, what you carry and what
// is lying in front of you. It reads the weapon table, so a new weapon needs nothing here.
#include "FirebirdHUD.h"
#include "FBHudStyle.h"
#include "FBWeaponPickup.h"
#include "FirebirdCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Canvas.h"
#include "GameFramework/PlayerController.h"

void AFirebirdHUD::DrawScope(AFirebirdCharacter* P, float Alpha)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY, Cx = W * .5f, Cy = H * .5f, S = Sc;
    const float R = H * .44f;
    const FLinearColor Dark(.004f, .003f, .002f, Alpha);
    DrawRect(Dark, 0, 0, Cx - R, H);
    DrawRect(Dark, Cx + R, 0, W - Cx - R, H);
    DrawRect(Dark, Cx - R, 0, 2 * R, Cy - R);
    DrawRect(Dark, Cx - R, Cy + R, 2 * R, H - Cy - R);
    // the round glass: rows that close the corners between the square and the circle
    const float Row = FMath::Max(2.f, 2.f * S);
    for (float Y = -R; Y < R; Y += Row)
    {
        const float Half = FMath::Sqrt(FMath::Max(0.f, R * R - (Y + Row * .5f) * (Y + Row * .5f)));
        DrawRect(Dark, Cx - R, Cy + Y, R - Half, Row);
        DrawRect(Dark, Cx + Half, Cy + Y, R - Half, Row);
    }
    // a brass rim and a fine cross that thickens toward the edge
    for (int32 k = 0; k < 72; ++k)
    {
        const float A0 = k * 2 * PI / 72, A1 = (k + 1) * 2 * PI / 72;
        DrawLine(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R, Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R, FBUI::A(FBUI::Brass, .8f * Alpha), 4.f * S);
    }
    const FLinearColor Ink(0, 0, 0, .9f * Alpha);
    const float Fine = FMath::Max(1.f, S), Gap = 7.f * S, Bold = R * .55f;
    DrawRect(Ink, Cx - R, Cy - Fine * .5f, R - Gap, Fine);
    DrawRect(Ink, Cx + Gap, Cy - Fine * .5f, R - Gap, Fine);
    DrawRect(Ink, Cx - Fine * .5f, Cy + Gap, Fine, R - Gap);
    DrawRect(Ink, Cx - Fine * .5f, Cy - R, Fine, R - Gap);
    DrawRect(Ink, Cx - R, Cy - 2 * S, R - Bold, 4 * S);
    DrawRect(Ink, Cx + Bold, Cy - 2 * S, R - Bold, 4 * S);
    DrawRect(Ink, Cx - 2 * S, Cy + Bold, 4 * S, R - Bold);
}

void AFirebirdHUD::DrawAim(AFirebirdCharacter* P, bool bRescue)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY, Cx = W * .5f, Cy = H * .5f, S = Sc;
    const FFBWeaponDef& D = P->Weapon();
    if (D.bScope && P->AimBlend > .7f) DrawScope(P, FMath::Clamp((P->AimBlend - .7f) / .15f, 0.f, 1.f));

    // cream with a dark outline; gold when a rescue is ready
    const FLinearColor Ch = bRescue ? FBUI::Gold : FLinearColor(0.98f, 0.95f, 0.88f, 0.95f);
    const FLinearColor Ol(0.f, 0.f, 0.f, 0.6f);
    const float TanHalf = FMath::Tan(FMath::DegreesToRadians(0.5f * GetOwningPlayerController()->PlayerCameraManager->GetFOVAngle()));
    auto Pixels = [&](float Degrees) { return FMath::Tan(FMath::DegreesToRadians(Degrees)) / TanHalf * Cx; };
    // the marks open with the shot cone and close down the sights, so the crosshair always says
    // honestly where the next shot can land
    const float Gap = 4.f * S + Pixels(P->SpreadDeg);
    // down the sights the sights do the aiming: the marks go, and a shotgun keeps a faint ring
    const float Fade = D.Pellets > 1 ? 1.f - .65f * P->AimBlend : FMath::Max(0.f, 1.f - 1.4f * P->AimBlend);
    auto Tick = [&](float X, float Y, float Bw, float Bh) { DrawRect(FBUI::A(Ol, Fade), X - S, Y - S, Bw + 2 * S, Bh + 2 * S); DrawRect(FBUI::A(Ch, Fade), X, Y, Bw, Bh); };
    if (D.Pellets > 1)
    {
        // a broken ring around the pattern: what is inside it gets hit
        const float R = Pixels(D.PelletCone + P->SpreadDeg);
        for (int32 q = 0; q < 4; ++q)
            for (int32 k = 0; k < 6; ++k)
            {
                const float A0 = (q * 90.f + 18.f + k * 9.f) * PI / 180.f, A1 = A0 + 9.f * PI / 180.f;
                const FVector2D U(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R), V(Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R);
                DrawLine(U.X, U.Y, V.X, V.Y, FBUI::A(Ol, .6f * Fade), 4.f * S);
                DrawLine(U.X, U.Y, V.X, V.Y, FBUI::A(Ch, .95f * Fade), 2.f * S);
            }
    }
    else
    {
        const float L = (D.bAuto ? 7.f : D.BoltSpeed > 0.f ? 13.f : 9.f) * S;
        Tick(Cx - Gap - L, Cy - 1 * S, L, 2 * S);
        Tick(Cx + Gap, Cy - 1 * S, L, 2 * S);
        if (!D.bAuto) Tick(Cx - 1 * S, Cy - Gap - L, 2 * S, L);
        Tick(Cx - 1 * S, Cy + Gap, 2 * S, L);
    }
    if (const float Dot = FMath::Max(0.f, 1.f - 1.4f * P->AimBlend); Dot > 0.f)
    {
        DrawRect(FBUI::A(Ol, .6f * Dot), Cx - 2 * S, Cy - 2 * S, 4 * S, 4 * S);
        DrawRect(FBUI::A(Ch, .95f * Dot), Cx - 1 * S, Cy - 1 * S, 2 * S, 2 * S);
    }

    if (P->IsReloading())
    {
        // a ring around the crosshair filling as it loads
        const float Pr = 1.f - P->ReloadT / P->LoadLength;
        for (int32 k = 0; k < 24; ++k)
        {
            const float A0 = (-90.f + 15.f * k) * PI / 180.f, A1 = A0 + 12.f * PI / 180.f, R = 25.f * S;
            DrawLine(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R, Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R,
                Pr * 24.f > k ? FBUI::A(FBUI::Gold, .6f) : FLinearColor(0, 0, 0, .2f), 2.f * S);
        }
    }
    if (P->HitMarker > 0.f || P->KillMarker > 0.f || P->CritMarker > 0.f)
    {
        // white for a hit, gold for a weak spot, ember red for the one that ended it
        const bool bEnd = P->KillMarker > 0.f, bWeak = P->CritMarker > 0.f;
        const FLinearColor Mk = bEnd ? FBUI::Ember : bWeak ? FBUI::Gold : FLinearColor(1.f, 1.f, 1.f);
        const float R = (bEnd ? 17.f : bWeak ? 14.f : 11.f) * S;
        for (int k = 0; k < 4; ++k)
        {
            const float Sx = (k & 1) ? 1.f : -1.f, Sy = (k & 2) ? 1.f : -1.f;
            DrawLine(Cx + Sx * R * 0.45f, Cy + Sy * R * 0.45f, Cx + Sx * R, Cy + Sy * R, FLinearColor(0, 0, 0, .45f), 3.5f * S);
            DrawLine(Cx + Sx * R * 0.45f, Cy + Sy * R * 0.45f, Cx + Sx * R, Cy + Sy * R, Mk, 2.f * S);
        }
    }

    // what each hit did, rising beside the place it landed and never over it
    for (const AFirebirdCharacter::FDamageNumber& N : P->DamageNumbers)
    {
        const FVector Sp = Project(N.At + FVector(0, 0, 18));
        if (Sp.Z <= 0.f) continue;
        const float Pop = 1.f + .45f * FMath::Max(0.f, 1.f - N.T / .1f);   // it lands big, then settles
        const float Alpha = FMath::Clamp((.9f - N.T) / .3f, 0.f, 1.f);
        const FLinearColor C = N.bWeak ? FBUI::Gold : FBUI::Cream;
        Txt(FString::FromInt(FMath::Max(1, FMath::RoundToInt(N.Amount))), FMath::RoundToFloat((N.bWeak ? 22.f : 17.f) * Pop), FBUI::A(C, .85f * Alpha),
            Sp.X + 58.f * S, Sp.Y - (14.f + 46.f * N.T) * S, 1);
    }
}

void AFirebirdHUD::DrawArms(AFirebirdCharacter* P, bool bPad, bool bRescue)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY, Cx = W * .5f, Cy = H * .5f, S = Sc;
    const float M = 28.f * S, Rx = W - M, Base = H - 26.f * S;
    const FLinearColor Black(0.f, 0.f, 0.f);
    const FFBWeaponDef& D = P->Weapon();
    const FFBHeld& Gun = P->Held[P->Slot];
    const float Now = GetWorld()->GetTimeSeconds();

    // loaded big, the sparks you carry beside it
    const int32 Shots = P->Sparks / D.SparkCost;
    const FString Left = FString::FromInt(P->Sparks);
    const bool bLow = P->Drum * 4 <= P->DrumSize, bDry = Shots <= 0;
    Txt(Left, 19.f, P->Sparks <= 10 ? FBUI::Blood : FBUI::Gold, Rx, Base - 52.f * S, 2);
    Txt(TEXT("SPARKS"), 10.f, FBUI::Brass, Rx, Base - 29.f * S, 2);
    const float Div = Rx - FMath::Max(Measure(Left, 19.f).X, Measure(TEXT("SPARKS"), 10.f).X) - 11.f * S;
    DrawRect(FBUI::A(FBUI::Brass, .5f), Div, Base - 52.f * S, FMath::Max(1.f, S), 36.f * S);
    Txt(FString::FromInt(P->Drum), 46.f, bDry ? FBUI::Blood : bLow ? FBUI::Ember : FBUI::Cream, Div - 10.f * S, Base - 66.f * S, 2);
    // the loaded rounds as marks: crystals for a small magazine, a thin bar for a big one
    {
        const float Bw = 150.f * S, Y = Base - 9.f * S, Th = 7.f * S;
        const float Pr = P->IsReloading() ? 1.f - P->ReloadT / P->LoadLength : 0.f;
        if (P->DrumSize <= 10)
        {
            const float G = 4.f * S, Cw = (Bw - G * (P->DrumSize - 1)) / P->DrumSize;
            for (int32 k = 0; k < P->DrumSize; ++k)
            {
                const float X = Rx - Bw + k * (Cw + G);
                const bool bLit = P->IsReloading() ? Pr * P->DrumSize > k + .5f : k < P->Drum;
                DrawRect(FBUI::A(Black, .6f), X - S, Y - S, Cw + 2 * S, Th + 2 * S);
                DrawRect(bLit ? FBUI::Aether : FLinearColor(.08f, .12f, .15f), X, Y, Cw, Th);
            }
        }
        else
        {
            DrawRect(FBUI::A(Black, .6f), Rx - Bw - S, Y - S, Bw + 2 * S, Th + 2 * S);
            DrawRect(P->IsReloading() ? FBUI::Gold : FBUI::Aether, Rx - Bw, Y, Bw * (P->IsReloading() ? Pr : float(P->Drum) / P->DrumSize), Th);
        }
    }
    if (P->IsReloading()) Txt(TEXT("LOADING"), 12.f, FBUI::Gold, Rx - 160.f * S, Base - 13.f * S, 2);
    else if (P->Drum == 0 && Shots > 0)
        Txt(bPad ? TEXT("X  RELOAD") : TEXT("R  RELOAD"), 12.f, FBUI::A(FBUI::Gold, 0.7f + 0.3f * FMath::Sin(Now * 8.f)), Rx - 160.f * S, Base - 13.f * S, 2);
    else if (bDry && P->Sparks > 0) Txt(TEXT("NOT ENOUGH SPARKS"), 12.f, FBUI::Blood, Rx - 160.f * S, Base - 13.f * S, 2);

    // the slots: named cards for a moment after a change, then three small tabs out of the way
    {
        const float Open = FMath::Clamp((2.6f - P->DrawnFor) / .3f, 0.f, 1.f) * (1.f - P->AimBlend);
        const float Cw = FMath::Lerp(26.f, 112.f, Open) * S, Chh = FMath::Lerp(14.f, 30.f, Open) * S, G = 5.f * S;
        const float X0 = Cx - (FBWeapons::Slots * (Cw + G) - G) * .5f, Dim = 1.f - .6f * P->AimBlend;
        int32 Carried = 0;
        for (const FFBHeld& K : P->Held) Carried += !K.IsEmpty();
        for (int32 i = 0; i < FBWeapons::Slots && Carried > 1; ++i)
        {
            const FFBHeld& Slot = P->Held[i];
            const bool bIn = i == P->Slot;
            const float X = X0 + i * (Cw + G), Y = Base - Chh + (bIn ? -4.f * S : 0.f);
            DrawRect(FBUI::A(FBUI::Soot, (bIn ? .9f : .5f) * Dim), X, Y, Cw, Chh);
            if (Slot.IsEmpty()) continue;
            const FLinearColor Rare = FBWeapons::RarityColor(Slot.Rarity);
            DrawRect(FBUI::A(Rare, (bIn ? .28f : .1f) * Dim), X, Y, Cw, Chh);
            DrawRect(FBUI::A(Rare, (bIn ? 1.f : .55f) * Dim), X, Y + Chh - 3.f * S, Cw, 3.f * S);
            Txt(FString::FromInt(i + 1), 10.f, FBUI::A(FBUI::Cream, (bIn ? 1.f : .6f) * Dim), X + FMath::Lerp(13.f, 8.f, Open) * S, Y - 1.f * S, 1);
            if (Open > .6f) Txt(FBWeapons::Get(Slot.Kind).Name, 11.f, FBUI::A(FBUI::Cream, (bIn ? 1.f : .62f) * Open), X + Cw * .5f, Y + 9.f * S, 1);
        }
        // a new weapon in hand says its name for a moment
        if (P->EquipT > 0.f || P->DrawnFor < 1.6f)
        {
            const float A = FMath::Clamp((1.6f - P->DrawnFor) / .4f, 0.f, 1.f);
            if (Carried > 1) Txt(FString::Printf(TEXT("%s  %s"), FBWeapons::RarityName(Gun.Rarity), D.Name), 15.f, FBUI::A(FBWeapons::RarityColor(Gun.Rarity), A), Cx, Base - 64.f * S, 1);
        }
    }

    // a weapon within reach: its name over it, and what pressing use will do
    if (const AFBWeaponPickup* Near = bRescue ? nullptr : P->NearPickup())
    {
        const FFBWeaponDef& K = FBWeapons::Get(Near->Gun.Kind);
        const FLinearColor Rare = FBWeapons::RarityColor(Near->Gun.Rarity);
        bool bSwap = true;
        for (const FFBHeld& Have : P->Held) if (Have.IsEmpty() || Have.Kind == Near->Gun.Kind) bSwap = false;
        const FString Title = FString::Printf(TEXT("%s  %s"), FBWeapons::RarityName(Near->Gun.Rarity), K.Name);
        const FFBWeaponDef& Out = P->Slot > 0 ? D : FBWeapons::Get(P->Held[1].Kind);
        const FString Act = bSwap ? FString::Printf(TEXT("Swap for %s"), Out.Name) : TEXT("Take");
        const float Bw = FMath::Max(Measure(Title, 17.f).X, Measure(Act, 13.f).X + 44.f * S) + 34.f * S;
        const float X = Cx - Bw * .5f, Y = H * .7f;   // low: the crosshair and what is behind it stay clear
        DrawRect(FBUI::A(FBUI::Soot, .9f), X, Y, Bw, 62.f * S);
        DrawRect(Rare, X, Y, Bw, 3.f * S);
        Txt(Title, 17.f, Rare, Cx, Y + 9.f * S, 1);
        Key(bPad ? TEXT("X") : TEXT("E"), X + 15.f * S, Y + 33.f * S);
        Txt(Act, 13.f, FBUI::Cream, X + 49.f * S, Y + 36.f * S);
    }
}
