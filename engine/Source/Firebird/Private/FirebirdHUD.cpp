#include "FirebirdHUD.h"
#include "FBHudStyle.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "FBRange.h"
#include "FBHall.h"
#include "FBAudio.h"
#include "ForgeTitan.h"
#include "FirebirdSession.h"
#include "FirebirdArcadeLan.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "CanvasItem.h"
#include "GlobalRenderResources.h"
#include "Framework/Application/SlateApplication.h"
#include "Fonts/FontMeasure.h"
#include "Rendering/SlateRenderer.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/ScopeExit.h"

static FSlateFontInfo FBFont(float Size, bool bBold)
{
    return FSlateFontInfo(GEngine->GetMediumFont(), FMath::Max(1, FMath::RoundToInt(Size)), bBold ? FName(TEXT("Bold")) : FName(TEXT("Regular")));
}

FVector2D AFirebirdHUD::Measure(const FString& T, float Size, bool bBold) const
{
    // measured once per string, size and screen scale: the same labels are asked for every frame
    if (MeasuredAtSc != Sc || Measured.Num() > 600) { Measured.Reset(); MeasuredAtSc = Sc; }
    const uint32 Id = HashCombine(HashCombine(FCrc::StrCrc32(*T), GetTypeHash(Size)), bBold ? 1u : 0u);
    if (const FVector2D* Known = Measured.Find(Id)) return *Known;
    const FSlateFontInfo F = FBFont(Size * Sc * 0.75f, bBold);   // sizes are pixels at 720p; Slate wants points
    if (FSlateApplication::IsInitialized())
        if (FSlateRenderer* R = FSlateApplication::Get().GetRenderer())
            return Measured.Add(Id, R->GetFontMeasureService()->Measure(T, F));
    return FVector2D(T.Len() * Size * Sc * 0.55f, Size * Sc * 1.2f);
}

void AFirebirdHUD::Txt(const FString& T, float Size, const FLinearColor& C, float X, float Y, int32 Align, bool bBold, bool bShadow)
{
    if (T.IsEmpty() || C.A <= 0.01f) return;
    if (Align == 2) X -= Measure(T, Size, bBold).X;
    FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(T), FBFont(Size * Sc * 0.75f, bBold), C);
    Item.bCentreX = Align == 1;
    if (bShadow) Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f * C.A), FVector2D(1.5f, 1.5f) * FMath::Max(1.f, Sc));
    Canvas->DrawItem(Item);
}

void AFirebirdHUD::Plate(float X, float Y, float W, float H, float Alpha, bool bRim)
{
    DrawRect(FBUI::A(FBUI::Soot, Alpha), X, Y, W, H);
    if (bRim) DrawRect(FBUI::A(FBUI::Ember, FMath::Min(1.f, Alpha + 0.1f)), X, Y, 3.f * Sc, H);
}

void AFirebirdHUD::Key(const FString& Cap, float X, float Y, float Alpha)
{
    const FVector2D Sz = Measure(Cap, 13.f);
    const float W = FMath::Max(26.f * Sc, Sz.X + 14.f * Sc), H = 24.f * Sc;
    DrawRect(FLinearColor(0.93f, 0.85f, 0.70f, 0.95f * Alpha), X, Y, W, H);
    DrawRect(FLinearColor(0.55f, 0.40f, 0.25f, 0.95f * Alpha), X, Y + H - 3.f * Sc, W, 3.f * Sc);
    Txt(Cap, 13.f, FLinearColor(0.12f, 0.06f, 0.03f, Alpha), X + W * 0.5f, Y + 3.f * Sc, 1, true, false);
}

// the controls, keycap and what it does, in two columns
void AFirebirdHUD::DrawControls(float X, float Y, float Alpha, bool bMouseRow)
{
    struct FRow { const TCHAR* Cap; const TCHAR* What; };
    const UFirebirdSession* Session = UFirebirdSession::Get(this);
    if (Session && Session->bUsingPad)
    {
        static const FRow Pad[] = {
            { TEXT("L STICK"), TEXT("Move") },          { TEXT("R STICK"), TEXT("Look and aim") },
            { TEXT("A"), TEXT("Jump") },                { TEXT("RT"), TEXT("Shoot sparks") },
            { TEXT("RB"), TEXT("Dash (2 charges)") },    { TEXT("LB"), TEXT("Fist: finish a stunned enemy") },
            { TEXT("B / R3"), TEXT("Crouch / slide") },          { TEXT("START"), TEXT("Pause menu") },
            { TEXT("LT"), TEXT("Aim down the sights") },         { TEXT("X"), TEXT("Reload / take a weapon") },
            { TEXT("Y"), TEXT("Next weapon") },          { TEXT("D-PAD UP"), TEXT("Bell Blaster in Siege") },
            { TEXT("D-PAD < >"), TEXT("Look slower / faster") },
        };
        const int32 PadCount = UE_ARRAY_COUNT(Pad) - (bMouseRow ? 0 : 1);
        for (int32 i = 0; i < PadCount; ++i)
        {
            const float Cx = X + (i % 2) * 330.f * Sc, Cy = Y + (i / 2) * 32.f * Sc;
            Key(Pad[i].Cap, Cx, Cy, Alpha);
            Txt(Pad[i].What, 15.f, FBUI::A(FBUI::Cream, Alpha), Cx + 108.f * Sc, Cy + 2.f * Sc, 0, false);
        }
        return;
    }
    static const FRow Rows[] = {
        { TEXT("W A S D"), TEXT("Move") },          { TEXT("MOUSE"), TEXT("Look and aim") },
        { TEXT("SPACE"), TEXT("Jump") },            { TEXT("LEFT CLICK"), TEXT("Shoot sparks") },
        { TEXT("SHIFT"), TEXT("Dash (2 charges)") },{ TEXT("RIGHT CLICK"), TEXT("Aim down the sights") },
        { TEXT("F"), TEXT("Fist: finish a stunned enemy") }, { TEXT("R"), TEXT("Reload") },
        { TEXT("CTRL"), TEXT("Slide (while running)") }, { TEXT("ESC"), TEXT("Pause menu") },
        { TEXT("1 2 3 WHEEL"), TEXT("Switch weapon") },  { TEXT("E"), TEXT("Take a weapon") },
        { TEXT("Q"), TEXT("Bell Blaster in Siege") },
        { TEXT("[   ]"), TEXT("Mouse slower / faster") },
    };
    const int32 Count = UE_ARRAY_COUNT(Rows) - (bMouseRow ? 0 : 1);
    for (int32 i = 0; i < Count; ++i)
    {
        const float Cx = X + (i % 2) * 330.f * Sc, Cy = Y + (i / 2) * 32.f * Sc;
        Key(Rows[i].Cap, Cx, Cy, Alpha);
        Txt(Rows[i].What, 15.f, FBUI::A(FBUI::Cream, Alpha), Cx + 108.f * Sc, Cy + 2.f * Sc, 0, false);
    }
}

void AFirebirdHUD::Say(const FString& Text, float Seconds, FLinearColor Color)
{
    Banner = Text;
    BannerT = Seconds;
    BannerColor = Color;
}

void AFirebirdHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas) return;
    const float W = Canvas->ClipX, H = Canvas->ClipY;
    Sc = FMath::Min(H / 720.f, W / 1000.f);
    const float S = Sc, Dt = GetWorld()->GetDeltaSeconds();
    AFirebirdCharacter* P = Cast<AFirebirdCharacter>(GetOwningPawn());
    if (UFirebirdSession* Session = UFirebirdSession::Get(this); Session && Session->InMenu())
    {
        // the menu is about the menu: hide our own Firebird (the gun) behind it
        if (P && !P->IsHidden()) { P->SetActorHiddenInGame(true); bHidPawnForMenu = true; }
        PlayT = 0.f;
        DrawMenu(Session);
        return;
    }
    if (P && bHidPawnForMenu) { P->SetActorHiddenInGame(false); bHidPawnForMenu = false; }
    // the pause menu goes over whatever the play HUD draws (also over the knocked-down card)
    UFirebirdSession* Paused = UFirebirdSession::Get(this);
    if (!Paused || !Paused->bPaused) { Paused = nullptr; MenuItems.Reset(); }
    ON_SCOPE_EXIT { if (Paused) DrawMenu(Paused); };
    if (!P || Paused) return;   // the play HUD steps aside for the pause menu
    PlayT += Dt;
    const float Cx = W * 0.5f, Cy = H * 0.5f;
    BannerT = FMath::Max(0.f, BannerT - Dt);
    BigT = FMath::Max(0.f, BigT - Dt);

    // damage: a crimson flush at the edges, and a wedge toward whoever hurt you
    if (P->DamageFlash > 0.f)
    {
        const float A = P->DamageFlash * 0.6f, E = 48.f * S;
        for (int32 k = 0; k < 6; ++k)   // soft edge: stacked thin bands fading inward
        {
            const float B = E * (k + 1) / 6.f, Ak = A * (1.f - k / 6.f) * 0.35f;
            const FLinearColor C(0.8f, 0.02f, 0.01f, Ak);
            DrawRect(C, 0, 0, W, B); DrawRect(C, 0, H - B, W, B); DrawRect(C, 0, 0, B, H); DrawRect(C, W - B, 0, B, H);
        }
    }
    if (P->HurtDirT > 0.f)
    {
        const FVector To = (P->LastHurtFrom - P->GetActorLocation()).GetSafeNormal2D();
        const float RelA = FMath::DegreesToRadians(To.Rotation().Yaw - P->GetControlRotation().Yaw);
        const FVector2D D(FMath::Sin(RelA), -FMath::Cos(RelA));
        const FVector2D At = FVector2D(Cx, Cy) + D * 110.f * S;
        const FVector2D Side(-D.Y, D.X);
        const FLinearColor C(1.f, 0.15f, 0.05f, P->HurtDirT);
        for (int32 k = -3; k <= 3; ++k)   // a short arc facing the attacker
        {
            const FVector2D A0 = At + Side * (k * 9.f * S) - D * (FMath::Abs(k) * 2.f * S);
            const FVector2D A1 = At + Side * ((k + 1) * 9.f * S) - D * (FMath::Abs(k + 1) * 2.f * S);
            if (k < 3) DrawLine(A0.X, A0.Y, A1.X, A1.Y, C, 5.f * S);
        }
    }
    // a release: a gold flush, and the heal said out loud near the top (never over the Hollow)
    if (P->ReleaseFlash > 0.f)
    {
        const float A = FMath::Min(1.f, P->ReleaseFlash * 2.f), Ty = H * 0.2f;
        DrawRect(FLinearColor(1.f, 0.7f, 0.2f, P->ReleaseFlash * 0.08f), 0, 0, W, H);
        Txt(TEXT("LIGHT RELEASED"), 26.f, FBUI::A(FBUI::Gold, A), Cx, Ty, 1);
        DrawRect(FBUI::A(FBUI::Gold, A), Cx - 90.f * S, Ty + 38.f * S, 180.f * S, 2.f * S);
        Txt(FString::Printf(TEXT("+%.0f HEALTH   +%d SPARKS"), P->LastReleaseHeal, P->ReleaseSparks), 16.f, FBUI::A(FBUI::Cream, A), Cx, Ty + 46.f * S, 1);
    }

    if (P->bDead)
    {
        DrawRect(FLinearColor(0.04f, 0.012f, 0.006f, 0.72f), 0, Cy - 80 * S, W, 160 * S);
        DrawRect(FBUI::A(FBUI::Ember, 0.9f), 0, Cy - 80 * S, W, 2 * S);
        DrawRect(FBUI::A(FBUI::Ember, 0.9f), 0, Cy + 78 * S, W, 2 * S);
        Txt(TEXT("KNOCKED DOWN"), 46.f, FBUI::Blood, Cx, Cy - 56 * S, 1);
        Txt(TEXT("It only burns brighter. Rising in a moment..."), 20.f, FBUI::Cream, Cx, Cy + 14 * S, 1, false);
        return;
    }

    // scope, crosshair, hit marks and damage numbers: FBWeaponHud.cpp
    const AHollow* Rel = P->ReleaseTarget();
    DrawAim(P, Rel != nullptr);
    if (Rel)
    {
        const UFirebirdSession* Ses = UFirebirdSession::Get(this);
        const FString Prompt = (Ses && Ses->bUsingPad) ? TEXT("LB  -  RELEASE THE LIGHT") : TEXT("F  -  RELEASE THE LIGHT");
        const float Pw = Measure(Prompt, 20.f).X + 36 * S;
        const float Pulse = 0.75f + 0.25f * FMath::Sin(GetWorld()->GetTimeSeconds() * 8.f);
        const float Py = H * .7f;   // low, so it never covers the Hollow you are walking up to
        DrawRect(FLinearColor(0.06f, 0.03f, 0.01f, 0.8f), Cx - Pw * 0.5f, Py, Pw, 38 * S);
        DrawRect(FBUI::A(FBUI::Gold, Pulse), Cx - Pw * 0.5f, Py, Pw, 2 * S);
        DrawRect(FBUI::A(FBUI::Gold, Pulse), Cx - Pw * 0.5f, Py + 36 * S, Pw, 2 * S);
        Txt(Prompt, 20.f, FBUI::Gold, Cx, Py + 6 * S, 1);
    }

    // ---- the play HUD -------------------------------------------------------------------------
    // No boxes: a soft shade along the bottom edge carries the numbers over any floor. Health and
    // dash sit bottom-left, the weapon's sparks bottom-right beside the weapon, the wave top-right.
    const UFirebirdSession* PadSes = UFirebirdSession::Get(this);
    const bool bPad = PadSes && PadSes->bUsingPad;
    const AFBHall* Hall = AFBHall::Get(GetWorld());
    const float M = 28.f * S, PlH = 76.f * S, Base = H - 26.f * S;
    const float Now = GetWorld()->GetTimeSeconds();
    const FLinearColor Black(0.f, 0.f, 0.f);
    FadeDown(Black, 0, H - 120.f * S, W, 120.f * S, 0.f, 0.6f);

    // health: the number over a bar. What was just lost stays pale for a beat, then drains away,
    // so a hit can be read after it lands. Low health turns it red and pulses the screen edge.
    const float Hp = FMath::Clamp(P->Health / P->MaxHealth, 0.f, 1.f);
    if (HpShown < 0.f) HpShown = HpGhost = HpLast = Hp;
    if (Hp < HpLast - 0.001f) HpGhostHold = 0.45f;
    HpLast = Hp;
    HpShown = FMath::FInterpTo(HpShown, Hp, Dt, 18.f);
    HpGhostHold = FMath::Max(0.f, HpGhostHold - Dt);
    if (HpGhost <= Hp) HpGhost = Hp;
    else if (HpGhostHold <= 0.f) HpGhost = FMath::FInterpConstantTo(HpGhost, Hp, Dt, 0.7f);
    const bool bLowHp = P->Health <= 25.f;
    const float LowPulse = bLowHp ? 0.6f + 0.4f * FMath::Sin(Now * 7.f) : 1.f;
    if (bLowHp)
    {
        const float A = 0.16f + 0.1f * FMath::Sin(Now * 5.f), E = 60.f * S;
        for (int32 k = 0; k < 4; ++k)
        {
            const float B = E * (k + 1) / 4.f;
            const FLinearColor C(0.8f, 0.02f, 0.01f, A * (1.f - k / 4.f) * 0.5f);
            DrawRect(C, 0, 0, W, B); DrawRect(C, 0, H - B, W, B); DrawRect(C, 0, 0, B, H); DrawRect(C, W - B, 0, B, H);
        }
    }
    const float BarW = 250.f * S, BarH = 10.f * S, BarY = Base - BarH;
    const FLinearColor HpCol = bLowHp ? FBUI::Blood : (P->ReleaseFlash > 0.f ? FBUI::Gold : FBUI::Cream);
    Txt(FString::FromInt(FMath::Max(0, FMath::CeilToInt(P->Health))), 44.f, FBUI::A(HpCol, LowPulse), M, BarY - 60.f * S);
    DrawRect(FBUI::A(Black, 0.6f), M - S, BarY - S, BarW + 2.f * S, BarH + 2.f * S);
    DrawRect(FBUI::A(FBUI::Cream, 0.85f), M, BarY, BarW * HpGhost, BarH);
    DrawRect(bLowHp ? FBUI::Blood : FBUI::HealthBar, M, BarY, BarW * HpShown, BarH);
    DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.2f), M, BarY, BarW * HpShown, 3.f * S);
    for (int32 k = 1; k < 4; ++k) DrawRect(FBUI::A(Black, 0.5f), M + BarW * k / 4.f, BarY, FMath::Max(1.f, S), BarH);

    // dash: one pip per charge above the right end of the health bar
    {
        const float PipW = 40.f * S, PipH = 7.f * S, Gap = 5.f * S, PipY = BarY - 17.f * S;
        const float PipsX = M + BarW - P->DashCharges * (PipW + Gap) + Gap;
        for (int32 i = 0; i < P->DashCharges; ++i)
        {
            const float Fill = FMath::Clamp(P->DashCharge - i, 0.f, 1.f), X = PipsX + i * (PipW + Gap);
            DrawRect(FBUI::A(Black, 0.6f), X - S, PipY - S, PipW + 2.f * S, PipH + 2.f * S);
            DrawRect(Fill >= 1.f ? FBUI::Ember : FLinearColor(0.5f, 0.24f, 0.07f), X, PipY, PipW * Fill, PipH);
            if (Fill >= 1.f) DrawRect(FLinearColor(1.f, 0.85f, 0.5f, 0.5f), X, PipY, PipW, 2.f * S);
        }
        // the key shows while it is new, and again whenever no dash is ready
        const bool bShowKey = PlayT < 20.f || P->DashCharge < 1.f;
        Txt(bShowKey ? (bPad ? TEXT("DASH  RB") : TEXT("DASH  SHIFT")) : TEXT("DASH"), 11.f, FBUI::Brass, PipsX - 8.f * S, PipY - 5.f * S, 2);
        if (P->bSliding) Txt(TEXT("SLIDING"), 14.f, FBUI::Gold, M + BarW + 16.f * S, BarY - 6.f * S);
    }

    // the weapons you carry, what is loaded and what you could pick up: FBWeaponHud.cpp
    DrawArms(P, bPad, Rel != nullptr);

    // teammates: a name tag and a health bar over each other Firebird, in their colour
    int32 Players = 0;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        AFirebirdCharacter* T = *It;
        Players++;
        if (Hall)
        {
            const float Y = (62 + 28 * T->PlayerIndex) * S;
            const FLinearColor Tint = FMath::Lerp(AFirebirdCharacter::PlayerColor(T->PlayerIndex), FBUI::Cream, .4f);
            DrawRect(FBUI::A(FBUI::Soot,.76f), M,Y,144*S,25*S);
            DrawRect(Tint,M,Y,3*S,25*S);
            Txt(FString::Printf(TEXT("P%d%s"), T->PlayerIndex+1, T == P ? TEXT("  YOU") : Hall->Rival == T ? TEXT("  AI") : TEXT("")),14,Tint,M+10*S,Y+3*S);
            Txt(T->bDead ? TEXT("DOWN") : FString::FromInt(T->HallScore),14,FBUI::Cream,M+134*S,Y+3*S,2);
        }
        if (T == P) continue;
        const FVector Sp = Project(T->GetActorLocation() + FVector(0, 0, 140));
        if (Sp.Z <= 0.f) continue;   // behind the camera
        const FLinearColor C = FMath::Lerp(AFirebirdCharacter::PlayerColor(T->PlayerIndex), FBUI::Cream, .4f);
        const FString Name = T->bDead ? FString::Printf(TEXT("P%d  DOWN"), T->PlayerIndex + 1) : FString::Printf(TEXT("P%d"), T->PlayerIndex + 1);
        Txt(Name, 16.f, C, Sp.X, Sp.Y - 28 * S, 1);
        DrawRect(FBUI::A(Black, 0.6f), Sp.X - 29 * S, Sp.Y - 3 * S, 58 * S, 8 * S);
        DrawRect(C, Sp.X - 28 * S, Sp.Y - 2 * S, 56 * S * FMath::Clamp(T->Health / T->MaxHealth, 0.f, 1.f), 6 * S);
    }

    // top-right: the arena's wave, and who you are when others are playing
    AFBRange* R = Hall ? nullptr : AFBRange::Get(GetWorld());
    if (Hall)
    {
        const bool Rush = Hall->Competitive();
        const FLinearColor Accent = Rush ? FBUI::Gold : FBUI::Aether;
        const float Y = 22*S;
        DrawRect(FBUI::A(FBUI::Soot,.82f), M,Y,144*S,34*S);
        Spaced(Hall->bMarch ? TEXT("MISSION") : Hall->bArena ? TEXT("FREE FOR ALL") : Hall->bMission ? TEXT("FURNACE") : Hall->bHorde ? TEXT("ZOMBIES") : Hall->bDuel ? TEXT("DUEL") : Rush ? TEXT("SPARK RUSH") : TEXT("SIEGE"), 14, Accent,M+10*S,Y+8*S,2*S);
        if (!Rush && Hall->Winner < 0 && !Hall->bWaiting)
        {
            const float Wait = P->BellRemaining();
            const float Right = W-M, Top = H-118*S;
            const FString Key = bPad ? TEXT("D-UP") : TEXT("Q");
            const FString Bell = Wait > 0 ? FString::Printf(TEXT("BELL    %.1f s"),Wait) : Key + TEXT("   BELL BLASTER");
            if (P->Sparks<=0 && !Hall->Countdown && !P->bDead)
                Txt(bPad ? TEXT("D-UP to crack    /    LB to rescue for sparks") : TEXT("Q to crack    /    F to rescue for sparks"),
                    16,FBUI::Gold,Cx,H-94*S,1);
            Txt(Bell,14,Wait > 0 ? FBUI::Cream : FBUI::Aether,Right,Top,2);
            DrawRect(FBUI::Soot,Right-135*S,Top+21*S,135*S,3*S);
            DrawRect(FBUI::Aether,Right-135*S,Top+21*S,135*S*FMath::Clamp(1.f-Wait/P->BellDuration(),0.f,1.f),3*S);
            const TCHAR* Titles[] = { TEXT("QUICKSILVER"), TEXT("ECHO"), TEXT("DAWNHEART") };
            const FLinearColor Colors[] = { FBUI::Gold, FBUI::Aether, FLinearColor(.50f,.62f,.32f) };
            int32 Row = 0;
            for (int32 i=0;i<3;++i)
            {
                const int32 Rank = P->Rank(i+1);
                if (Rank) Txt(FString::Printf(TEXT("%s    %d"),Titles[i],Rank),13,Colors[i],Right,Y+22*S*Row++,2);
            }
            if (Hall->OffersBlessing())
            {
                const int32 Pick = P->Choice(Hall->Wave);
                const float TopY = H*.68f;
                if (!Pick)
                {
                    const TCHAR* Perks[] = { TEXT("Reload 0.2 s sooner"),TEXT("Bell returns 1.5 s sooner"),TEXT("Rescue +10 HP, allies +5") };
                    const TCHAR* Pad[] = {TEXT("LEFT"), TEXT("DOWN"), TEXT("RIGHT")};
                    DrawRect(FBUI::A(FBUI::Soot,.93f),Cx-370*S,TopY,740*S,145*S);
                    Spaced(TEXT("CHOOSE A BLESSING"),17,FBUI::Cream,Cx-107*S,TopY+9*S,2*S);
                    for (int32 i=0;i<3;++i)
                    {
                        const float X = Cx + (i-1)*240*S;
                        DrawRect(FBUI::A(Colors[i],.09f),X-116*S,TopY+38*S,232*S,71*S);
                        DrawRect(Colors[i],X-116*S,TopY+38*S,232*S,2*S);
                        const FString Bind = bPad ? FString(Pad[i]) : FString::FromInt(i+1);
                        Txt(Bind+TEXT("   ")+Titles[i],16,Colors[i],X,TopY+50*S,1);
                        Txt(Perks[i],14,FBUI::Cream,X,TopY+79*S,1);
                    }
                    Txt(TEXT("Stacks for this run    /    Quicksilver if time runs out"),13,FBUI::Brass,Cx,TopY+116*S,1);
                }
                else
                {
                    DrawRect(FBUI::A(FBUI::Soot,.92f),Cx-150*S,TopY,300*S,42*S);
                    Txt(FString::Printf(TEXT("%s    /    RANK %d"),Titles[Pick-1],P->Rank(Pick)),17,Colors[Pick-1],Cx,TopY+10*S,1);
                }
            }
        }
        FString Goal;
        if (Hall->bWaiting)
        {
            Goal = PadSes ? PadSes->HostDetails() : FString();
            if (Goal.IsEmpty()) Goal = TEXT("Waiting for a friend    /    Join from Play LAN");
            else Goal += PadSes->bPrivate ? TEXT("    /    Join by Code") : TEXT("    /    Waiting for a friend");
        }
        else if (Hall->Winner >= 0) Goal = FString::Printf(TEXT("Next round in %d     /     %s for menu"), Hall->Countdown, bPad ? TEXT("START") : TEXT("ESC"));
        else if (Hall->bFinale)
        {
            if (Hall->bMarch && SaidLeg < 100)
            {
                SaidLeg = 100;
                Say(TEXT("RECKONER: ASHGATE: 97% COUNTED. REMAINDER: ONE FLAME."), 4.5f, FB::Crimson);
                FB::Sound2D(this, TEXT("riley_radio"), .6f);
            }
            const auto* Boss = Hall->Titan;
            Goal = FString::Printf(TEXT("THE FORGE TITAN RISES    /    %d"),Hall->Countdown);
            if (IsValid(Boss))
            {
                const bool Windup = Boss->State == EHollowState::Windup;
                const float Reach = FVector::Dist2D(Boss->GetActorLocation(),P->GetActorLocation()) - Boss->Radius();
                Goal = Boss->LifeFraction > .5f ? TEXT("FORGE TITAN    /    I") : TEXT("FORGE TITAN    /    II");
                FString Cue;
                if (Boss->IsCracked()) Cue = bPad ? TEXT("Move close    /    LB to free the Titan") : TEXT("Move close    /    F to free the Titan");
                else if (Boss->PulseAt >= 0 && Reach > 0)
                    Cue = Reach < AForgeTitan::PulseSpeed*.39f ? TEXT("JUMP NOW") : TEXT("Jump over the red ring");
                else if (Windup && Boss->bPulse) Cue = TEXT("Shockwave    /    Get ready to jump");
                else if (Windup) Cue = Boss->MarkedSeat == P->PlayerIndex ? TEXT("Marked    /    Dodge sideways") : FString::Printf(TEXT("P%d marked    /    Move clear"),Boss->MarkedSeat+1);
                const FLinearColor Tone = Boss->IsCracked() ? FBUI::Gold : FBUI::Ember;
                DrawRect(FBUI::A(FBUI::Soot,.9f),Cx-185*S,Y+36*S,370*S,10*S);
                DrawRect(Tone,Cx-182*S,Y+38*S,364*S*Boss->LifeFraction,6*S);
                DrawRect(FBUI::Soot,Cx-S,Y+37*S,2*S,8*S);
                if (!Cue.IsEmpty())
                {
                    const float Box = Measure(Cue,16).X + 30*S;
                    DrawRect(FBUI::A(FBUI::Soot,.86f),Cx-Box/2,Y+50*S,Box,32*S);
                    Txt(Cue,16,FBUI::Cream,Cx,Y+56*S,1);
                }
            }
        }
        else if (Hall->bMarch)
        {
            const FVector Site = Hall->Beacon();
            const FVector Delta = Site - P->GetActorLocation();
            Goal = Hall->Stop().Goal;
            if (SaidLeg < Hall->Step && PlayT > 1.f)        // each line once, as its leg begins; a second try stays quiet
            {
                SaidLeg = Hall->Step;
                const FString Line = Hall->Stop().Radio;
                Say(Line, 5.f, Line.StartsWith(TEXT("ODO")) ? FBUI::Gold : FBUI::Aether);
                FB::Sound2D(this, TEXT("riley_radio"), .6f);
                UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Line);
            }
            if (Hall->Left) Goal += FString::Printf(TEXT("      |      %d LEFT"), Hall->Left);
            if (Hall->Countdown) Goal += FString::Printf(TEXT("      |      BLESSING  %d"), Hall->Countdown);
            if (Delta.X > 300.f)        // which way, until you are there
            {
                const FVector Marker = Project(Site+FVector(0,0,230));
                const bool RightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y))>0;
                const float X = Marker.Z>0 ? FMath::Clamp(float(Marker.X),70*S,W-70*S) : RightSide ? W-70*S : 70*S;
                const float My = Marker.Z>0 ? FMath::Clamp(float(Marker.Y),105*S,Cy-60*S) : Cy-60*S;      // above the middle, clear of your aim
                const FString Far = FString::Printf(TEXT("%s%dm"),Marker.Z>0 ? TEXT("") : RightSide ? TEXT(">> ") : TEXT("<< "),FMath::CeilToInt(Delta.Size2D()/100));
                const float Box = Measure(Far,14).X + 18*S;
                DrawRect(FBUI::A(FBUI::Soot,.7f),X-Box/2,My,Box,24*S);
                DrawRect(FBUI::Gold,X-Box/2,My+24*S,Box,2*S);
                Txt(Far,14,FBUI::Gold,X,My+3*S,1);
            }
        }
        else if (Hall->bMission && !Hall->Countdown)
        {
            Goal = FString::Printf(TEXT("RELAY %d / 3    %s    |    %d LEFT"),Hall->Wave,
                Hall->Charge == 100 ? TEXT("SECURED") : *FString::Printf(TEXT("HOLD %d%%"),Hall->Charge), Hall->Left);
            if (Hall->Charge < 100)
            {
                const FVector Site = Hall->Beacon();
                const FVector Marker = Project(Site+FVector(0,0,150));
                const FVector Delta = Site - P->GetActorLocation();
                const bool Inside = Delta.Size2D() <= 240;
                const bool RightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y))>0;
                const float X = Inside ? Cx : Marker.Z>0 ? FMath::Clamp(float(Marker.X),100*S,W-100*S) : RightSide ? W-100*S : 100*S;
                const float My = Inside ? H*.78f : Marker.Z>0 ? FMath::Clamp(float(Marker.Y),125*S,H-155*S) : Cy;
                DrawRect(FBUI::A(FBUI::Soot,.86f),X-78*S,My-3*S,156*S,30*S);
                Txt(Inside ? FString(TEXT("HOLD HERE")) : FString::Printf(TEXT("%s RELAY   %dm"),Marker.Z>0 ? TEXT("") : RightSide ? TEXT(">>") : TEXT("<<"),FMath::CeilToInt(Delta.Size2D()/100)),15,FBUI::Aether,X,My,1);
                DrawRect(FBUI::Aether,X-78*S,My+24*S,1.56f*Hall->Charge*S,3*S);
            }
        }
        else if (Hall->bHorde && !Hall->Countdown)
            Goal = FString::Printf(TEXT("SWARM  %d / %d    |    %d LEFT    |    KEEP ONE PLAYER UP"),Hall->Wave,AFBHall::HordeWaves,Hall->Left);
        else if ((Hall->bMission || Hall->bHorde) && Hall->Countdown)
            Goal = FString::Printf(TEXT("%s    /    %d"), Hall->Wave ? TEXT("REGROUP") : Hall->bMission ? TEXT("HOLD EACH RELAY FOR 4 SECONDS") : TEXT("SURVIVE FIVE SWARMS"),Hall->Countdown);
        else if (Hall->bArena) Goal = Hall->Countdown ? FString::Printf(TEXT("CINDER YARD    /    %d"),Hall->Countdown) : TEXT("FREE FOR ALL    /    FIRST TO 8 TAGS");
        else if (Hall->bDuel) Goal = Hall->Countdown ? FString::Printf(TEXT("DUEL STARTS IN %d"), Hall->Countdown) : TEXT("FIRST TO 3 TAGS");
        else if (Hall->Countdown > 0) Goal = FString::Printf(TEXT("%s    /    %d"), Rush ? TEXT("First to beat 10") : Hall->Wave ? TEXT("Wave clear!   Regroup") : TEXT("Defend the hall for 3 waves"), Hall->Countdown);
        else if (Rush) Goal = FString::Printf(TEXT("FIRST TO %d    /    BEAT THE CREWS"), AFBHall::Goal);
        else Goal = FString::Printf(TEXT("WAVE  %d / %d      |      %d LEFT"), Hall->Wave, AFBHall::Waves, Hall->Left);
        if (!Rush && !Hall->bWaiting && Hall->Wave == 0 && Hall->Countdown)
            Txt(bPad ? TEXT("LB on a stunned enemy heals your team") : TEXT("F on a stunned enemy heals your team"),16,FBUI::Aether,Cx,Y+46*S,1);
        const float Pw = Hall->bFinale && Hall->Winner < 0 ? 370*S : Measure(Goal,16).X + 46*S;
        DrawRect(FBUI::A(FBUI::Soot,.84f),Cx-Pw/2,Y,Pw,37*S);
        DrawRect(Accent,Cx-Pw/2,Y,Pw,2*S);
        Txt(Goal,16,FBUI::Cream,Cx,Y+8*S,1);
        if (Hall->Winner >= 0)
        {
            const FString Result = Hall->RivalSkill ? (Hall->Winner == 1 ? TEXT("YOU WIN") : TEXT("RIVAL WINS")) :
                Hall->bHorde ? (Hall->Winner == 5 ? TEXT("OVERRUN") : TEXT("SURVIVED")) :
                Hall->bMission ? TEXT("FURNACE ONLINE") : Hall->Winner == 0 ? (AFBHall::IsTown(GetWorld()) ? TEXT("TOWN SAVED") : TEXT("HALL RESTORED")) : FString::Printf(TEXT("P%d WINS"), Hall->Winner);
            DrawRect(FBUI::A(FBUI::Soot,.84f),0,Cy-70*S,W,140*S);
            Txt(Result,54,Accent,Cx,Cy-55*S,1);
            if (Hall->ReleasedBy) Txt(FString::Printf(TEXT("P%d FREED THE FORGE TITAN"),Hall->ReleasedBy),16,FBUI::Gold,Cx,Cy+25*S,1);
            else Spaced(Hall->bArena ? TEXT("CINDER YARD") : Hall->bHorde || Hall->bMission ? TEXT("THE FURNACE") : TEXT("A S H G A T E"),13,FBUI::Cream,Cx-74*S,Cy+26*S,4*S);
        }
    }
    const bool bWave = R && R->Wave > 0 && !R->bArenaClear;
    {
        const float Rx = W - M;
        float Ty = 22.f * S;
        if (bWave)
        {
            const FString Left = FString::FromInt(R->HollowsLeft);
            Txt(FString::Printf(TEXT("WAVE %d OF %d"), R->Wave, R->WaveCount), 13.f, FBUI::Brass, Rx, Ty, 2);
            Txt(Left, 38.f, FBUI::Cream, Rx, Ty + 16.f * S, 2);
            Txt(R->HollowsLeft == 1 ? TEXT("ENEMY LEFT") : TEXT("ENEMIES LEFT"), 12.f, FBUI::Brass, Rx - Measure(Left, 38.f).X - 10.f * S, Ty + 42.f * S, 2);
            FadeRight(FBUI::Ember, Rx - 150.f * S, Ty + 68.f * S, 150.f * S, 2.f * S, 0.f, 1.f);
            Ty += 78.f * S;
        }
        if (!Hall && Players > 1)
            Txt(FString::Printf(TEXT("YOU ARE P%d  -  %d PLAYERS"), P->PlayerIndex + 1, Players), 13.f, AFirebirdCharacter::PlayerColor(P->PlayerIndex), Rx, Ty, 2);
    }

    // Keep the victory and the way home visible until the player leaves the arena.
    const bool bArenaClear = R && R->bArenaClear;
    if (BigT > 0.f || bArenaClear)
    {
        const float A = bArenaClear ? 1.f : FMath::Min(1.f, BigT);
        FString Head = BigText, Sub;
        BigText.Split(TEXT("  "), &Head, &Sub);
        DrawRect(FLinearColor(0.06f, 0.025f, 0.01f, 0.7f * A), 0, Cy - 110 * S, W, 170 * S);
        DrawRect(FBUI::A(FBUI::Ember, A), 0, Cy - 110 * S, W, 3 * S);
        DrawRect(FBUI::A(FBUI::Ember, A), 0, Cy + 57 * S, W, 3 * S);
        Txt(Head.IsEmpty() ? BigText : Head, 56.f, FBUI::A(FBUI::Gold, A), Cx, Cy - 96 * S, 1);
        if (!Sub.IsEmpty()) Txt(FString::Printf(TEXT("TIME  %s"), *Sub), 24.f, FBUI::A(FBUI::Cream, A), Cx, Cy - 12 * S, 1);
        const bool bUsingPad = PadSes && PadSes->bUsingPad;
        Txt(bUsingPad ? TEXT("Press START for the menu") : TEXT("Press Esc for the menu"),
            20.f, FBUI::A(FBUI::Cream, A), Cx, Cy + 24 * S, 1);
    }

    // Riley on the radio: a centred plate at the top, the speaker tagged
    if (BannerT > 0.f && !Banner.IsEmpty())
    {
        const float A = FMath::Min(1.f, BannerT * 2.f);
        FString Who, Line = Banner;
        if (Banner.Split(TEXT(": "), &Who, &Line) && Who.Len() > 12) { Who.Reset(); Line = Banner; }
        const float Tag = Who.IsEmpty() ? 0.f : Measure(Who, 15.f).X + 20 * S;
        const float Lw = Measure(Line, 19.f, false).X;
        const float Pw = FMath::Min(W - 40 * S, Tag + Lw + 40 * S), Px = Cx - Pw * 0.5f, Py = (Hall ? 76 : 18) * S;
        DrawRect(FLinearColor(0.02f, 0.03f, 0.035f, 0.78f * A), Px, Py, Pw, 44 * S);
        DrawRect(FBUI::A(BannerColor, A), Px, Py, 3 * S, 44 * S);
        if (!Who.IsEmpty()) Txt(Who, 15.f, FBUI::A(BannerColor, A), Px + 18 * S, Py + 12 * S);
        Txt(Line, 19.f, FBUI::A(FBUI::Cream, A), Px + 18 * S + Tag, Py + 10 * S, 0, false);
    }

    // the controls, for the first seconds of play (and no arena yet), then they fade away
    bool bFight = Hall || bWave;   // the card never covers a fight
    if (PlayT < 16.f)
        for (TActorIterator<AHollow> It(GetWorld()); It && !bFight; ++It)
            bFight = FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) < 2600.f;
    CtlFade = FMath::FInterpTo(CtlFade, (PlayT < 16.f && !bFight) ? 1.f : 0.f, Dt, 4.f);
    const float CtlA = CtlFade;
    if (CtlA > 0.02f)
    {
        const float Cw = 670 * S, Cxl = M, Cyt = H - M - PlH - 226 * S;
        DrawRect(FBUI::A(FBUI::Soot, 0.72f * CtlA), Cxl, Cyt, Cw, 214 * S);
        DrawRect(FBUI::A(FBUI::Ember, CtlA), Cxl, Cyt, Cw, 2 * S);
        DrawControls(Cxl + 20 * S, Cyt + 14 * S, CtlA, true);
    }
}

// ---- the menus: the title menu and the pause menu -----------------------------------------------
//
// One look for every screen: the scene stays visible on the right, a soot shade falls off from
// the left, and the list is plain type with an ember marker on the chosen row. One line under
// the list says what the chosen item does. The bottom edge says which buttons work here.

void AFirebirdHUD::Spaced(const FString& T, float Size, const FLinearColor& C, float X, float Y, float Gap)
{
    for (int32 i = 0; i < T.Len(); ++i)
    {
        const FString Ch = T.Mid(i, 1);
        if (Ch != TEXT(" ")) Txt(Ch, Size, C, X, Y, 0, true, false);
        X += (Ch == TEXT(" ") ? Size * Sc * 0.45f : Measure(Ch, Size).X) + Gap;
    }
}

// Vertex alpha makes a continuous fade without overlapping strips at fractional scales.
static void FBGradient(UCanvas* Canvas, float X, float Y, float W, float H, FLinearColor A, FLinearColor B, bool Down)
{
    FCanvasUVTri T, U;
    T.V0_Pos = U.V0_Pos = FVector2D(X,Y);
    T.V1_Pos = FVector2D(X+W,Y);
    T.V2_Pos = U.V1_Pos = FVector2D(X+W,Y+H);
    U.V2_Pos = FVector2D(X,Y+H);
    T.V0_Color = U.V0_Color = A;
    T.V2_Color = U.V1_Color = B;
    T.V1_Color = Down ? A : B;
    U.V2_Color = Down ? B : A;
    FCanvasTriangleItem Fade(T, GWhiteTexture);
    Fade.TriangleList.Add(U);
    Fade.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(Fade);
}

void AFirebirdHUD::FadeRight(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1)
{
    FBGradient(Canvas,X,Y,W,H,FBUI::A(C,A0),FBUI::A(C,A1),false);
}

void AFirebirdHUD::FadeDown(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1)
{
    FBGradient(Canvas,X,Y,W,H,FBUI::A(C,A0),FBUI::A(C,A1),true);
}

float AFirebirdHUD::KeyHint(const FString& Cap, const FString& What, float X, float Y, float Alpha)
{
    Key(Cap, X, Y, Alpha);
    X += FMath::Max(26.f * Sc, Measure(Cap, 13.f).X + 14.f * Sc) + 10.f * Sc;
    Txt(What, 15.f, FBUI::A(FBUI::Cream, 0.9f * Alpha), X, Y + 2.f * Sc, 0, false);
    return X + Measure(What, 15.f, false).X + 30.f * Sc;
}

void AFirebirdHUD::BuildMenuItems(UFirebirdSession* S)
{
    MenuItems.Reset();
    auto Add = [this](const TCHAR* Label, const TCHAR* Action, const FString& Why) -> FMenuItem&
    {
        FMenuItem& It = MenuItems.AddDefaulted_GetRef();
        It.Label = Label;
        It.Action = FName(Action);
        It.Why = Why;
        return It;
    };
    const ENetMode Net = GetWorld()->GetNetMode();
    const FString LeaveWhy = Net == NM_ListenServer ? TEXT("This closes your game for everyone who joined it.")
        : Net == NM_Client ? TEXT("You leave this game. The others keep playing.")
        : TEXT("Back to the title menu. This run is not saved.");
    switch (S->Screen)
    {
    case EFirebirdScreen::Foundry:
        Add(TEXT("FURNACE MISSION"),TEXT("furnace"),TEXT("Capture three relays and clear the Furnace with friends.")).Value = TEXT("HOST CO-OP");
        Add(TEXT("ZOMBIE SWARMS"),TEXT("horde"),TEXT("Hold out for five waves. Keep at least one player standing.")).Value = TEXT("HOST CO-OP");
        Add(TEXT("FREE FOR ALL"),TEXT("arena"),TEXT("Fight friends in Cinder Yard. First to eight tags wins.")).Value = TEXT("HOST 2-4");
        Add(TEXT("SOLO MISSION"),TEXT("solo_furnace"),TEXT("Restore power to all three relays alone."));
        Add(TEXT("SOLO ZOMBIES"),TEXT("solo_horde"),TEXT("Five swarms. One life. Use the ramps to escape."));
        Add(TEXT("JOIN A FRIEND"),TEXT("multiplayer"),TEXT("Find a friend's game or enter a private code."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Town:
        Add(TEXT("PLAY WITH"),TEXT("town_who"),TEXT("Switch between playing alone and hosting a game your friends can join.")).Value = S->bTownFriends ? TEXT("FRIENDS") : TEXT("ALONE");
    {
        static const TCHAR* Rows[][4] = {
            { TEXT("MISSION: TAKE BACK THE TOWN"), TEXT("march"), TEXT("WHOLE TOWN"), TEXT("From the town gate, through the market and over the canal, into the burning palace.") },
            { TEXT("DAWN: FIRST TORCHES"), TEXT("dawn"), TEXT("THE MARKET"), TEXT("The crews slip in with the morning mist. Hold the narrow market street.") },
            { TEXT("DAY: HOLD THE SQUARE"), TEXT("day"), TEXT("THE SQUARE"), TEXT("The palace has just caught fire. Keep them out of the square.") },
            { TEXT("DUSK: THE LAST BRIDGE"), TEXT("dusk"), TEXT("THE CANAL"), TEXT("The crews are cut off on the far bank. Win the bridge before dark.") },
            { TEXT("NIGHT: UNDER THE DOME"), TEXT("fire"), TEXT("THE PALACE"), TEXT("Everything is burning. Fight up the steps and under the dome.") },
            { TEXT("THE MORNING AFTER"), TEXT("ash"), TEXT("THE RUINS"), TEXT("The fire is out. Drive the last crews from the ash and fallen stone.") },
            { TEXT("THE SKYLARK: AIRSHIP DUEL"), TEXT("skylark"), TEXT("THE SKYLARK"), TEXT("An airship circling high over Ashgate: crate lanes on deck, a bridge that watches it all, a hold below.") } };
        for (const auto& Row : Rows)
            Add(Row[0], *((S->bTownFriends ? FString(TEXT("host_town_")) : FString(TEXT("town_"))) + Row[1]), Row[3]).Value = Row[2];
    }
        Add(TEXT("JOIN A FRIEND"),TEXT("multiplayer"),TEXT("Find a friend's game or enter a private code."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Duel:
        Add(TEXT("FIGHT AI"),TEXT("duel_ai"),TEXT("Pick a difficulty and fight offline."));
        Add(TEXT("FIGHT A FRIEND"),TEXT("host_duel"),TEXT("Host a public or private duel on your home network.")).Value = TEXT("HOST");
        Add(TEXT("JOIN A FRIEND"),TEXT("multiplayer"),TEXT("Find a DUEL or join by code on the same network.")).Value = TEXT("LAN");
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::DuelAI:
        Add(TEXT("ROOKIE"),TEXT("rookie"),TEXT("Slow reactions and short bursts."));
        Add(TEXT("RUNNER"),TEXT("runner"),TEXT("Moves more and reacts faster."));
        Add(TEXT("VETERAN"),TEXT("veteran"),TEXT("Quick reactions and steady aim."));
        Add(TEXT("CHAMPION"),TEXT("champion"),TEXT("Keeps the pressure on and dodges often."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Rival:
        Add(TEXT("ROOKIE"),TEXT("rookie"),TEXT("Slow reactions. Learn the hall and find your rhythm."));
        Add(TEXT("RUNNER"),TEXT("runner"),TEXT("A quicker rival who moves between throws."));
        Add(TEXT("VETERAN"),TEXT("veteran"),TEXT("Watches for stunned enemies and takes careful aim."));
        Add(TEXT("CHAMPION"),TEXT("champion"),TEXT("Reacts fast and dashes clear of incoming embers."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Multiplayer:
    {
        const TArray<FFirebirdLanRoom> Rooms = S->Rooms();
        for (const FFirebirdLanRoom& R : Rooms)
        {
            FMenuItem& It = Add(TEXT(""), TEXT("join"), FString());
            It.Label = TEXT("JOIN   ") + R.Host;
            It.Room = R.Room;
            const TCHAR* Activity = R.Activity == TEXT("march") ? TEXT("TOWN MISSION") : R.Activity == TEXT("furnace") ? TEXT("MISSION") : R.Activity == TEXT("horde") ? TEXT("ZOMBIES") :
                R.Activity == TEXT("arena") ? TEXT("FFA") : R.Activity == TEXT("duel") ? TEXT("DUEL") : R.Activity == TEXT("rush") ? TEXT("RUSH") : R.Activity == TEXT("siege") ? TEXT("SIEGE") : TEXT("COURSE");
            It.Value = FString::Printf(TEXT("%s    %d / %d"), Activity, R.Players, R.MaxPlayers);
            It.bEnabled = R.bSameBuild && R.Players < R.MaxPlayers;
            It.Why = !R.bSameBuild ? R.BuildMessage : (R.Players >= R.MaxPlayers ? FString(UFirebirdArcadeLan::MSG_FULL) : FString::Printf(TEXT("Join %s."), *R.Host));
        }
        Add(TEXT("HOST THE GOLDEN TOWN"),TEXT("town_lan"),TEXT("The mission and five levels, with up to four players.")).Value = TEXT("CO-OP");
        Add(TEXT("HOST MISSION"),TEXT("furnace"),TEXT("Hold three relays together in the Furnace.")).Value = TEXT("CO-OP");
        Add(TEXT("HOST ZOMBIES"),TEXT("horde"),TEXT("Survive five swarms together. If everyone falls, the run ends.")).Value = TEXT("SURVIVAL");
        Add(TEXT("HOST FREE FOR ALL"),TEXT("arena"),TEXT("Every player for themselves in Cinder Yard. First to eight tags.")).Value = TEXT("2-4 PLAYERS");
        Add(TEXT("HOST SIEGE"), TEXT("host"), TEXT("Survive three waves and free the Forge Titan. Starts when a friend joins.")).Value = TEXT("CO-OP   /   BOSS");
        Add(TEXT("HOST SPARK RUSH"), TEXT("rush"), TEXT("Race your friends to beat ten enemies. Each final hit scores a point.")).Value = TEXT("RACE   /   FIRST TO 10");
        Add(TEXT("HOST COURSE"), TEXT("host_course"), TEXT("Jump the furnace, slide under the gate and clear the arena together.")).Value = TEXT("CO-OP   /   TRAINING");
        Add(TEXT("HOST DUEL"), TEXT("host_duel"), TEXT("Fight one friend on this network. First to three tags wins.")).Value = TEXT("1 VS 1");
        Add(TEXT("JOIN BY CODE"), TEXT("enter_code"), TEXT("Enter the code from a private game on this network.")).Value = TEXT("PRIVATE");
        Add(TEXT("BACK"), TEXT("back"), FString());
        if (Rooms.IsEmpty()) MenuItems[0].Note = TEXT("Looking for games... Pick a mode below to host.");
        break;
    }
    case EFirebirdScreen::HostSetup:
    {
        FMenuItem& Field = Add(TEXT("GAME NAME"), TEXT("room_name"), S->bUsingPad
            ? TEXT("Choose a name with the D-pad, or type one on a keyboard.")
            : TEXT("Type up to 16 characters. Press Enter to choose who can join."));
        Field.Value = S->RoomName.IsEmpty() ? FString(TEXT("Type a name")) : S->RoomName;
        FMenuItem& Privacy = Add(TEXT("VISIBILITY"), TEXT("privacy"), TEXT("Select to switch between public and private."));
        Privacy.bAdjust = true;
        Privacy.Value = S->bPrivate ? TEXT("PRIVATE") : TEXT("PUBLIC");
        Add(TEXT("START GAME"), TEXT("start_room"), TEXT("Open the game and wait for friends.")).Header = S->bPrivate
            ? TEXT("INVITE CODE ONLY") : TEXT("LISTED ON YOUR LAN");
        Add(TEXT("BACK"), TEXT("back"), TEXT("Return to Play LAN."));
        break;
    }
    case EFirebirdScreen::EnterCode:
    {
        FMenuItem& Field = Add(TEXT("INVITE CODE"), TEXT("invite"), S->bUsingPad
            ? TEXT("D-pad left or right chooses a character. A adds it. X deletes it.")
            : TEXT("Use 0-9 and A-F. Find the code on the host's pause menu."));
        Field.Value = S->InviteCode;
        if (S->bUsingPad && Field.Value.Len() < 8) Field.Value.AppendChar(S->CodeChars[S->PadChar]);
        while (Field.Value.Len() < 8) Field.Value.AppendChar('_');
        Add(TEXT("JOIN GAME"), TEXT("join_code"), TEXT("Look for this private game on your home network."));
        Add(TEXT("BACK"), TEXT("back"), TEXT("Return to Play LAN."));
        break;
    }
    case EFirebirdScreen::Settings:
    {
        FMenuItem& Sens = Add(TEXT("LOOK SENSITIVITY"), TEXT("sens"), S->bUsingPad
            ? TEXT("How fast the view turns. D-pad left and right change it while you play, too.")
            : TEXT("How fast the view turns. The [ and ] keys change it while you play, too."));
        Sens.Value = S->SensitivityText();
        Sens.Fill = (S->MouseSensitivity - UFirebirdSession::SensitivityMin) / (UFirebirdSession::SensitivityMax - UFirebirdSession::SensitivityMin);
        Sens.bAdjust = true;
        FMenuItem& Inv = Add(TEXT("INVERT LOOK"), TEXT("invert"), TEXT("On: pushing up looks down, like flying a plane."));
        Inv.Value = S->bInvertLook ? TEXT("ON") : TEXT("OFF");
        Inv.bAdjust = true;
        FMenuItem& Vol = Add(TEXT("VOLUME"), TEXT("volume"), TEXT("How loud the whole game is."));
        Vol.Value = FString::FromInt(S->Volume);
        Vol.Fill = S->Volume / 10.f;
        Vol.bAdjust = true;
        FMenuItem& Disp = Add(TEXT("DISPLAY"), TEXT("display"), TEXT("Fill the whole screen, or play in a window."));
        Disp.Value = S->bFullscreen ? TEXT("FULL SCREEN") : TEXT("WINDOW");
        Disp.bAdjust = true;
        FMenuItem& Quality = Add(TEXT("RENDER SCALE"), TEXT("quality"), TEXT("Lower the 3D resolution for smoother play. Menus and text stay sharp."));
        Quality.Value = S->RenderScale == 100 ? TEXT("NATIVE") : S->RenderScale == 83 ? TEXT("83%") : TEXT("67%");
        Quality.bAdjust = true;
        Add(TEXT("BACK"), TEXT("back"), FString());
        break;
    }
    case EFirebirdScreen::Controls:
        Add(TEXT("BACK"), TEXT("back"), S->bUsingPad ? TEXT("Press a key on the keyboard to see the keyboard's controls.") : TEXT("Press a button on a controller to see the controller's buttons."));
        break;
    case EFirebirdScreen::Quit:
        Add(TEXT("KEEP PLAYING"), TEXT("back"), FString());
        Add(TEXT("QUIT TO DESKTOP"), TEXT("quit_yes"), TEXT("Close Firebird."));
        break;
    case EFirebirdScreen::Pause:
        Add(TEXT("RESUME"), TEXT("resume"), FString());
        Add(TEXT("SETTINGS"), TEXT("settings"), TEXT("Look speed, sound and display."));
        Add(TEXT("CONTROLS"), TEXT("controls"), TEXT("What every key and button does."));
        Add(TEXT("LEAVE GAME"), TEXT("leave"), LeaveWhy);
        break;
    case EFirebirdScreen::Leave:
        Add(TEXT("KEEP PLAYING"), TEXT("back"), FString());
        Add(TEXT("LEAVE TO THE TITLE MENU"), TEXT("leave_yes"), LeaveWhy);
        break;
    default:
    {
        Add(TEXT("THE GOLDEN TOWN"),TEXT("town"),TEXT("Ashgate is burning. One mission through the whole town, and five levels from dawn to the morning after.")).Value = TEXT("MISSION + 5 LEVELS");
        const int32 Open = S->Rooms().Num();
        FMenuItem& Multi = Add(TEXT("PLAY LAN"), TEXT("multiplayer"), TEXT("Play co-op or race friends on the same home network."));
        Multi.Value = TEXT("HOST OR JOIN");
        if (Open > 0) Multi.Value = Open == 1 ? FString(TEXT("1 GAME OPEN")) : FString::Printf(TEXT("%d GAMES OPEN"), Open);
        Add(TEXT("THE OLD HALL"), TEXT("play"), TEXT("The first level. Defend the hall for three waves, then face the Forge Titan."));
        Add(TEXT("NEW MISSIONS"),TEXT("foundry"),TEXT("Play solo or host for friends. Capture relays, survive zombies or battle each other.")).Value = TEXT("FURNACE + YARD");
        Add(TEXT("DUEL"), TEXT("duel"), TEXT("Fight an AI or a friend. First to three tags wins.")).Value = TEXT("AI OR FRIEND");
        Add(TEXT("SPARK RUSH VS AI"), TEXT("rival"), TEXT("Race a computer rival to ten enemies. No connection needed."));
        Add(TEXT("TRAINING COURSE"), TEXT("course"), TEXT("Learn to jump, dash and slide on the way to the arena."));
        Add(TEXT("SETTINGS"), TEXT("settings"), TEXT("Look speed, sound and display."));
        Add(TEXT("CONTROLS"), TEXT("controls"), TEXT("What every key and button does."));
        Add(TEXT("QUIT"), TEXT("quit"), TEXT("Close Firebird."));
        break;
    }
    }
}

void AFirebirdHUD::DrawMenu(UFirebirdSession* S)
{
    const float W = Canvas->ClipX, H = Canvas->ClipY;
    // the menus run on real time: the world may be stopped behind them
    const float Dt = FMath::Min(0.1f, (float)FApp::GetDeltaTime());
    MenuClock += Dt;
    if (S->Screen != ShownScreen || S->bPaused != bShownPaused)
    {
        ShownScreen = S->Screen;
        bShownPaused = S->bPaused;
        ScreenT = 0.f;
        ItemEase.Reset();
    }
    ScreenT += Dt;
    const float In = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(ScreenT / 0.22f, 0.f, 1.f), 2.f);   // each screen eases in
    const bool bTitleMenu = !S->bPaused;
    const bool bMain = bTitleMenu && S->Screen == EFirebirdScreen::Main;
    const float L = 72.f * Sc - (1.f - In) * 16.f * Sc;
    const FLinearColor Black(0.f, 0.f, 0.f);
    const FLinearColor Muted = FLinearColor::FromSRGBColor(FColor(168, 146, 120));

    // the backdrop: the scene, dimmed; a shade from the left for the type; darker top and bottom edges
    DrawRect(FBUI::A(Black, bTitleMenu ? 0.09f : 0.58f), 0, 0, W, H);
    FadeRight(FBUI::Soot, 0, 0, 500*Sc, H, .96f, .74f);
    FadeRight(FBUI::Soot, 500*Sc, 0, 365*Sc, H, .74f, 0.f);
    FadeDown(Black, 0, 0, W, 100.f * Sc, 0.5f, 0.f);
    FadeDown(Black, 0, H - 160.f * Sc, W, 160.f * Sc, 0.f, 0.8f);

    // embers drifting up across the title menu
    if (bTitleMenu)
        for (int32 i = 0; i < 44; ++i)
        {
            const float H1 = FMath::Frac(i * .618034f), H2 = FMath::Frac(i * .414214f), H3 = FMath::Frac(i * .754878f);
            const float Rise = FMath::Frac(MenuClock * (0.03f + 0.05f * H2) + H3);
            const float X = (H1 + 0.02f * FMath::Sin(MenuClock * (0.4f + H2) + i)) * W, Y = (1.f - Rise) * H;
            const float Size = (1.5f + 2.5f * H3) * Sc, A = FMath::Sin(Rise * PI) * (0.3f + 0.55f * H2);
            const FLinearColor C = FMath::Lerp(FBUI::Ember, FBUI::Gold, H2);
            DrawRect(FBUI::A(C, A), X, Y, Size, Size);
        }

    // the heading: the wordmark on the title screen, the screen's name everywhere else
    float ListY;
    if (bMain)
    {
        const float Ty = 74.f * Sc, Tw = Measure(TEXT("FIREBIRD"), 96.f).X;
        Spaced(TEXT("NIX GAMES    /    ASHGATE"), 13.f, FBUI::A(FBUI::Aether, In), L + 5*Sc, Ty - 20*Sc, 4*Sc);
        // A folded flame with six swept flight feathers.
        TArray<FCanvasUVTri> Crest;
        const FVector2D Origin(L+Tw+72*Sc,Ty+58*Sc);
        auto Feather = [&](int Side, FVector2D A, FVector2D B, FVector2D C)
        {
            const FVector2D Scale(Side*Sc,Sc);
            FCanvasUVTri& T = Crest.AddDefaulted_GetRef();
            T.V0_Pos = Origin+A*Scale;
            T.V1_Pos = Origin+B*Scale;
            T.V2_Pos = Origin+C*Scale;
            T.V0_Color = FBUI::A(FBUI::Gold,In);
            T.V1_Color = FBUI::A(FBUI::Cream,In);
            T.V2_Color = FBUI::A(FBUI::Ember,In);
        };
        for (int Side : {-1,1})
        {
            Feather(Side,{9,-6},{63,-43},{24,-3});
            Feather(Side,{11,0},{46,-14},{18,9});
            Feather(Side,{8,11},{31,4},{6,26});
            Feather(Side,{0,-26},{9,1},{0,43});
        }
        FCanvasTriangleItem Mark(Crest,GWhiteTexture);
        Mark.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Mark);
        const float Glow = 0.22f + 0.1f * FMath::Sin(MenuClock * 1.7f);
        Txt(TEXT("FIREBIRD"), 96.f, FBUI::A(FBUI::Ember, Glow * In), L + 3.f * Sc, Ty + 4.f * Sc, 0, true, false);
        Txt(TEXT("FIREBIRD"), 96.f, FBUI::A(FBUI::Gold, In), L, Ty);
        DrawRect(FBUI::A(FBUI::Ember, In), L + 4.f * Sc, Ty + 122.f * Sc, Tw - 8.f * Sc, 3.f * Sc);
        FadeRight(FBUI::Ember, L + Tw - 4.f * Sc, Ty + 122.f * Sc, 180.f * Sc, 3.f * Sc, In, 0.f);
        Spaced(TEXT("SET THE LIGHT FREE"), 15.f, FBUI::A(FBUI::Brass, In), L + 5.f * Sc, Ty + 138.f * Sc, 7.f * Sc);
        ListY = 248.f * Sc;
    }
    else
    {
        const ENetMode Net = GetWorld()->GetNetMode();
        const TCHAR* Name = TEXT("");
        FString Under;
        switch (S->Screen)
        {
        case EFirebirdScreen::Multiplayer: Name = TEXT("PLAY LAN"); Under = TEXT("2-4 players   /   Same Wi-Fi or wired network   /   One PC each"); break;
        case EFirebirdScreen::HostSetup:
            Name = S->PendingActivity == EFirebirdActivity::March ? TEXT("HOST THE TOWN MISSION") : S->PendingActivity == EFirebirdActivity::Furnace ? TEXT("HOST MISSION") :
                S->PendingActivity == EFirebirdActivity::Horde ? TEXT("HOST ZOMBIES") :
                S->PendingActivity == EFirebirdActivity::Arena ? TEXT("FREE FOR ALL") :
                S->PendingActivity == EFirebirdActivity::Course ? TEXT("HOST COURSE") :
                S->PendingActivity == EFirebirdActivity::Duel ? TEXT("HOST DUEL") : S->PendingActivity == EFirebirdActivity::Rush ? TEXT("HOST SPARK RUSH") : TEXT("HOST SIEGE");
            Under = S->bPrivate ? TEXT("Only friends with the code can join. Find it in the pause menu.")
                                : TEXT("Anyone on your home network can see and join this game.");
            break;
        case EFirebirdScreen::EnterCode: Name = TEXT("JOIN BY CODE"); Under = TEXT("Ask the host for the eight-character code."); break;
        case EFirebirdScreen::Foundry: Name = TEXT("FOUNDRY"); Under = TEXT("Play solo or host a game for friends in Teneo Play"); break;
        case EFirebirdScreen::Town: Name = TEXT("THE GOLDEN TOWN"); Under = TEXT("Ashgate, from dawn to the morning after    /    Alone or with friends"); break;
        case EFirebirdScreen::Duel: Name = TEXT("DUEL"); Under = TEXT("One on one    /    First to three tags wins"); break;
        case EFirebirdScreen::DuelAI: Name = TEXT("FIGHT AI"); Under = TEXT("Choose your opponent    /    First to three tags wins"); break;
        case EFirebirdScreen::Rival: Name = TEXT("SPARK RUSH"); Under = TEXT("Choose your AI rival    /    First to ten enemies wins"); break;
        case EFirebirdScreen::Settings: Name = TEXT("SETTINGS"); Under = TEXT("Saved on this computer for you."); break;
        case EFirebirdScreen::Controls: Name = TEXT("CONTROLS"); break;
        case EFirebirdScreen::Quit: Name = TEXT("QUIT FIREBIRD?"); break;
        case EFirebirdScreen::Leave: Name = TEXT("LEAVE THE GAME?"); break;
        default:
            Name = Net == NM_Standalone ? TEXT("PAUSED") : TEXT("MENU");
            if (Net != NM_Standalone) Under = TEXT("The game keeps running while this is open.");
            if (!S->HostDetails().IsEmpty()) Under = S->HostDetails();
            break;
        }
        Spaced(TEXT("FIREBIRD"), 14.f, FBUI::A(FBUI::Brass, In), L + 2.f * Sc, 58.f * Sc, 8.f * Sc);
        Txt(Name, 52.f, FBUI::A(FBUI::Cream, In), L, 80.f * Sc);
        DrawRect(FBUI::A(FBUI::Ember, In), L + 2.f * Sc, 150.f * Sc, 64.f * Sc, 3.f * Sc);
        if (!Under.IsEmpty()) Txt(Under, 16.f, FBUI::A(Muted, In), L + 2.f * Sc, 164.f * Sc, 0, false);
        ListY = 216.f * Sc;
        if (S->Screen == EFirebirdScreen::Controls)
        {
            Spaced(S->bUsingPad ? TEXT("CONTROLLER") : TEXT("KEYBOARD AND MOUSE"), 13.f, FBUI::A(FBUI::Ember, In), L + 2.f * Sc, ListY - 26.f * Sc, 4.f * Sc);
            DrawControls(L + 2.f * Sc, ListY + 4.f * Sc, In, true);
            ListY += 196.f * Sc;
        }
    }

    // the list
    BuildMenuItems(S);
    S->SelectedItem = FMath::Clamp(S->SelectedItem, 0, MenuItems.Num() - 1);
    ItemEase.SetNumZeroed(MenuItems.Num());
    const float RowW = 600.f * Sc, RowH = 48.f * Sc, Size = bMain ? 30.f : 27.f;
    const int32 First = FMath::Clamp(S->SelectedItem - 4, 0, FMath::Max(0, MenuItems.Num() - 6));
    float Y = ListY;
    for (int32 i = 0; i < MenuItems.Num(); ++i)
    {
        FMenuItem& It = MenuItems[i];
        if (i < First || i >= First + 6) { It.Min = It.Max = FVector2D(-1,-1); continue; }
        const bool bSel = i == S->SelectedItem;
        if (!It.Header.IsEmpty())
        {
            Y += 14.f * Sc;
            Spaced(It.Header, 13.f, FBUI::A(FBUI::Ember, In), L + 2.f * Sc, Y, 4.f * Sc);
            Y += 30.f * Sc;
        }
        if (!It.Note.IsEmpty())
        {
            Txt(It.Note, 16.f, FBUI::A(Muted, In), L + 2.f * Sc, Y, 0, false);
            Y += 36.f * Sc;
        }
        float& E = ItemEase[i];
        E = FMath::FInterpTo(E, bSel ? 1.f : 0.f, Dt, 16.f);
        It.Min = FVector2D(L - 14.f * Sc, Y);
        It.Max = FVector2D(L - 14.f * Sc + RowW, Y + RowH);
        if (E > 0.01f)
        {
            FadeRight(FBUI::PlateSel, L - 14.f * Sc, Y, RowW, RowH, 0.9f * E * In, 0.f);
            DrawRect(FBUI::A(FBUI::Ember, E * In), L - 14.f * Sc, Y + 7.f * Sc, 4.f * Sc, RowH - 14.f * Sc);
        }
        const FLinearColor Off(0.5f, 0.45f, 0.4f);
        const FLinearColor C = !It.bEnabled ? Off : FMath::Lerp(FBUI::A(FBUI::Cream, 0.8f), FLinearColor(1.f, 0.9f, 0.6f), E);
        const float Ty = Y + (RowH - Size * Sc * 1.28f) * 0.5f;
        const float FontSize = It.Action == "join" ? FMath::Min(21.f, 21.f * 365.f * Sc / FMath::Max(1.f,float(Measure(It.Label,21.f).X))) : Size;
        Txt(It.Label, FontSize, FBUI::A(C, In), L + 4.f * Sc + E * 10.f * Sc, Ty);
        if (!It.Value.IsEmpty())
        {
            const float Vx = L + 330.f * Sc, Vy = Y + (RowH - 22.f * Sc * 1.28f) * 0.5f;
            const FLinearColor Vc = FBUI::A(!It.bEnabled ? Off : It.Action == "rush" || It.bAdjust ? FBUI::Gold : FBUI::Aether, In);
            if (It.Action == "room_name" || It.Action == "invite")
            {
                const float X = L + 225.f * Sc;
                DrawRect(FBUI::A(Black, .62f * In), X, Y+3*Sc, 345*Sc, 42*Sc);
                DrawRect(FBUI::A(bSel ? FBUI::Gold : FBUI::Brass, In), X, Y+43*Sc, 345*Sc, 2*Sc);
                Txt(It.Value, 20.f, FBUI::A(It.Action == "room_name" && S->RoomName.IsEmpty() ? Muted : FBUI::Cream, In), X+10*Sc,Y+11*Sc);
                if (bSel && It.Action == "room_name" && FMath::Fmod(MenuClock, 1.f) < .6f)
                    DrawRect(FBUI::Gold, X+8*Sc+Measure(S->RoomName,20.f).X,Y+10*Sc,2*Sc,25*Sc);
            }
            else if (!It.bAdjust) Txt(It.Value, 18.f, Vc, L - 14.f * Sc + RowW - 24.f * Sc, Y + (RowH - 18.f * Sc * 1.28f) * 0.5f, 2);
            else
            {
                // < value >, the arrows are there for the mouse and show on the chosen row
                const float Aw = 30.f * Sc, Span = 190.f * Sc;
                It.LessMin = FVector2D(Vx, Y); It.LessMax = FVector2D(Vx + Aw, Y + RowH);
                It.MoreMin = FVector2D(Vx + Aw + Span, Y); It.MoreMax = FVector2D(Vx + 2.f * Aw + Span, Y + RowH);
                const FLinearColor Ac = FBUI::A(FBUI::Cream, (0.3f + 0.7f * E) * In);
                Txt(TEXT("<"), 22.f, Ac, Vx + Aw * 0.5f, Vy, 1);
                Txt(TEXT(">"), 22.f, Ac, Vx + Aw * 1.5f + Span, Vy, 1);
                if (It.Fill < 0.f) Txt(It.Value, 22.f, Vc, Vx + Aw + Span * 0.5f, Vy, 1);
                else
                {
                    const float Bx = Vx + Aw + 10.f * Sc, Bw = Span - 20.f * Sc, By = Y + RowH * 0.5f - 3.f * Sc;
                    DrawRect(FBUI::A(Black, 0.6f * In), Bx, By, Bw, 6.f * Sc);
                    DrawRect(FBUI::A(FBUI::Ember, In), Bx, By, Bw * FMath::Clamp(It.Fill, 0.f, 1.f), 6.f * Sc);
                    DrawRect(FBUI::A(FBUI::Gold, In), Bx + Bw * FMath::Clamp(It.Fill, 0.f, 1.f) - 2.f * Sc, By - 5.f * Sc, 4.f * Sc, 16.f * Sc);
                    Txt(It.Value, 22.f, Vc, Vx + 2.f * Aw + Span + 14.f * Sc, Vy);
                }
            }
        }
        Y += RowH + 4.f * Sc;
    }

    // one line about the chosen item, always in the same place
    if (MenuItems.IsValidIndex(S->SelectedItem))
    {
        const FMenuItem& It = MenuItems[S->SelectedItem];
        if (!It.Why.IsEmpty()) Txt(It.Why, 17.f, FBUI::A(It.bEnabled ? FBUI::Brass : FLinearColor(1.f, 0.55f, 0.4f), In), L + 2.f * Sc, Y + 14.f * Sc, 0, false);
    }
    // what the game has to say: joining, or why a join did not work
    if (!S->Status.IsEmpty())
    {
        const float Sy = Y + 56.f * Sc, Sw = FMath::Max(RowW, Measure(S->Status, 17.f).X + 44.f * Sc);
        DrawRect(FBUI::A(FBUI::Soot, 0.9f), L - 14.f * Sc, Sy, Sw, 40.f * Sc);
        DrawRect(FBUI::Ember, L - 14.f * Sc, Sy, 4.f * Sc, 40.f * Sc);
        Txt(S->Status, 17.f, FLinearColor(1.f, 0.72f, 0.42f), L + 6.f * Sc, Sy + 9.f * Sc);
    }

    // the bottom edge: which buttons work here, and whose game this is
    const float Fy = H - 50.f * Sc;
    const bool bAdjust = MenuItems.IsValidIndex(S->SelectedItem) && MenuItems[S->SelectedItem].bAdjust;
    const TCHAR* BackWord = bMain ? TEXT("Quit") : (S->Screen == EFirebirdScreen::Pause ? TEXT("Resume") : TEXT("Back"));
    float Fx = 72.f * Sc;
    if (S->bUsingPad)
    {
        Fx = KeyHint(TEXT("A"), TEXT("Select"), Fx, Fy, 1.f);
        if (bAdjust) Fx = KeyHint(TEXT("D-PAD < >"), TEXT("Change"), Fx, Fy, 1.f);
        Fx = KeyHint(TEXT("B"), BackWord, Fx, Fy, 1.f);
    }
    else
    {
        Fx = KeyHint(TEXT("ENTER"), TEXT("Select"), Fx, Fy, 1.f);
        if (bAdjust) Fx = KeyHint(TEXT("<  >"), TEXT("Change"), Fx, Fy, 1.f);
        Fx = KeyHint(TEXT("ESC"), BackWord, Fx, Fy, 1.f);
    }
    if (bTitleMenu)
    {
        Txt(TEXT("A Nix Games production by Phoenix"), 14.f, Muted, W - 72.f * Sc, Fy + 3.f * Sc, 2, false);
        if (!S->BuildId.IsEmpty()) Txt(FString::Printf(TEXT("build %s"), *S->BuildId.Left(8)), 12.f, FBUI::A(Muted, 0.6f), W - 72.f * Sc, Fy - 16.f * Sc, 2, false);
    }
}
