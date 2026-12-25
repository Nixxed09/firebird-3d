// The weapon half of the play HUD: where the shot can land, what it did, what you carry and what
// is lying in front of you. Styled for 1870-1910 Ashgate: antique brass scope, upright brass
// cartridges, parchment/brass plaques, and zero neon.
#include "FirebirdHUD.h"
#include "FBBellRow.h"
#include "FBHudStyle.h"
#include "FBWeaponPickup.h"
#include "FirebirdCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "GlobalRenderResources.h"
#include "GameFramework/PlayerController.h"

void AFirebirdHUD::DrawCartridge(float X, float Y, float W, float H, bool bLit, bool bReloading, float Alpha)
{
    // One upright period brass cartridge: rimmed base, cylindrical casing, tapered copper bullet tip.
    const float S = Sc;
    const float TipH = H * 0.36f;
    const float BodyY = Y + TipH;
    const float BodyH = H - TipH;
    const float RimH = FMath::Max(2.f * S, H * 0.10f);
    const FLinearColor Shadow(0.02f, 0.01f, 0.005f, 0.72f * Alpha);
    const FLinearColor CaseCol = bLit
        ? (bReloading ? FBUI::Gold : FBUI::BrassBright)
        : FBUI::A(FBUI::BrassDark, 0.36f);
    const FLinearColor TipCol = bLit
        ? (bReloading ? FBUI::Cream : FBUI::Copper)
        : FBUI::A(FBUI::IronTop, 0.45f);

    // Subtle drop outline so cartridges pop cleanly over sunlit stone or dark cobbles.
    DrawRect(Shadow, X - S, BodyY - S, W + 2.f * S, BodyH + 2.f * S);
    DrawRect(Shadow, X - 1.5f * S, Y + H - RimH, W + 3.f * S, RimH + S);

    // Tapered bullet ogive / cone tip (filled canvas triangle)
    FCanvasUVTri Tri;
    Tri.V0_Pos = FVector2D(X + W * 0.5f, Y);
    Tri.V1_Pos = FVector2D(X + W, BodyY + S * 0.5f);
    Tri.V2_Pos = FVector2D(X, BodyY + S * 0.5f);
    Tri.V0_Color = FBUI::A(bLit ? FBUI::BrassBright : TipCol, Alpha);
    Tri.V1_Color = FBUI::A(TipCol, Alpha);
    Tri.V2_Color = FBUI::A(TipCol, Alpha);
    FCanvasTriangleItem Tip(Tri, GWhiteTexture);
    Tip.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(Tip);

    // Brass casing body + warm left specular sheen + flanged extractor rim
    DrawRect(FBUI::A(CaseCol, Alpha), X, BodyY, W, BodyH - RimH);
    if (bLit) DrawRect(FBUI::A(FBUI::Cream, 0.38f * Alpha), X + S * 0.5f, BodyY + S * 0.5f, FMath::Max(1.f, W * 0.28f), BodyH - RimH - S);
    DrawRect(FBUI::A(bLit ? FBUI::Brass : FBUI::BrassDark, (bLit ? 0.95f : 0.4f) * Alpha), X - 0.8f * S, Y + H - RimH, W + 1.6f * S, RimH);
}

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
    // double antique-brass optical bezel (outer bronze + inner burnished brass hairline)
    for (int32 k = 0; k < 72; ++k)
    {
        const float A0 = k * 2 * PI / 72, A1 = (k + 1) * 2 * PI / 72;
        DrawLine(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R, Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R, FBUI::A(FBUI::BrassDark, .9f * Alpha), 6.f * S);
        DrawLine(Cx + FMath::Cos(A0) * (R - 2.f * S), Cy + FMath::Sin(A0) * (R - 2.f * S), Cx + FMath::Cos(A1) * (R - 2.f * S), Cy + FMath::Sin(A1) * (R - 2.f * S), FBUI::A(FBUI::BrassBright, .85f * Alpha), 2.f * S);
    }
    const FLinearColor Ink(0, 0, 0, .94f * Alpha);
    const FLinearColor EtchHalo = FBUI::A(FBUI::BrassBright, .32f * Alpha);
    const float Fine = FMath::Max(1.2f, 1.15f * S), Halo = Fine + 2.f * S, Gap = 7.f * S, Bold = R * .55f;
    // Dual-contrast etched glass reticle: faint brass sheen halo ensures black hairlines stay legible in midnight shadows
    DrawRect(EtchHalo, Cx - R, Cy - Halo * .5f, R - Gap, Halo);
    DrawRect(EtchHalo, Cx + Gap, Cy - Halo * .5f, R - Gap, Halo);
    DrawRect(EtchHalo, Cx - Halo * .5f, Cy + Gap, Halo, R - Gap);
    DrawRect(EtchHalo, Cx - Halo * .5f, Cy - R, Halo, R - Gap);
    DrawRect(Ink, Cx - R, Cy - Fine * .5f, R - Gap, Fine);
    DrawRect(Ink, Cx + Gap, Cy - Fine * .5f, R - Gap, Fine);
    DrawRect(Ink, Cx - Fine * .5f, Cy + Gap, Fine, R - Gap);
    DrawRect(Ink, Cx - Fine * .5f, Cy - R, Fine, R - Gap);
    DrawRect(Ink, Cx - R, Cy - 2 * S, R - Bold, 4 * S);
    DrawRect(Ink, Cx + Bold, Cy - 2 * S, R - Bold, 4 * S);
    DrawRect(Ink, Cx - 2 * S, Cy + Bold, 4 * S, R - Bold);
    // Crisp dark-rimmed burnished gold center aiming bead (pops on both white sunlit stone and dark night alleys)
    const float Pip = FMath::Max(2.5f, 2.5f * S);
    DrawRect(Ink, Cx - Pip * .5f - 1.5f * S, Cy - Pip * .5f - 1.5f * S, Pip + 3.f * S, Pip + 3.f * S);
    DrawRect(FBUI::A(FBUI::Gold, .96f * Alpha), Cx - Pip * .5f, Cy - Pip * .5f, Pip, Pip);
    // vintage period rangefinder stadia ticks along the lower vertical and side crosshairs
    for (int32 i = 1; i <= 3; ++i)
    {
        const float Off = i * 36.f * S;
        const float Tw = (12.f - i * 2.f) * S;
        DrawRect(Ink, Cx - Tw, Cy + Off, Tw * 2.f, Fine);
        DrawRect(Ink, Cx - Off, Cy - Tw * 0.6f, Fine, Tw * 1.2f);
        DrawRect(Ink, Cx + Off, Cy - Tw * 0.6f, Fine, Tw * 1.2f);
    }
}

void AFirebirdHUD::DrawArms(AFirebirdCharacter* P, bool bPad, bool bRescue)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY, Cx = W * .5f, Cy = H * .5f, S = Sc;
    const float M = 30.f * S, Rx = W - M, Base = H - 26.f * S;
    const FFBWeaponDef& D = P->Weapon();
    const FFBHeld& Gun = P->Held[P->Slot];
    const float Now = GetWorld()->GetTimeSeconds();

    if (const AFBBellRow* Row = AFBBellRow::Get(GetWorld()))
    {
        const AFBWickman* Man = Row->Wickman;
        const bool Won = Row->Victory > 0.f;
        const float Y = 28.f * S;
        const bool Intro = Row->Elapsed < 1.5f;
        const FString Title = Won ? (Row->bReleased ? TEXT("THE WICKMAN RELEASED") : TEXT("THE STREET IS CLEAR"))
            : Intro ? TEXT("BELLFOUNDERS' ROW") : TEXT("THE WICKMAN");
        Txt(Title, 23.f, FBUI::Cream, Cx, Y, 1);
        FString Tip;
        if (Won)
        {
            Tip = FString::Printf(TEXT("%s%d %s    /    %.1f s    /    F5  REPLAY"),
                Row->bParried ? TEXT("EMBER SHOT    /    ") : TEXT(""), Row->Shots,
                Row->Shots == 1 ? TEXT("SHOT") : TEXT("SHOTS"), Row->Elapsed);
        }
        else if (IsValid(Man))
        {
            const float K = Man->IsCracked() ? Man->Opening() : FMath::Clamp(Man->Hp / Man->MaxHp, 0.f, 1.f);
            DrawRect(FLinearColor(.01f,.008f,.004f,.8f), Cx - 91*S, Y + 29*S, 182*S, 5*S);
            DrawRect(Man->IsCracked() ? FBUI::Cream : FBUI::Brass, Cx - 90*S, Y + 30*S, 180*S*K, 3*S);
            if (Man->IsCracked()) Tip = bPad ? TEXT("CLOSE IN    /    LB  RELEASE") : TEXT("CLOSE IN    /    F  RELEASE");
            else if (Man->HoldsEmber() && Man->bCommitted) Tip = TEXT("DODGE NOW");
            else if (Man->HoldsEmber() || Intro) Tip = TEXT("SHOOT THE FLAME IN HIS HAND");
        }
        Txt(Tip, 15.f, FBUI::BrassBright, Cx, Y + 40*S, 1);
        Txt(TEXT("VESPER"), 14.f, FBUI::BrassBright, Rx, Base - 66*S, 2);
    }

    // Bottom-right period ammo cluster (modeled on golden-day.jpg / night-fire.jpg):
    // upright brass cartridges beside bold serif "6 / 54" with subtle engraved brass underline.
    const int32 Shots = P->Sparks / D.SparkCost;
    const FString MagStr = FString::FromInt(P->Drum);
    const FString ResStr = FString::FromInt(P->Sparks);
    const bool bLow = P->Drum * 4 <= P->DrumSize, bDry = Shots <= 0;

    const float ResW = Measure(ResStr, 22.f).X;
    const float SlashW = Measure(TEXT("/"), 20.f, false).X;
    const float MagW = Measure(MagStr, 42.f).X;
    const float ResX = Rx;
    const float SlashX = ResX - ResW - 6.f * S;
    const float MagX = SlashX - SlashW - 6.f * S;

    Txt(ResStr, 22.f, P->Sparks <= 10 ? FBUI::Blood : FBUI::BrassBright, ResX, Base - 38.f * S, 2);
    Txt(TEXT("/"), 20.f, FBUI::A(FBUI::Brass, 0.72f), SlashX, Base - 37.f * S, 2, false);
    Txt(MagStr, 42.f, bDry ? FBUI::Blood : bLow ? FBUI::Ember : FBUI::Cream, MagX, Base - 58.f * S, 2);

    const float RuleRight = Rx;
    const float NumSpan = ResW + SlashW + MagW + 20.f * S;
    const float CartAnchor = MagX - MagW - 18.f * S;

    const float Pr = P->IsReloading() ? 1.f - P->ReloadT / P->LoadLength : 0.f;
    float LeftEdge = CartAnchor;
    if (P->DrumSize <= 12)
    {
        // Upright period brass cartridges (just like golden-day.jpg!)
        const float Cw = (P->DrumSize > 6 ? 6.5f : 8.5f) * S;
        const float Ch = (P->DrumSize > 6 ? 24.f : 28.f) * S;
        const float Gap = (P->DrumSize > 6 ? 3.5f : 4.5f) * S;
        const float TotalW = P->DrumSize * Cw + (P->DrumSize - 1) * Gap;
        const float StartX = CartAnchor - TotalW;
        const float CartY = Base - Ch - 11.f * S;
        LeftEdge = StartX;
        for (int32 k = 0; k < P->DrumSize; ++k)
        {
            const bool bLit = P->IsReloading() ? Pr * P->DrumSize > k + .5f : k < P->Drum;
            DrawCartridge(StartX + k * (Cw + Gap), CartY, Cw, Ch, bLit, P->IsReloading());
        }
    }
    else
    {
        // High-capacity coil carbine: sleek brass-beveled charge bar beside the numerals
        const float Bw = 116.f * S, Bh = 9.f * S;
        LeftEdge = CartAnchor - Bw;
        BrassBar(LeftEdge, Base - 23.f * S, Bw, Bh, P->IsReloading() ? Pr : float(P->Drum) / P->DrumSize, 0.f,
            P->IsReloading() ? FBUI::Gold : FBUI::BrassBright, 1.f, 4);
    }

    // Subtle brass baseline with end-finial tying cartridges and numerals together
    const float LineW = FMath::Max(NumSpan, RuleRight - LeftEdge);
    FadeRight(FBUI::Brass, RuleRight - LineW - 14.f * S, Base - 6.f * S, LineW + 14.f * S, 1.5f * S, 0.f, 0.85f);
    Diamond(RuleRight - 2.f * S, Base - 5.2f * S, 3.f * S, FBUI::Gold);

    // Compact active weapon tag above the cartridges so players always know what they hold
    if (!AFBBellRow::Get(GetWorld()))
    {
        const FLinearColor RareCol = FMath::Lerp(FBWeapons::RarityColor(Gun.Rarity), FBUI::Cream, 0.35f);
        const FString GunName = FString(D.Name).ToUpper();
        Txt(GunName, 11.5f, FBUI::A(RareCol, 0.90f * (1.f - 0.55f * P->AimBlend)), CartAnchor, Base - 56.f * S, 2, true, true, true);
    }

    // Reload / dry prompt in antique gold or crimson, left of the cartridges
    if (P->IsReloading())
        Txt(TEXT("RELOADING"), 12.f, FBUI::Gold, LeftEdge - 14.f * S, Base - 26.f * S, 2, true, true, true);
    else if (P->Drum == 0 && Shots > 0)
        Txt(bPad ? TEXT("X  RELOAD") : TEXT("R  RELOAD"), 12.f, FBUI::A(FBUI::Gold, 0.7f + 0.3f * FMath::Sin(Now * 8.f)), LeftEdge - 14.f * S, Base - 26.f * S, 2, true, true, true);
    else if (bDry && P->Sparks > 0)
        Txt(TEXT("NO SPARKS"), 12.f, FBUI::Blood, LeftEdge - 14.f * S, Base - 26.f * S, 2, true, true, true);

    // Weapon slots: period brass-trimmed enamel tabs at bottom center, expanding briefly on swap
    {
        const float Open = FMath::Clamp((2.6f - P->DrawnFor) / .3f, 0.f, 1.f) * (1.f - P->AimBlend);
        const float Cw = FMath::Lerp(30.f, 126.f, Open) * S, Chh = FMath::Lerp(18.f, 32.f, Open) * S, G = 7.f * S;
        const float X0 = Cx - (FBWeapons::Slots * (Cw + G) - G) * .5f, Dim = 1.f - .65f * P->AimBlend;
        int32 Carried = 0;
        for (const FFBHeld& K : P->Held) Carried += !K.IsEmpty();
        for (int32 i = 0; i < FBWeapons::Slots && Carried > 1; ++i)
        {
            const FFBHeld& Slot = P->Held[i];
            const bool bIn = i == P->Slot;
            const float X = X0 + i * (Cw + G), Y = Base - Chh + (bIn ? -4.f * S : 0.f);
            const FLinearColor Rare = Slot.IsEmpty() ? FBUI::BrassDark : FBWeapons::RarityColor(Slot.Rarity);
            const float TabA = (bIn ? 0.90f : 0.56f) * Dim;
            DrawRect(FBUI::A(FBUI::Soot, TabA), X, Y, Cw, Chh);
            DrawRect(FBUI::A(bIn ? FBUI::Brass : FBUI::BrassDark, TabA), X, Y, Cw, 1.2f * S);
            DrawRect(FBUI::A(bIn ? FBUI::Brass : FBUI::BrassDark, TabA), X, Y, 1.2f * S, Chh);
            DrawRect(FBUI::A(bIn ? FBUI::Brass : FBUI::BrassDark, TabA), X + Cw - 1.2f * S, Y, 1.2f * S, Chh);
            if (Slot.IsEmpty()) continue;
            DrawRect(FBUI::A(Rare, (bIn ? .22f : .08f) * Dim), X + S, Y + S, Cw - 2.f * S, Chh - 4.f * S);
            DrawRect(FBUI::A(Rare, (bIn ? 1.f : .58f) * Dim), X, Y + Chh - 3.f * S, Cw, 3.f * S);
            Txt(FString::FromInt(i + 1), 11.f, FBUI::A(bIn ? FBUI::Gold : FBUI::Parchment, (bIn ? 1.f : .68f) * Dim), X + FMath::Lerp(15.f, 11.f, Open) * S, Y + 1.f * S, 1);
            if (Open > .55f) Txt(FBWeapons::Get(Slot.Kind).Name, 11.f, FBUI::A(FBUI::Cream, (bIn ? 1.f : .68f) * Open), X + Cw * .5f + 4.f * S, Y + 8.f * S, 1, true, true, true);
        }
        // A newly equipped weapon announces its name briefly in engraved display serif
        if (P->EquipT > 0.f || P->DrawnFor < 1.6f)
        {
            const float A = FMath::Clamp((1.6f - P->DrawnFor) / .4f, 0.f, 1.f);
            if (Carried > 1)
                Txt(FString::Printf(TEXT("%s   %s"), FBWeapons::RarityName(Gun.Rarity), D.Name), 15.f, FBUI::A(FBWeapons::RarityColor(Gun.Rarity), A), Cx, Base - 66.f * S, 1, true, true, true);
        }
    }

    // A weapon within reach: ornate brass-cornered inspection plaque (stays low, clear of reticle)
    if (const AFBWeaponPickup* Near = bRescue ? nullptr : P->NearPickup())
    {
        const FFBWeaponDef& K = FBWeapons::Get(Near->Gun.Kind);
        const FLinearColor Rare = FBWeapons::RarityColor(Near->Gun.Rarity);
        bool bSwap = true;
        for (const FFBHeld& Have : P->Held) if (Have.IsEmpty() || Have.Kind == Near->Gun.Kind) bSwap = false;
        const FString Title = FString::Printf(TEXT("%s   %s"), FBWeapons::RarityName(Near->Gun.Rarity), K.Name);
        const FFBWeaponDef& Out = P->Slot > 0 ? D : FBWeapons::Get(P->Held[1].Kind);
        const FString Act = bSwap ? FString::Printf(TEXT("Swap for %s"), Out.Name) : TEXT("Take weapon");
        const float Bw = FMath::Max(Measure(Title, 16.f, true, true).X, Measure(Act, 13.f, false).X + 46.f * S) + 46.f * S;
        const float X = Cx - Bw * .5f, Y = H * .70f;
        Plaque(X, Y, Bw, 68.f * S, Rare, 0.90f, true);
        Txt(Title, 16.f, Rare, Cx, Y + 11.f * S, 1, true, true, true);
        Key(bPad ? TEXT("X") : TEXT("E"), X + 18.f * S, Y + 36.f * S);
        Txt(Act, 13.f, FBUI::Cream, X + 52.f * S, Y + 39.f * S, 0, false);
    }
}
