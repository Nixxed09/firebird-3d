#include "FirebirdHUD.h"
#include "PictureRail.h"
#include "FBPlayStyles.h"
#include "FBHudStyle.h"
#include "FBHeroes.h"
#include "FBContract.h"
#include "FBWorldDrama.h"
#include "FBConvoy.h"
#include "FBUnderworldDirector.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "FBRange.h"
#include "FBHall.h"
#include "FBDeckRules.h"
#include "FBDuelRules.h"
#include "FBRivet.h"
#include "FBAudio.h"
#include "ForgeTitan.h"
#include "FirebirdSession.h"
#include "FirebirdArcadeLan.h"
#include "FBPlayerAnimInstance.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "CanvasItem.h"
#include "GlobalRenderResources.h"
#include "Framework/Application/SlateApplication.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Rendering/SlateRenderer.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

// Vertex alpha makes a continuous fade without overlapping strips at fractional scales.
static void FBGradient(UCanvas* Canvas, float X, float Y, float W, float H, FLinearColor A, FLinearColor B, bool Down)
{
    FCanvasUVTri T, U;
    T.V0_Pos = U.V0_Pos = FVector2D(X, Y);
    T.V1_Pos = FVector2D(X + W, Y);
    T.V2_Pos = U.V1_Pos = FVector2D(X + W, Y + H);
    U.V2_Pos = FVector2D(X, Y + H);
    T.V0_Color = U.V0_Color = A;
    T.V2_Color = U.V1_Color = B;
    T.V1_Color = Down ? A : B;
    U.V2_Color = Down ? B : A;
    FCanvasTriangleItem Fade(T, GWhiteTexture);
    Fade.TriangleList.Add(U);
    Fade.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(Fade);
}

// Period serif typography (1870-1910 Ashgate): Palatino Linotype for engraved headings and
// Georgia for crisp HUD numerals and body text. Wrapped in runtime UFont objects so
// FCanvasTextItem (which requires a non-null FontObject) renders them cleanly, with safe fallback.
static FSlateFontInfo FBFont(float Size, bool bBold, bool bDisplay = false)
{
    static bool bChecked = false;
    static UFont* DispBold = nullptr;
    static UFont* DispReg  = nullptr;
    static UFont* BodyBold = nullptr;
    static UFont* BodyReg  = nullptr;
    if (!bChecked)
    {
        bChecked = true;
        auto Make = [](std::initializer_list<const TCHAR*> Paths) -> UFont*
        {
            for (const TCHAR* P : Paths)
            {
                if (!FPaths::FileExists(P)) continue;
                UFont* Font = NewObject<UFont>(GetTransientPackage());
                Font->FontCacheType = EFontCacheType::Runtime;
                Font->LegacyFontSize = 18;
                Font->GetMutableInternalCompositeFont() = FStandaloneCompositeFont(FName(TEXT("Default")), FString(P), EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
                Font->AddToRoot();
                return Font;
            }
            return nullptr;
        };
        const FString Custom = FPaths::ProjectContentDir() / TEXT("Firebird/UI");
        const FString Win = TEXT("C:/Windows/Fonts");
        DispBold = Make({ *(Custom / TEXT("DisplayBold.ttf")), *(Win / TEXT("palab.ttf")), *(Win / TEXT("georgiab.ttf")), *(Win / TEXT("constanb.ttf")), *(Win / TEXT("timesbd.ttf")) });
        DispReg  = Make({ *(Custom / TEXT("Display.ttf")),     *(Win / TEXT("pala.ttf")),  *(Win / TEXT("georgia.ttf")),  *(Win / TEXT("constan.ttf")),  *(Win / TEXT("times.ttf")) });
        BodyBold = Make({ *(Custom / TEXT("BodyBold.ttf")),    *(Win / TEXT("georgiab.ttf")), *(Win / TEXT("palab.ttf")), *(Win / TEXT("constanb.ttf")) });
        BodyReg  = Make({ *(Custom / TEXT("Body.ttf")),        *(Win / TEXT("georgia.ttf")),  *(Win / TEXT("pala.ttf")),  *(Win / TEXT("constan.ttf")) });
    }
    UFont* Chosen = bDisplay ? (bBold ? DispBold : DispReg) : (bBold ? BodyBold : BodyReg);
    const int32 Pt = FMath::Max(1, FMath::RoundToInt(Size));
    if (Chosen) return FSlateFontInfo(Chosen, Pt, FName(TEXT("Default")));
    return FSlateFontInfo(GEngine->GetMediumFont(), Pt, bBold ? FName(TEXT("Bold")) : FName(TEXT("Regular")));
}

FVector2D AFirebirdHUD::Measure(const FString& T, float Size, bool bBold, bool bDisplay) const
{
    // measured once per string, size, style and screen scale: the same labels are asked for every frame
    if (MeasuredAtSc != Sc || Measured.Num() > 900) { Measured.Reset(); MeasuredAtSc = Sc; }
    const uint32 Flags = (bBold ? 1u : 0u) | (bDisplay ? 2u : 0u);
    const uint32 Id = HashCombine(HashCombine(FCrc::StrCrc32(*T), GetTypeHash(Size)), Flags);
    if (const FVector2D* Known = Measured.Find(Id)) return *Known;
    const FSlateFontInfo F = FBFont(Size * Sc * 0.75f, bBold, bDisplay);   // sizes are pixels at 720p; Slate wants points
    if (FSlateApplication::IsInitialized())
        if (FSlateRenderer* R = FSlateApplication::Get().GetRenderer())
            return Measured.Add(Id, R->GetFontMeasureService()->Measure(T, F));
    return FVector2D(T.Len() * Size * Sc * 0.55f, Size * Sc * 1.2f);
}

void AFirebirdHUD::Txt(const FString& T, float Size, const FLinearColor& C, float X, float Y, int32 Align, bool bBold, bool bShadow, bool bDisplay)
{
    if (T.IsEmpty() || C.A <= 0.01f) return;
    if (Align == 2) X -= Measure(T, Size, bBold, bDisplay).X;
    FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(T), FBFont(Size * Sc * 0.75f, bBold, bDisplay), C);
    Item.bCentreX = Align == 1;
    if (bShadow) Item.EnableShadow(FLinearColor(0.01f, 0.005f, 0.002f, 0.88f * C.A), FVector2D(1.5f, 1.5f) * FMath::Max(1.f, Sc));
    Canvas->DrawItem(Item);
}

void AFirebirdHUD::Diamond(float Cx, float Cy, float R, const FLinearColor& C)
{
    if (C.A <= 0.01f || R <= 0.25f) return;
    FCanvasUVTri Top, Bot;
    Top.V0_Pos = FVector2D(Cx, Cy - R);
    Top.V1_Pos = FVector2D(Cx + R, Cy);
    Top.V2_Pos = FVector2D(Cx - R, Cy);
    Bot.V0_Pos = FVector2D(Cx - R, Cy);
    Bot.V1_Pos = FVector2D(Cx + R, Cy);
    Bot.V2_Pos = FVector2D(Cx, Cy + R);
    Top.V0_Color = FBUI::A(FBUI::Cream, C.A);
    Top.V1_Color = Top.V2_Color = Bot.V0_Color = Bot.V1_Color = C;
    Bot.V2_Color = FBUI::A(FBUI::BrassDark, C.A);
    FCanvasTriangleItem Tri(Top, GWhiteTexture);
    Tri.TriangleList.Add(Bot);
    Tri.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(Tri);
}

void AFirebirdHUD::DrawHeroEmblem(float Cx, float Cy, float R, EFBHeroCrest Crest, const FLinearColor& Primary, const FLinearColor& Accent, float Alpha)
{
    auto Tri = [&](FVector2D A, FVector2D B, FVector2D C, const FLinearColor& Col)
    {
        FCanvasUVTri T;
        T.V0_Pos = A; T.V1_Pos = B; T.V2_Pos = C;
        T.V0_Color = T.V1_Color = T.V2_Color = FBUI::A(Col, Alpha);
        FCanvasTriangleItem Item(T, GWhiteTexture);
        Item.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Item);
    };
    const FLinearColor Main = FMath::Lerp(Primary, FBUI::Gold, 0.45f);
    const FLinearColor Rim = FMath::Lerp(Accent, FBUI::Cream, 0.35f);
    const float Lw = FMath::Max(1.2f, R * 0.14f);
    switch (Crest)
    {
    case EFBHeroCrest::FirebirdWings:
    case EFBHeroCrest::RavenCowl:
        // Swept twin wings + central flame diamond (Nix & Corvus)
        for (float Side : { -1.f, 1.f })
        {
            Tri({ Cx + Side * R * 0.12f, Cy + R * 0.10f }, { Cx + Side * R * 1.05f, Cy - R * 0.65f }, { Cx + Side * R * 0.62f, Cy + R * 0.25f }, Main);
            Tri({ Cx + Side * R * 0.14f, Cy + R * 0.28f }, { Cx + Side * R * 0.85f, Cy - R * 0.12f }, { Cx + Side * R * 0.45f, Cy + R * 0.55f }, Rim);
        }
        Diamond(Cx, Cy + R * 0.10f, R * 0.36f, FBUI::A(FBUI::Gold, Alpha));
        break;
    case EFBHeroCrest::WolfEars:
    case EFBHeroCrest::FoxEars:
    case EFBHeroCrest::OwlTufts:
        // Twin pointed animal ears + snout/brow diamond
        for (float Side : { -1.f, 1.f })
            Tri({ Cx + Side * R * 0.18f, Cy - R * 0.05f }, { Cx + Side * R * 0.78f, Cy - R * 0.92f }, { Cx + Side * R * 0.72f, Cy + R * 0.15f }, Main);
        Tri({ Cx - R * 0.55f, Cy + R * 0.02f }, { Cx + R * 0.55f, Cy + R * 0.02f }, { Cx, Cy + R * 0.78f }, Rim);
        Diamond(Cx, Cy + R * 0.12f, R * 0.22f, FBUI::A(FBUI::IronDeep, Alpha));
        break;
    case EFBHeroCrest::LionMane:
    case EFBHeroCrest::StarCrest:
    case EFBHeroCrest::AstrolabeCrown:
        // Radiating solar / star points around a burnished medallion
        for (int32 k = 0; k < 8; ++k)
        {
            const float A = k * (PI * 0.25f);
            const float Outer = (k % 2 == 0) ? R * 0.98f : R * 0.68f;
            const FVector2D Tip(Cx + FMath::Cos(A) * Outer, Cy + FMath::Sin(A) * Outer);
            const FVector2D L(Cx + FMath::Cos(A - 0.30f) * R * 0.34f, Cy + FMath::Sin(A - 0.30f) * R * 0.34f);
            const FVector2D R2(Cx + FMath::Cos(A + 0.30f) * R * 0.34f, Cy + FMath::Sin(A + 0.30f) * R * 0.34f);
            Tri(L, Tip, R2, k % 2 == 0 ? Main : Rim);
        }
        Diamond(Cx, Cy, R * 0.36f, FBUI::A(FBUI::Gold, Alpha));
        break;
    case EFBHeroCrest::StagAntlers:
    case EFBHeroCrest::DragonHorns:
        // Sweeping branching antlers / horns
        for (float Side : { -1.f, 1.f })
        {
            const FVector2D Base(Cx + Side * R * 0.18f, Cy + R * 0.25f);
            const FVector2D Mid(Cx + Side * R * 0.58f, Cy - R * 0.32f);
            const FVector2D Tip(Cx + Side * R * 0.92f, Cy - R * 0.85f);
            const FVector2D Fork(Cx + Side * R * 0.26f, Cy - R * 0.72f);
            DrawLine(Base.X, Base.Y, Mid.X, Mid.Y, FBUI::A(Main, Alpha), Lw);
            DrawLine(Mid.X, Mid.Y, Tip.X, Tip.Y, FBUI::A(Main, Alpha), Lw);
            DrawLine(Mid.X, Mid.Y, Fork.X, Fork.Y, FBUI::A(Rim, Alpha), Lw * 0.85f);
        }
        Diamond(Cx, Cy + R * 0.35f, R * 0.34f, FBUI::A(Main, Alpha));
        break;
    case EFBHeroCrest::BellCrown:
    case EFBHeroCrest::FireHelmet:
    case EFBHeroCrest::BearHood:
        // Tartarian bronze bell / helm dome
        Tri({ Cx, Cy - R * 0.82f }, { Cx - R * 0.74f, Cy + R * 0.45f }, { Cx + R * 0.74f, Cy + R * 0.45f }, Main);
        DrawRect(FBUI::A(Rim, Alpha), Cx - R * 0.86f, Cy + R * 0.38f, R * 1.72f, R * 0.20f);
        Diamond(Cx, Cy + R * 0.66f, R * 0.22f, FBUI::A(FBUI::Gold, Alpha));
        break;
    case EFBHeroCrest::ClockworkHalo:
    case EFBHeroCrest::CoilPack:
    case EFBHeroCrest::AviatorGoggles:
        // Brass gear / induction coil ring
        for (int32 k = 0; k < 12; ++k)
        {
            const float A0 = k * (PI / 6.f), A1 = (k + 1) * (PI / 6.f);
            DrawLine(Cx + FMath::Cos(A0) * R * 0.72f, Cy + FMath::Sin(A0) * R * 0.72f,
                Cx + FMath::Cos(A1) * R * 0.72f, Cy + FMath::Sin(A1) * R * 0.72f, FBUI::A(Main, Alpha), Lw);
            if (k % 2 == 0)
                DrawLine(Cx + FMath::Cos(A0) * R * 0.66f, Cy + FMath::Sin(A0) * R * 0.66f,
                    Cx + FMath::Cos(A0) * R * 0.96f, Cy + FMath::Sin(A0) * R * 0.96f, FBUI::A(Rim, Alpha), Lw * 1.1f);
        }
        Diamond(Cx, Cy, R * 0.30f, FBUI::A(FBUI::Gold, Alpha));
        break;
    default:
        // Heraldic shield & chevron (Warden Sol, Lantern Hood, Cavalry, Plume Cap)
        Tri({ Cx - R * 0.72f, Cy - R * 0.62f }, { Cx + R * 0.72f, Cy - R * 0.62f }, { Cx, Cy + R * 0.86f }, Main);
        Tri({ Cx - R * 0.48f, Cy - R * 0.40f }, { Cx + R * 0.48f, Cy - R * 0.40f }, { Cx, Cy + R * 0.52f }, FBUI::IronDeep);
        Diamond(Cx, Cy - R * 0.08f, R * 0.32f, FBUI::A(Rim, Alpha));
        break;
    }
}

void AFirebirdHUD::FiligreeRule(float Cx, float Y, float HalfW, const FLinearColor& C, float Alpha)
{
    const float H = FMath::Max(1.f, 1.5f * Sc);
    const float Gap = 7.f * Sc;
    if (HalfW > Gap)
    {
        FadeRight(C, Cx - HalfW, Y - H * 0.5f, HalfW - Gap, H, 0.f, 0.9f * Alpha);
        FadeRight(C, Cx + Gap,   Y - H * 0.5f, HalfW - Gap, H, 0.9f * Alpha, 0.f);
    }
    Diamond(Cx, Y, 3.8f * Sc, FBUI::A(C, Alpha));
}

void AFirebirdHUD::Plaque(float X, float Y, float W, float H, const FLinearColor& Accent, float Alpha, bool bOrnate)
{
    // 1890s smoked beveled optical glass set in a double burnished-brass frame:
    // translucent smoky bronze-slate glass lets the golden town & firelight softly shine through,
    // with a diagonal specular glass sweep, beveled inner light catch, corner clasps, and rivets.
    const float S = Sc;
    const float B = FMath::Max(1.f, 1.5f * S);
    const float GlassA = FMath::Clamp(Alpha * 0.72f, 0.25f, 0.78f);

    // Soft cast shadow underneath the brass frame
    DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.36f * Alpha), X + 2.5f * S, Y + 3.5f * S, W, H);

    // Smoked beveled glass pane: warm amber-slate top fading to deep smoked soot bottom
    const FLinearColor GlassTop = FLinearColor::FromSRGBColor(FColor(44, 34, 26));
    const FLinearColor GlassBot = FLinearColor::FromSRGBColor(FColor(15, 11, 9));
    FBGradient(Canvas, X, Y, W, H, FBUI::A(GlassTop, GlassA), FBUI::A(GlassBot, FMath::Min(0.84f, GlassA + 0.10f)), true);

    // Subtle upper glass sheen band (catches overhead sunlight / lantern reflections)
    FBGradient(Canvas, X + B, Y + B, W - 2.f * B, H * 0.42f, FBUI::A(FBUI::Cream, 0.11f * Alpha), FBUI::A(FBUI::Cream, 0.f), true);

    // Diagonal optical glass reflection sweep across the upper-left pane
    {
        const float SweepW = FMath::Min(W * 0.55f, H * 1.45f);
        const float SweepH = H * 0.85f;
        FCanvasUVTri Glint;
        Glint.V0_Pos = FVector2D(X + B, Y + B);
        Glint.V1_Pos = FVector2D(X + B + SweepW, Y + B);
        Glint.V2_Pos = FVector2D(X + B, Y + B + SweepH);
        Glint.V0_Color = FBUI::A(FBUI::Cream, 0.13f * Alpha);
        Glint.V1_Color = FBUI::A(FBUI::Cream, 0.f);
        Glint.V2_Color = FBUI::A(FBUI::Cream, 0.02f * Alpha);
        FCanvasTriangleItem Sheen(Glint, GWhiteTexture);
        Sheen.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Sheen);
    }

    // Beveled glass edge refraction catch (fine ivory highlight top/left, dark bevel bottom/right)
    DrawRect(FBUI::A(FBUI::Cream, 0.22f * Alpha), X + B, Y + B, W - 2.f * B, FMath::Max(1.f, S));
    DrawRect(FBUI::A(FBUI::Cream, 0.12f * Alpha), X + B, Y + B, FMath::Max(1.f, S), H - 2.f * B);

    // Outer dark iron bevel + crisp burnished brass frame
    DrawRect(FBUI::A(FBUI::IronDeep, 0.90f * Alpha), X - S, Y - S, W + 2.f * S, S);
    DrawRect(FBUI::A(FBUI::IronDeep, 0.90f * Alpha), X - S, Y + H, W + 2.f * S, S);
    DrawRect(FBUI::A(FBUI::Brass, 0.92f * Alpha), X, Y, W, B);
    DrawRect(FBUI::A(FBUI::BrassDark, 0.94f * Alpha), X, Y + H - B, W, B);
    DrawRect(FBUI::A(FBUI::Brass, 0.82f * Alpha), X, Y, B, H);
    DrawRect(FBUI::A(FBUI::BrassDark, 0.88f * Alpha), X + W - B, Y, B, H);

    // Subtle sunlit accent inlay along top inner rim
    DrawRect(FBUI::A(Accent, 0.92f * Alpha), X + B, Y + B, W - 2.f * B, FMath::Max(1.f, 1.8f * S));

    if (bOrnate && W >= 48.f * S && H >= 26.f * S)
    {
        // Recessed antique bronze inner leaded-glass hairline rule
        const float In = 4.5f * S;
        const float Fine = FMath::Max(1.f, 0.9f * S);
        const FLinearColor Inner = FBUI::A(FBUI::BrassBright, 0.42f * Alpha);
        DrawRect(Inner, X + In, Y + In + 1.5f * S, W - 2.f * In, Fine);
        DrawRect(Inner, X + In, Y + H - In - Fine, W - 2.f * In, Fine);
        DrawRect(Inner, X + In, Y + In + 1.5f * S, Fine, H - 2.f * In - 1.5f * S);
        DrawRect(Inner, X + W - In - Fine, Y + In + 1.5f * S, Fine, H - 2.f * In - 1.5f * S);

        // Corner brass L-brackets + tiny gilded rivets
        const float Arm = FMath::Min(9.f * S, H * 0.28f);
        const FLinearColor Clasp = FBUI::A(FBUI::BrassBright, 0.94f * Alpha);
        const float Th = FMath::Max(1.5f, 1.8f * S);
        DrawRect(Clasp, X, Y, Arm, Th);                    DrawRect(Clasp, X, Y, Th, Arm);
        DrawRect(Clasp, X + W - Arm, Y, Arm, Th);          DrawRect(Clasp, X + W - Th, Y, Th, Arm);
        DrawRect(Clasp, X, Y + H - Th, Arm, Th);           DrawRect(Clasp, X, Y + H - Arm, Th, Arm);
        DrawRect(Clasp, X + W - Arm, Y + H - Th, Arm, Th); DrawRect(Clasp, X + W - Th, Y + H - Arm, Th, Arm);

        const float Rv = 2.2f * S;
        const float Off = 5.5f * S;
        const FLinearColor Rivet = FBUI::A(FBUI::Gold, 0.78f * Alpha);
        DrawRect(Rivet, X + Off, Y + Off + S, Rv, Rv);
        DrawRect(Rivet, X + W - Off - Rv, Y + Off + S, Rv, Rv);
        DrawRect(Rivet, X + Off, Y + H - Off - Rv, Rv, Rv);
        DrawRect(Rivet, X + W - Off - Rv, Y + H - Off - Rv, Rv, Rv);

        // Centered brass diamond finial crowning the top edge
        if (W >= 110.f * S) Diamond(X + W * 0.5f, Y + 1.f * S, 4.2f * S, FBUI::A(Accent, Alpha));
    }
}

void AFirebirdHUD::BrassBar(float X, float Y, float W, float H, float Fill, float GhostFill, const FLinearColor& FillCol, float Alpha, int32 Ticks)
{
    // 1890s brass-framed sight-glass gauge: smoked translucent glass tube with curved specular
    // glass reflection streak running along the top (modeled after Victorian pressure tubes).
    const float S = Sc;
    const float B = FMath::Max(1.f, 1.4f * S);
    const float Clamped = FMath::Clamp(Fill, 0.f, 1.f);
    const float Ghost = FMath::Clamp(GhostFill, Clamped, 1.f);

    DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.48f * Alpha), X - B, Y - B, W + 2.f * B, H + 2.f * B);
    // Smoked translucent empty glass tube
    FBGradient(Canvas, X, Y, W, H, FBUI::A(FBUI::IronTop, 0.58f * Alpha), FBUI::A(FBUI::IronDeep, 0.76f * Alpha), true);
    // Brass bezel
    DrawRect(FBUI::A(FBUI::Brass, 0.88f * Alpha), X - B, Y - B, W + 2.f * B, B);
    DrawRect(FBUI::A(FBUI::BrassDark, 0.92f * Alpha), X - B, Y + H, W + 2.f * B, B);
    DrawRect(FBUI::A(FBUI::Brass, 0.85f * Alpha), X - B, Y - B, B, H + 2.f * B);
    DrawRect(FBUI::A(FBUI::Brass, 0.85f * Alpha), X + W, Y - B, B, H + 2.f * B);

    if (Ghost > Clamped + 0.002f)
        DrawRect(FBUI::A(FBUI::Parchment, 0.80f * Alpha), X, Y, W * Ghost, H);
    if (Clamped > 0.001f)
    {
        DrawRect(FBUI::A(FillCol, Alpha), X, Y, W * Clamped, H);
        DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.30f * Alpha), X, Y + H * 0.70f, W * Clamped, H * 0.30f);
    }
    // Continuous curved sight-glass specular highlight across the full glass tube (even empty half!)
    DrawRect(FBUI::A(FBUI::Cream, 0.32f * Alpha), X + S, Y + S * 0.5f, FMath::Max(0.f, W - 2.f * S), FMath::Max(1.2f, H * 0.28f));
    for (int32 k = 1; k < Ticks; ++k)
    {
        const float Tx = X + W * k / float(Ticks);
        DrawRect(FBUI::A(FBUI::IronDeep, 0.60f * Alpha), Tx, Y, FMath::Max(1.f, S), H);
        DrawRect(FBUI::A(FBUI::BrassBright, 0.55f * Alpha), Tx + S, Y, FMath::Max(1.f, 0.75f * S), H * 0.50f);
    }
}

void AFirebirdHUD::Plate(float X, float Y, float W, float H, float Alpha, bool bRim)
{
    Plaque(X, Y, W, H, bRim ? FBUI::Ember : FBUI::Brass, Alpha, bRim);
}

void AFirebirdHUD::Key(const FString& Cap, float X, float Y, float Alpha)
{
    const FVector2D Sz = Measure(Cap, 11.5f, true, false);
    const float W = FMath::Max(24.f * Sc, Sz.X + 14.f * Sc), H = 22.f * Sc;
    const float B = FMath::Max(1.f, 1.1f * Sc);
    // Dark smoked-bronze keycap framed in hairline antique brass with gold-engraved legend
    DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.40f * Alpha), X + Sc, Y + 1.8f * Sc, W, H);
    DrawRect(FBUI::A(FBUI::Brass, 0.85f * Alpha), X - B, Y - B, W + 2.f * B, H + 2.f * B);
    FBGradient(Canvas, X, Y, W, H,
        FBUI::A(FLinearColor::FromSRGBColor(FColor(46, 36, 26)), 0.94f * Alpha),
        FBUI::A(FLinearColor::FromSRGBColor(FColor(20, 15, 11)), 0.96f * Alpha), true);
    DrawRect(FBUI::A(FBUI::Cream, 0.22f * Alpha), X + Sc, Y, W - 2.f * Sc, Sc);
    DrawRect(FBUI::A(FBUI::BrassDark, 0.90f * Alpha), X, Y + H - 2.f * Sc, W, 2.f * Sc);
    Txt(Cap, 11.5f, FBUI::A(FBUI::Gold, Alpha), X + W * 0.5f, Y + 2.5f * Sc, 1, true, false);
}

// Structured 3-column gilded controls folio (used cleanly inside ESC -> Controls; never dumped over gameplay)
void AFirebirdHUD::DrawControls(float X, float Y, float Alpha, bool bMouseRow)
{
    struct FRow { const TCHAR* Cap; const TCHAR* What; };
    const UFirebirdSession* Session = UFirebirdSession::Get(this);
    auto DrawGroup = [&](const TCHAR* Title, const FRow* Rows, int32 Count, float Gx, float ColW)
    {
        Spaced(Title, 11.f, FBUI::A(FBUI::Gold, 0.92f * Alpha), Gx, Y, 3.2f * Sc, true);
        DrawRect(FBUI::A(FBUI::Brass, 0.55f * Alpha), Gx, Y + 19.f * Sc, ColW - 22.f * Sc, 1.2f * Sc);
        for (int32 i = 0; i < Count; ++i)
        {
            const float Ry = Y + 30.f * Sc + i * 33.f * Sc;
            Key(Rows[i].Cap, Gx, Ry, Alpha);
            const float CapW = FMath::Max(24.f * Sc, Measure(Rows[i].Cap, 11.5f, true, false).X + 14.f * Sc);
            Txt(Rows[i].What, 14.f, FBUI::A(FBUI::Cream, 0.95f * Alpha), Gx + CapW + 11.f * Sc, Ry + 1.5f * Sc, 0, false);
        }
    };

    if (Session && Session->bUsingPad)
    {
        static const FRow PadMove[] = {
            { TEXT("L STICK"), TEXT("Move") },
            { TEXT("R STICK"), TEXT("Look & aim") },
            { TEXT("A"), TEXT("Jump") },
            { TEXT("RB"), TEXT("Dash (x2)") },
            { TEXT("B / R3"), TEXT("Crouch / slide") },
            { TEXT("D-PAD"), TEXT("Sensitivity") },
        };
        static const FRow PadFight[] = {
            { TEXT("RT"), TEXT("Shoot sparks") },
            { TEXT("LT"), TEXT("Aim sights") },
            { TEXT("X"), TEXT("Reload / take") },
            { TEXT("Y"), TEXT("Next weapon") },
            { TEXT("LB"), TEXT("Stun finisher") },
            { TEXT("UP"), TEXT("Bell Blaster") },
        };
        static const FRow PadWorld[] = {
            { TEXT("VIEW"), TEXT("Underworld") },
            { TEXT("START"), TEXT("Pause menu") },
        };
        DrawGroup(TEXT("MOVEMENT"), PadMove, bMouseRow ? UE_ARRAY_COUNT(PadMove) : UE_ARRAY_COUNT(PadMove) - 1, X, 248.f * Sc);
        DrawGroup(TEXT("COMBAT"), PadFight, UE_ARRAY_COUNT(PadFight), X + 248.f * Sc, 248.f * Sc);
        DrawGroup(TEXT("ASHGATE"), PadWorld, UE_ARRAY_COUNT(PadWorld), X + 496.f * Sc, 224.f * Sc);
        return;
    }

    static const FRow KbMove[] = {
        { TEXT("WASD"), TEXT("Move") },
        { TEXT("SPACE"), TEXT("Jump") },
        { TEXT("SHIFT"), TEXT("Dash (x2)") },
        { TEXT("CTRL"), TEXT("Slide") },
        { TEXT("MOUSE"), TEXT("Look & aim") },
        { TEXT("[  ]"), TEXT("Sensitivity") },
    };
    static const FRow KbFight[] = {
        { TEXT("LMB"), TEXT("Shoot sparks") },
        { TEXT("RMB"), TEXT("Aim sights") },
        { TEXT("R"), TEXT("Reload") },
        { TEXT("F"), TEXT("Stun finisher") },
        { TEXT("1 2 3"), TEXT("Switch gun") },
        { TEXT("E"), TEXT("Take weapon") },
    };
    static const FRow KbWorld[] = {
        { TEXT("G"), TEXT("Tactical ping") },
        { TEXT("T"), TEXT("Bell salute") },
        { TEXT("U"), TEXT("Underworld") },
        { TEXT("H"), TEXT("Day <-> Night") },
        { TEXT("Q"), TEXT("Bell Blaster") },
        { TEXT("ESC"), TEXT("Pause menu") },
    };
    DrawGroup(TEXT("MOVEMENT"), KbMove, bMouseRow ? UE_ARRAY_COUNT(KbMove) : UE_ARRAY_COUNT(KbMove) - 1, X, 248.f * Sc);
    DrawGroup(TEXT("COMBAT"), KbFight, UE_ARRAY_COUNT(KbFight), X + 248.f * Sc, 248.f * Sc);
    DrawGroup(TEXT("ASHGATE & TEAM"), KbWorld, UE_ARRAY_COUNT(KbWorld), X + 496.f * Sc, 224.f * Sc);
}

FLinearColor AFirebirdHUD::SpeakerTone(const FString& Line)
{
    if (Line.StartsWith(TEXT("RECKONER")))      return FBUI::Blood;
    if (Line.StartsWith(TEXT("CAPT. VANE")))    return FBUI::Ember;
    if (Line.StartsWith(TEXT("RILEY")))         return FBUI::Aether;
    if (Line.StartsWith(TEXT("CLARA")))         return FBUI::BrassBright;
    if (Line.StartsWith(TEXT("ELDER LIN")))     return FBUI::Gold;
    if (Line.StartsWith(TEXT("HARBOR MASTER"))) return FBUI::Gold;
    if (Line.StartsWith(TEXT("ODO")))           return FBUI::Gold;
    return FBUI::Gold;
}

void AFirebirdHUD::Say(const FString& Text, float Seconds, FLinearColor Color, FName VoiceCue)
{
    RadioQueue.Reset();
    if (ActiveRadioVoice.IsValid())
    {
        ActiveRadioVoice->Stop();
        ActiveRadioVoice.Reset();
    }
    Banner = Text;
    BannerColor = Color;
    float FinalSec = Seconds;
    if (!VoiceCue.IsNone())
    {
        float VoiceDur = 0.f;
        if (UAudioComponent* Voice = FB::PlayRadioVoice(this, VoiceCue, 0.96f, &VoiceDur))
        {
            ActiveRadioVoice = Voice;
            if (VoiceDur > 0.f) FinalSec = FMath::Max(FinalSec, VoiceDur + 0.35f);
        }
        else
        {
            FB::Sound2D(this, TEXT("riley_radio"), .6f);
        }
    }
    BannerT = FinalSec;
}

void AFirebirdHUD::QueueSay(const FString& Text, float Seconds, FLinearColor Color, FName VoiceCue)
{
    if (Text.IsEmpty()) return;
    if (BannerT <= 0.f || Banner.IsEmpty())
    {
        Say(Text, Seconds, Color, VoiceCue);
        return;
    }
    RadioQueue.Add({ Text, Seconds, Color, VoiceCue });
}

void AFirebirdHUD::DrawSpeakerMedallion(const FString& Who, float X, float Y, float Size, const FLinearColor& Tone, float Alpha)
{
    FString Id, Mono;
    if (Who.StartsWith(TEXT("RECKONER")))           { Id = TEXT("the_reckoner"); Mono = TEXT("RK"); }
    else if (Who.StartsWith(TEXT("CAPT. VANE")))    { Id = TEXT("captain_vane"); Mono = TEXT("CV"); }
    else if (Who.StartsWith(TEXT("CLARA")))         { Id = TEXT("clara_marshal"); Mono = TEXT("CL"); }
    else if (Who.StartsWith(TEXT("ELDER LIN")))     { Id = TEXT("elder_lin"); Mono = TEXT("EL"); }
    else if (Who.StartsWith(TEXT("RILEY")))         { Id = TEXT("riley"); Mono = TEXT("RL"); }
    else if (Who.StartsWith(TEXT("ODO")))           { Id = TEXT("odo"); Mono = TEXT("OD"); }
    else if (Who.StartsWith(TEXT("HARBOR MASTER"))) { Id = TEXT("harbor_master"); Mono = TEXT("HM"); }
    else if (Who.StartsWith(TEXT("PHOENIX")))       { Id = TEXT("phoenix"); Mono = TEXT("PX"); }
    else                                            { Id = TEXT("ashgate"); Mono = Who.Left(2).ToUpper(); }

    // Lazily check once for an imported Wave 11/12 photoreal character portrait at /Game/Firebird/UI/Portraits/T_Portrait_<id>
    if (!SpeakerPortraitChecked.Contains(Id))
    {
        SpeakerPortraitChecked.Add(Id);
        const FString AssetPath = FString::Printf(TEXT("/Game/Firebird/UI/Portraits/T_Portrait_%s.T_Portrait_%s"), *Id, *Id);
        if (UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *AssetPath))
            SpeakerPortraits.Add(Id, Tex);
    }

    // Engraved dark-iron & burnished-brass medallion frame
    DrawRect(FBUI::A(FBUI::IronDeep, 0.96f * Alpha), X, Y, Size, Size);
    const float Rim = FMath::Max(1.5f, 1.8f * Sc);
    DrawRect(FBUI::A(Tone, 0.92f * Alpha), X, Y, Size, Rim);
    DrawRect(FBUI::A(Tone, 0.92f * Alpha), X, Y + Size - Rim, Size, Rim);
    DrawRect(FBUI::A(Tone, 0.92f * Alpha), X, Y, Rim, Size);
    DrawRect(FBUI::A(Tone, 0.92f * Alpha), X + Size - Rim, Y, Rim, Size);

    if (TObjectPtr<UTexture2D>* Found = SpeakerPortraits.Find(Id); Found && IsValid(*Found))
    {
        FCanvasTileItem Tile(FVector2D(X + Rim, Y + Rim), (*Found)->GetResource(),
            FVector2D(Size - Rim * 2.f, Size - Rim * 2.f), FBUI::A(FLinearColor::White, Alpha));
        Tile.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Tile);
    }
    else
    {
        // Period-authentic stamped brass monogram seal fallback (zero broken textures)
        DrawRect(FBUI::A(Tone, 0.16f * Alpha), X + Rim, Y + Rim, Size - Rim * 2.f, Size - Rim * 2.f);
        Diamond(X + Size * 0.5f, Y + Rim, 2.4f * Sc, FBUI::A(Tone, Alpha));
        Diamond(X + Size * 0.5f, Y + Size - Rim, 2.4f * Sc, FBUI::A(Tone, Alpha));
        Txt(Mono, 13.5f, FBUI::A(Tone, Alpha), X + Size * 0.5f, Y + Size * 0.5f - 9.f * Sc, 1, true, true, true);
    }
}

void AFirebirdHUD::ShowPing(const FVector& At, const FString& Label, bool bDanger, int32 BySeat)
{
    for (int32 i = WorldPings.Num() - 1; i >= 0; --i)
        if (WorldPings[i].BySeat == BySeat) WorldPings.RemoveAt(i);
    WorldPings.Add({ At, Label, bDanger, BySeat, 5.5f });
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
    if (!Paused || !Paused->bPaused) { Paused = nullptr; MenuItems.Reset(); UpdateHeroShowcase(false, -1); }
    ON_SCOPE_EXIT { if (Paused) DrawMenu(Paused); };
    if (!P || Paused) return;   // the play HUD steps aside for the pause menu
    PlayT += Dt;
    const float Cx = W * 0.5f, Cy = H * 0.5f;
    BannerT = FMath::Max(0.f, BannerT - Dt);
    if (BannerT <= 0.f && RadioQueue.Num() > 0)
    {
        const FRadioBeat Next = RadioQueue[0];
        RadioQueue.RemoveAt(0);
        if (ActiveRadioVoice.IsValid())
        {
            ActiveRadioVoice->Stop();
            ActiveRadioVoice.Reset();
        }
        Banner = Next.Text;
        BannerColor = Next.Color;
        float FinalSec = Next.Seconds;
        float VoiceDur = 0.f;
        if (!Next.VoiceCue.IsNone())
        {
            if (UAudioComponent* Voice = FB::PlayRadioVoice(this, Next.VoiceCue, 0.96f, &VoiceDur))
            {
                ActiveRadioVoice = Voice;
                if (VoiceDur > 0.f) FinalSec = FMath::Max(FinalSec, VoiceDur + 0.35f);
            }
            else
            {
                FB::Sound2D(this, TEXT("riley_radio"), .55f);
            }
        }
        else
        {
            FB::Sound2D(this, TEXT("riley_radio"), .55f);
        }
        BannerT = FinalSec;
        UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Banner);
    }
    BigT = FMath::Max(0.f, BigT - Dt);

    // Stratum -2 ("The Sunken Vault") voluntary dread vignette & Stalker grab-and-drag blackout
    if (P->VaultDread > 0.04f || P->VaultTakenT > 0.01f)
    {
        const float DreadA = FMath::Clamp(P->VaultDread, 0.f, 1.f);
        const float Pulse = 0.85f + 0.15f * FMath::Sin(PlayT * (2.6f + DreadA * 4.5f));
        const float Edge = FMath::Lerp(42.f, 150.f, DreadA) * S;
        for (int32 dk = 0; dk < 7; ++dk)
        {
            const float Band = Edge * (dk + 1) / 7.f;
            const float Ak = DreadA * Pulse * (1.f - dk / 7.f) * 0.42f;
            const FLinearColor Ink(0.01f, 0.012f, 0.016f, Ak);
            DrawRect(Ink, 0, 0, W, Band);
            DrawRect(Ink, 0, H - Band, W, Band);
            DrawRect(Ink, 0, 0, Band, H);
            DrawRect(Ink, W - Band, 0, Band, H);
        }
        if (P->VaultTakenT > 0.01f)
        {
            const float BlackA = FMath::Clamp(P->VaultTakenT * 0.92f, 0.f, 0.94f);
            DrawRect(FLinearColor(0.006f, 0.007f, 0.01f, BlackA), 0, 0, W, H);
            const FString TakenTitle = P->VaultRescueRemaining > 0.1f
                ? FString::Printf(TEXT("TAKEN  •  %.0f s FOR SQUAD RESCUE"), P->VaultRescueRemaining)
                : TEXT("TAKEN INTO THE DARK");
            Txt(TakenTitle, 28.f, FBUI::A(FBUI::Cream, FMath::Min(1.f, P->VaultTakenT * 1.6f)), Cx, H * 0.44f, 1, true, true, true);
        }
        else if (DreadA > 0.22f)
        {
            const TCHAR* Whisper = DreadA > 0.72f
                ? TEXT("SOMETHING HEARD YOU  •  THE STAIRS ARE BEHIND YOU")
                : TEXT("THE SUNKEN VAULT  •  TURN BACK WHILE YOU CAN");
            const float WA = FMath::Clamp((DreadA - 0.22f) * 1.4f, 0.f, 0.88f) * Pulse;
            Txt(Whisper, 14.f, FBUI::A(FBUI::Cream, WA), Cx, 96.f * S, 1, true, true, true);
        }
    }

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
        // Which way the hit came from: a filled crimson wedge and arrowhead on a ring round the crosshair,
        // on a dark backing so it reads on the golden town. Full strength for 0.4 s, then it fades.
        // Hits from behind get a bigger mark: they are the ones a player cannot see (agent duels, Dec 2026).
        // Point at the shooter where they are now, not where they stood: a rival who dashed after the shot
        // left the arrow pointing at empty air (screen duel 4). Once they are in front of you, fade it right
        // down: you can see them, and the arrow must not argue with your eyes.
        const FVector From = P->LastHurtBy.IsValid() ? P->LastHurtBy->GetActorLocation() : P->LastHurtFrom;
        const FVector To = (From - P->GetActorLocation()).GetSafeNormal2D();
        const float RelA = FMath::DegreesToRadians(FRotator::NormalizeAxis(To.Rotation().Yaw - P->GetControlRotation().Yaw));
        const float InView = 1.f - FMath::Clamp((FMath::Abs(FMath::RadiansToDegrees(RelA)) - 22.f) / 10.f, 0.f, 1.f);
        const float Alpha = FMath::Clamp(P->HurtDirT / 0.6f, 0.f, 1.f) * (1.f - 0.8f * InView);
        const float Behind = FMath::Clamp((FMath::Abs(RelA) - HALF_PI) / HALF_PI, 0.f, 1.f);   // 0 at the side, 1 dead behind
        const float Fresh = FMath::Clamp((P->HurtDirT - 0.85f) / 0.15f, 0.f, 1.f);              // a pop on each new hit
        const float Sz = S * (1.f + 0.3f * Behind) * (1.f + 0.12f * Fresh);
        // narrow, with a long tip: a wide wedge read as an arc on a ring, and one duel turned the wrong way
        const float R0 = 150.f * S, R1 = R0 + 18.f * Sz, Tip = R1 + 44.f * Sz;
        const float Span = FMath::DegreesToRadians(13.f) * (1.f + 0.25f * Behind);
        const FVector2D C0(Cx, Cy);
        auto Dir = [](float T) { return FVector2D(FMath::Sin(T), -FMath::Cos(T)); };
        auto Tri = [&](const FVector2D& A, const FVector2D& B, const FVector2D& Cc, const FLinearColor& Col)
        {
            FCanvasUVTri T;
            T.V0_Pos = A; T.V1_Pos = B; T.V2_Pos = Cc;
            T.V0_Color = T.V1_Color = T.V2_Color = Col;
            FCanvasTriangleItem Item(T, GWhiteTexture);
            Item.BlendMode = SE_BLEND_Translucent;
            Canvas->DrawItem(Item);
        };
        auto Mark = [&](float Grow, const FLinearColor& Col)
        {
            const float In = R0 - Grow, Out = R1 + Grow, Sp = Span + Grow / R0;
            const int32 N = 8;
            for (int32 k = 0; k < N; ++k)
            {
                const float T0 = RelA - Sp + 2.f * Sp * k / N, T1 = RelA - Sp + 2.f * Sp * (k + 1) / N;
                const FVector2D I0 = C0 + Dir(T0) * In, I1 = C0 + Dir(T1) * In, O0 = C0 + Dir(T0) * Out, O1 = C0 + Dir(T1) * Out;
                Tri(I0, O0, O1, Col); Tri(I0, O1, I1, Col);
            }
            const float W2 = FMath::DegreesToRadians(17.f) + Grow / R0;   // the head is wider than the shaft
            Tri(C0 + Dir(RelA - W2) * Out, C0 + Dir(RelA) * (Tip + Grow * 1.6f), C0 + Dir(RelA + W2) * Out, Col);
        };
        Mark(3.f * S, FLinearColor(0.02f, 0.f, 0.f, 0.55f * Alpha));
        Mark(0.f, FLinearColor(0.95f, 0.08f, 0.03f, 0.92f * Alpha));
    }
    // a release: a warm solar gilt flush, and the heal announced near the top (never over the target)
    if (P->ReleaseFlash > 0.f)
    {
        const float A = FMath::Min(1.f, P->ReleaseFlash * 2.f), Ty = H * 0.2f;
        DrawRect(FLinearColor(1.f, 0.72f, 0.24f, P->ReleaseFlash * 0.08f), 0, 0, W, H);
        Txt(TEXT("LIGHT RELEASED"), 28.f, FBUI::A(FBUI::Gold, A), Cx, Ty, 1, true, true, true);
        FiligreeRule(Cx, Ty + 40.f * S, 110.f * S, FBUI::Gold, A);
        Txt(FString::Printf(TEXT("+%.0f HEALTH   •   +%d SPARKS"), P->LastReleaseHeal, P->ReleaseSparks), 15.f, FBUI::A(FBUI::Cream, A), Cx, Ty + 49.f * S, 1);
    }

    const AFBHall* Hall = AFBHall::Get(GetWorld());
    if (P->bDead && !(Hall && Hall->IsRivet() && Hall->Winner > 0))
    {
        const AFBHall* DeadHall = Hall;
        const bool bCanLift = DeadHall && DeadHall->Holding(P->PlayerIndex);
        if (bCanLift)
        {
            const float LiftFrac = DeadHall->LiftProgress(P->PlayerIndex);
            const float BleedFrac = DeadHall->BleedRemaining(P->PlayerIndex);
            const bool bLifting = LiftFrac > 0.01f;
            const float Pw = 560.f * S, Ph = 158.f * S;
            const FLinearColor AccentCol = bLifting ? FBUI::Gold : FBUI::Blood;
            Plaque(Cx - Pw * 0.5f, Cy - Ph * 0.5f, Pw, Ph, AccentCol, 0.92f, true);
            Txt(bLifting ? TEXT("BEING LIFTED") : TEXT("DOWN  •  CALL FOR A LIFT"), 32.f, AccentCol, Cx, Cy - Ph * 0.5f + 16.f * S, 1, true, true, true);
            FiligreeRule(Cx, Cy - Ph * 0.5f + 62.f * S, 175.f * S, FBUI::Brass, 0.92f);
            const float BarW2 = Pw - 110.f * S, BarY2 = Cy + 4.f * S;
            BrassBar(Cx - BarW2 * 0.5f, BarY2, BarW2, 12.f * S, bLifting ? LiftFrac : BleedFrac, 0.f, bLifting ? FBUI::Gold : FBUI::Ember, 1.f, 4);
            Diamond(Cx - BarW2 * 0.5f - 2.f * S, BarY2 + 6.f * S, 3.6f * S, FBUI::Gold);
            Diamond(Cx + BarW2 * 0.5f + 2.f * S, BarY2 + 6.f * S, 3.6f * S, FBUI::Gold);
            const FString Note = bLifting
                ? FString::Printf(TEXT("Hold steady — you keep your guns when lifted   •   %d%%"), FMath::RoundToInt(LiftFrac * 100.f))
                : FString::Printf(TEXT("A friend beside you lifts you in 2.5 s (keep your guns)   •   %.1f s"), BleedFrac * AFBHall::BleedOut);
            Txt(Note, 15.f, FBUI::Cream, Cx, BarY2 + 24.f * S, 1, false);
        }
        else
        {
            FBGradient(Canvas, 0, Cy - 84 * S, W, 168 * S, FBUI::A(FBUI::IronDeep, 0.84f), FBUI::A(FBUI::Soot, 0.78f), true);
            DrawRect(FBUI::A(FBUI::Brass, 0.9f), 0, Cy - 84 * S, W, 2 * S);
            DrawRect(FBUI::A(FBUI::BrassDark, 0.9f), 0, Cy - 80 * S, W, 1 * S);
            DrawRect(FBUI::A(FBUI::BrassDark, 0.9f), 0, Cy + 80 * S, W, 1 * S);
            DrawRect(FBUI::A(FBUI::Brass, 0.9f), 0, Cy + 82 * S, W, 2 * S);
            Txt(TEXT("KNOCKED DOWN"), 46.f, FBUI::Blood, Cx, Cy - 62 * S, 1, true, true, true);
            FiligreeRule(Cx, Cy + 4 * S, 180.f * S, FBUI::Brass, 0.95f);
            const FString Sub = (DeadHall && DeadHall->bHorde)
                ? (DeadHall->Lights > 0
                    ? FString::Printf(TEXT("Rising at a fresh place...   •   %d %s LEFT"), DeadHall->Lights, DeadHall->Lights == 1 ? TEXT("COMEBACK") : TEXT("COMEBACKS"))
                    : TEXT("No team comebacks left..."))
                : TEXT("It only burns brighter. Rising in a moment...");
            Txt(Sub, 19.f, FBUI::Cream, Cx, Cy + 18 * S, 1, false);
        }
        return;
    }

    // scope, crosshair, hit marks and damage numbers: FBWeaponHud.cpp
    const AHollow* Rel = P->ReleaseTarget();
    const bool Unarmed = Hall && Hall->Together.Unarmed();
    if (!Unarmed) DrawAim(P, Rel != nullptr);
    else if (Hall->Together.Game == EFBGame::Hide && Hall->Together.Seeking(P->PlayerIndex))
        Diamond(Cx,Cy,3*S,FBUI::Cream);
    if (Rel)
    {
        const UFirebirdSession* Ses = UFirebirdSession::Get(this);
        const FString Cap = (Ses && Ses->bUsingPad) ? TEXT("LB") : TEXT("F");
        const FString Verb = TEXT("RELEASE THE LIGHT");
        const float CapW = FMath::Max(26.f * S, Measure(Cap, 13.f).X + 16.f * S);
        const float VerbW = Measure(Verb, 17.f, true, true).X;
        const float Pw = CapW + VerbW + 46.f * S;
        const float Pulse = 0.78f + 0.22f * FMath::Sin(GetWorld()->GetTimeSeconds() * 7.f);
        const float Py = H * .70f;   // low, so it never covers the enemy you are approaching
        Plaque(Cx - Pw * 0.5f, Py, Pw, 44.f * S, FBUI::A(FBUI::Gold, Pulse), 0.90f, true);
        Key(Cap, Cx - Pw * 0.5f + 16.f * S, Py + 10.f * S);
        Txt(Verb, 17.f, FBUI::Gold, Cx - Pw * 0.5f + 16.f * S + CapW + 14.f * S, Py + 10.f * S, 0, true, true, true);
    }

    // ---- the play HUD -------------------------------------------------------------------------
    // Period-authentic 1870-1910 gauges: unobstructed center, warm vignette floor along the bottom,
    // sculpted brass health gauge bottom-left, brass cartridges bottom-right, ornate iron/brass
    // plaques for objectives and blessings.
    const UFirebirdSession* PadSes = UFirebirdSession::Get(this);
    const bool bPad = PadSes && PadSes->bUsingPad;
    TArray<FBox2D, TInlineAllocator<5>> MarkerBounds;
    const float M = 30.f * S, PlH = 76.f * S, Base = H - 26.f * S;
    const float Now = GetWorld()->GetTimeSeconds();
    const FLinearColor Black(0.f, 0.f, 0.f);
    FadeDown(FBUI::IronDeep, 0, H - 132.f * S, W, 132.f * S, 0.f, 0.68f);
    // Tapered corner contrast anchors so white/gold numerals & brass cartridges stay crisp on sunlit Carrara marble
    FadeRight(FBUI::IronDeep, 0, H - 148.f * S, 370.f * S, 148.f * S, 0.56f, 0.f);
    FadeRight(FBUI::IronDeep, W - 380.f * S, H - 148.f * S, 380.f * S, 148.f * S, 0.f, 0.56f);

    // health: engraved serif numeral over a brass-beveled oxblood gauge (matching golden-day.jpg)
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
            const FLinearColor C(0.75f, 0.03f, 0.02f, A * (1.f - k / 4.f) * 0.5f);
            DrawRect(C, 0, 0, W, B); DrawRect(C, 0, H - B, W, B); DrawRect(C, 0, 0, B, H); DrawRect(C, W - B, 0, B, H);
        }
    }
    const float BarW = 264.f * S, BarH = 11.f * S, BarY = Base - BarH - 4.f * S;
    const FLinearColor HpCol = bLowHp ? FBUI::Blood : (P->ReleaseFlash > 0.f ? FBUI::Gold : FBUI::Cream);
    const FString HpStr = FString::FromInt(FMath::Max(0, FMath::CeilToInt(P->Health)));
    Txt(HpStr, 42.f, FBUI::A(HpCol, LowPulse), M, BarY - 56.f * S, 0, true, true, false);
    if (!Hall)
    {
        // Solo / Range compact hero emblem + name crest above the health numeral
        const FFBHeroDef& MyHero = FBHeroes::Get(P->HeroIndex);
        DrawHeroEmblem(M + 10.f * S, BarY - 72.f * S, 8.5f * S, MyHero.Crest, MyHero.Coat, MyHero.Metal, 0.95f);
        Txt(MyHero.Name, 11.5f, FMath::Lerp(MyHero.Coat, FBUI::Gold, 0.45f), M + 24.f * S, BarY - 79.f * S, 0, true, true, true);
    }
    BrassBar(M, BarY, BarW, BarH, HpShown, HpGhost, bLowHp ? FBUI::Blood : FBUI::HealthBar, 1.f, 4);
    Diamond(M - 1.5f * S, BarY + BarH * 0.5f, 3.2f * S, FBUI::BrassBright);
    Diamond(M + BarW + 1.5f * S, BarY + BarH * 0.5f, 3.2f * S, FBUI::BrassBright);

    // dash: antique bronze-framed ember capsules above the right end of the health bar
    {
        const float PipW = 42.f * S, PipH = 7.f * S, Gap = 6.f * S, PipY = BarY - 19.f * S;
        const float PipsX = M + BarW - P->DashCharges * (PipW + Gap) + Gap;
        for (int32 i = 0; i < P->DashCharges; ++i)
        {
            const float Fill = FMath::Clamp(P->DashCharge - i, 0.f, 1.f), X = PipsX + i * (PipW + Gap);
            BrassBar(X, PipY, PipW, PipH, Fill, 0.f, Fill >= 1.f ? FBUI::Ember : FLinearColor(0.45f, 0.24f, 0.10f), 1.f, 1);
        }
        const bool bShowKey = PlayT < 20.f || P->DashCharge < 1.f;
        Txt(bShowKey ? (bPad ? TEXT("DASH  RB") : TEXT("DASH  SHIFT")) : TEXT("DASH"), 11.f, FBUI::BrassBright, PipsX - 10.f * S, PipY - 4.f * S, 2, true, true, true);
        if (P->bSliding) Txt(TEXT("SLIDING"), 13.f, FBUI::Gold, M + BarW + 16.f * S, BarY - 4.f * S, 0, true, true, true);
    }

    // the weapons you carry, brass cartridges and pickup plaques: FBWeaponHud.cpp
    if (!Unarmed) DrawArms(P, bPad, Rel != nullptr);

    // teammates: dyed-cloth ribbon roster top-left + clean tags & co-op lift beacons in world
    int32 Players = 0;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        AFirebirdCharacter* T = *It;
        Players++;
        const FFBHeroDef& THero = FBHeroes::Get(T->HeroIndex);
        const bool bHeldDown = Hall && T->bDead && Hall->Holding(T->PlayerIndex);
        const float LiftFrac = bHeldDown ? Hall->LiftProgress(T->PlayerIndex) : 0.f;
        const float BleedFrac = bHeldDown ? Hall->BleedRemaining(T->PlayerIndex) : 0.f;
        if (Hall)
        {
            const float Y = (66 + 30 * T->PlayerIndex) * S;
            const FLinearColor Tint = FMath::Lerp(T->HeroColor(), FBUI::Cream, .38f);
            Plaque(M, Y, (Hall->Together.Versus() ? 265 : 204) * S, 26 * S, bHeldDown ? (LiftFrac > 0.01f ? FBUI::Gold : FBUI::Blood) : Tint, 0.80f, false);
            DrawRect(Tint, M + 1.5f * S, Y + 1.5f * S, 3.5f * S, 23 * S);
            DrawHeroEmblem(M + 17.f * S, Y + 13.f * S, 7.5f * S, THero.Crest, THero.Coat, THero.Metal, 0.95f);
            const FString TagName = Hall->IsRivet() ? FString(FBRivet::Name(Hall->RivetSeats[T == Hall->Rival ? 1 : 0])) :
                T == P && Hall->Together.Room != EFBGame::None ? TEXT("YOU") :
                Hall->Rival == T && Hall->Together.Room == EFBGame::Flags ?
                    FString::Printf(TEXT("BOT %s"),UFirebirdSession::AISkillName(Hall->RivalSkill)) :
                Hall->Rival == T ? TEXT("AI") : FString(T->HeroName());
            Txt(FString::Printf(TEXT("P%d  %s"), T->PlayerIndex + 1, *TagName), 13.f, Tint, M + 30 * S, Y + 4 * S);
            FString RightTag;
            FLinearColor RightCol = FBUI::Gold;
            if (bHeldDown && LiftFrac > 0.01f) { RightTag = FString::Printf(TEXT("LIFT %d%%"), FMath::RoundToInt(LiftFrac * 100.f)); RightCol = FBUI::Gold; }
            else if (bHeldDown) { RightTag = FString::Printf(TEXT("DOWN %ds"), FMath::CeilToInt(BleedFrac * AFBHall::BleedOut)); RightCol = FBUI::Blood; }
            else if (T->bDead && !Hall->IsRivet()) { RightTag = TEXT("DOWN"); RightCol = FBUI::Blood; }
            else if (Hall->Together.Versus() && Hall->Together.Round)
            {
                const auto& Match = Hall->Together;
                const int32 Seat = T->PlayerIndex;
                const TCHAR* SideLabel = Match.Game == EFBGame::Festival ?
                    (FBParty::Teams(Hall->Party.Key) ? (Match.IsSun(Seat) ? TEXT("SUN") : TEXT("MOON")) : TEXT("TOTAL")) :
                    Match.Game == EFBGame::Flags ?
                    (Seat == Match.SunRunner || Seat == Match.MoonRunner ? TEXT("FLAG") : Match.IsSun(Seat) ? TEXT("SUN") : TEXT("MOON")) :
                    Match.Seeking(Seat) ? (Match.Game == EFBGame::Hide ? TEXT("SEEK") : TEXT("IT")) :
                    (Match.Caught & Match.Bit(Seat)) ? TEXT("FOUND") : TEXT("FREE");
                RightTag = FString::Printf(TEXT("%s  %d"), SideLabel, T->HallScore);
            }
            else RightTag = FString::FromInt(T->HallScore);
            Txt(RightTag, 13.f, RightCol, M + (Hall->Together.Versus() ? 255 : 194) * S, Y + 4 * S, 2);
        }
        if (T == P || (Hall && Hall->Together.Game == EFBGame::Hide)) continue;
        const FVector Sp = Project(T->GetActorLocation() + FVector(0, 0, 140));
        const FLinearColor C = FMath::Lerp(T->HeroColor(), FBUI::Cream, .38f);
        if (bHeldDown)
        {
            // Co-op Revive Beacon: stays visible even off-edge so allies rush over to lift them!
            const FVector Delta = T->GetActorLocation() - P->GetActorLocation();
            const float DistCm = Delta.Size();
            const int32 DistM = FMath::Max(1, FMath::RoundToInt(DistCm / 100.f));
            const bool bNear = DistCm < AFBHall::LiftReach;
            const bool bLifting = LiftFrac > 0.01f;
            const bool bRightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y)) > 0.f;
            const float Bx = Sp.Z > 0.f ? FMath::Clamp(float(Sp.X), 110.f * S, W - 110.f * S) : (bRightSide ? W - 110.f * S : 110.f * S);
            const float By = Sp.Z > 0.f ? FMath::Clamp(float(Sp.Y) - 42.f * S, 110.f * S, H - 150.f * S) : Cy - 30.f * S;
            const FString Beacon = bLifting
                ? FString::Printf(TEXT("LIFTING P%d %s   %d%%"), T->PlayerIndex + 1, T->HeroName(), FMath::RoundToInt(LiftFrac * 100.f))
                : bNear
                    ? FString::Printf(TEXT("STAY CLOSE TO LIFT P%d %s"), T->PlayerIndex + 1, T->HeroName())
                    : FString::Printf(TEXT("%sLIFT P%d %s   %dm"), Sp.Z > 0.f ? TEXT("") : (bRightSide ? TEXT(">> ") : TEXT("<< ")), T->PlayerIndex + 1, T->HeroName(), DistM);
            const float Bw = FMath::Max(176.f * S, Measure(Beacon, 13.f, true, true).X + 36.f * S);
            const FLinearColor BCol = (bLifting || bNear) ? FBUI::Gold : FBUI::Blood;
            Plaque(Bx - Bw * 0.5f, By, Bw, 40.f * S, BCol, 0.90f, false);
            Txt(Beacon, 13.f, BCol, Bx, By + 6.f * S, 1, true, true, true);
            BrassBar(Bx - (Bw - 24.f * S) * 0.5f, By + 27.f * S, Bw - 24.f * S, 6.f * S, bLifting ? LiftFrac : BleedFrac, 0.f, bLifting ? FBUI::Gold : FBUI::Ember, 0.96f, 2);
            continue;
        }
        if (Sp.Z <= 0.f) continue;   // behind the camera
        // In Duel the roster is public, but the floating tag must not give away a flank.
        // Trace the body, not the label anchor high above a wall.
        if (Hall && Hall->bDuel)
        {
            APlayerController* Viewer = GetOwningPlayerController();
            if (!Viewer || T->bDead || T->IsHidden()) continue;
            FVector Eye; FRotator ViewRotation;
            Viewer->GetPlayerViewPoint(Eye, ViewRotation);
            FCollisionQueryParams Sight(SCENE_QUERY_STAT(FBDuelTag), false, P);
            Sight.AddIgnoredActor(T);
            const auto Blocked = [&](double Height)
            {
                return GetWorld()->LineTraceTestByChannel(Eye, T->GetActorLocation() + FVector(0, 0, Height), ECC_Visibility, Sight);
            };
            if (Blocked(0.) && Blocked(42.) && Blocked(70.)) continue;
        }
        const TCHAR* PlayerName = Hall && Hall->IsRivet() ? FBRivet::Name(Hall->RivetSeats[T == Hall->Rival ? 1 : 0]) : T->HeroName();
        const FString Name = FString::Printf(TEXT("P%d %s%s"), T->PlayerIndex + 1, PlayerName, T->bDead ? TEXT("  DOWN") : TEXT(""));
        const auto* Group = Hall && Hall->Together.Versus() ? &Hall->Together : nullptr;
        if (Group && !T->bDead && Group->Game == EFBGame::Infection)
        {
            const bool ItNow = Group->Seeking(T->PlayerIndex);
            Txt(ItNow ? TEXT("INFECTED") : TEXT("RUNNER"), 15.f, ItNow ? FBUI::Ember : FBUI::Aether, Sp.X, Sp.Y - 28*S, 1);
            continue;
        }
        if (Group && !T->bDead && Group->Game == EFBGame::Flags)
        {
            const bool Ally = Group->IsSun(P->PlayerIndex) == Group->IsSun(T->PlayerIndex);
            const bool HasFlag = T->PlayerIndex == Group->SunRunner || T->PlayerIndex == Group->MoonRunner;
            Txt(HasFlag ? (Ally ? TEXT("GUARD") : TEXT("THIEF")) : Ally ? TEXT("TEAMMATE") : TEXT("RIVAL"),
                15.f, Ally ? FBUI::Aether : FBUI::Gold, Sp.X, Sp.Y - 28*S, 1);
        }
        else if (Hall && Hall->bPatrol && !T->bDead)
            Txt(FString::Printf(TEXT("ALLY   /   %s"), *Name), 15.f, FBUI::Aether, Sp.X, Sp.Y - 28 * S, 1);
        else Txt(Name, 15.f, C, Sp.X, Sp.Y - 28 * S, 1);
        BrassBar(Sp.X - 28 * S, Sp.Y - 2 * S, 56 * S, 6 * S, FMath::Clamp(T->Health / T->MaxHealth, 0.f, 1.f), 0.f, C, 0.92f, 1);
    }

    // top-left mode nameplate, top-center objective/boss plaque, bottom-right Bell Blaster & blessings
    AFBRange* R = Hall ? nullptr : AFBRange::Get(GetWorld());
    if (Hall)
    {
        const bool Rush = Hall->Competitive();
        const FLinearColor Accent = Rush ? FBUI::Gold : FBUI::BrassBright;
        const float Y = 22 * S;
        const TCHAR* ModeTitle = Hall->Together.Room != EFBGame::None ? FBTogether::Title(Hall->Together.Room) : Hall->bPatrol ? TEXT("FREE PATROL") : Hall->bContract ? TEXT("PORT CONTRACT") : Hall->bGiants ? TEXT("GIANTS") : Hall->bMarch ? TEXT("MISSION") : Hall->bArena ? TEXT("FREE FOR ALL") : Hall->bMission ? TEXT("FURNACE") : Hall->bHorde ? TEXT("ZOMBIES") : Hall->bDuel ? TEXT("DUEL") : Rush ? TEXT("SPARK RUSH") : TEXT("SIEGE");
        Plaque(M, Y, (Hall->Together.Versus() ? 265 : 204) * S, 36 * S, Accent, 0.86f, true);
        Spaced(ModeTitle, 13.f, Accent, M + 14 * S, Y + 10 * S, 2.f * S, true);
        if (!Rush && Hall->Winner < 0 && !Hall->bWaiting)
        {
            const float Wait = P->BellRemaining();
            const float Right = W - M, Top = H - 114 * S;
            const FString KeyStr = bPad ? TEXT("D-UP") : TEXT("Q");
            const FString Bell = Wait > 0 ? FString::Printf(TEXT("BELL  %.1f s"), Wait) : KeyStr + TEXT("  •  BELL BLASTER");
            if (P->Sparks <= 0 && !Hall->Countdown && !P->bDead)
                Txt(bPad ? TEXT("D-UP to crack   •   LB to rescue for sparks") : TEXT("Q to crack   •   F to rescue for sparks"),
                    15.f, FBUI::Gold, Cx, H - 96 * S, 1);
            Txt(Bell, 13.f, Wait > 0 ? FBUI::Muted : FBUI::Aether, Right, Top, 2, true, true, true);
            BrassBar(Right - 144 * S, Top + 20 * S, 144 * S, 5 * S, FMath::Clamp(1.f - Wait / P->BellDuration(), 0.f, 1.f), 0.f, Wait > 0 ? FBUI::Brass : FBUI::Aether, 0.95f, 1);
            const TCHAR* Titles[] = { TEXT("QUICKSILVER"), TEXT("ECHO"), TEXT("DAWNHEART") };
            const FLinearColor Colors[] = { FBUI::Gold, FBUI::Aether, FBUI::Moss };
            int32 Row = 0;
            for (int32 i = 0; i < 3; ++i)
            {
                const int32 Rank = P->Rank(i + 1);
                if (Rank)
                {
                    const FString Badge = FString::Printf(TEXT("%s   %d"), Titles[i], Rank);
                    const float Bw = Measure(Badge, 12.f, true, true).X + 22.f * S;
                    Plaque(Right - Bw, Y + 30.f * S * Row, Bw, 24.f * S, Colors[i], 0.82f, false);
                    Txt(Badge, 12.f, Colors[i], Right - 10.f * S, Y + 30.f * S * Row + 4.f * S, 2, true, true, true);
                    ++Row;
                }
            }
            if (Hall->OffersBlessing())
            {
                const int32 Pick = P->Choice(Hall->Wave);
                const float TopY = H * .65f;
                if (!Pick)
                {
                    const TCHAR* Perks[] = { TEXT("Reload 0.2 s sooner"), TEXT("Bell returns 1.5 s sooner"), TEXT("Rescue +10 HP, allies +5") };
                    const TCHAR* Pad[] = { TEXT("LEFT"), TEXT("DOWN"), TEXT("RIGHT") };
                    const float BoxW = 768.f * S, BoxH = 162.f * S;
                    Plaque(Cx - BoxW * 0.5f, TopY, BoxW, BoxH, FBUI::Gold, 0.93f, true);
                    Txt(TEXT("CHOOSE A BLESSING"), 17.f, FBUI::Gold, Cx, TopY + 12.f * S, 1, true, true, true);
                    FiligreeRule(Cx, TopY + 36.f * S, 180.f * S, FBUI::Brass, 0.85f);
                    for (int32 i = 0; i < 3; ++i)
                    {
                        const float CardW = 236.f * S, CardH = 82.f * S;
                        const float CardX = Cx + (i - 1) * 248.f * S - CardW * 0.5f;
                        const float CardY = TopY + 46.f * S;
                        Plaque(CardX, CardY, CardW, CardH, Colors[i], 0.88f, true);
                        DrawRect(FBUI::A(Colors[i], 0.08f), CardX + 2.f * S, CardY + 3.f * S, CardW - 4.f * S, CardH - 5.f * S);
                        const FString Bind = bPad ? FString(Pad[i]) : FString::FromInt(i + 1);
                        Key(Bind, CardX + 14.f * S, CardY + 14.f * S);
                        Txt(Titles[i], 15.f, Colors[i], CardX + 52.f * S, CardY + 16.f * S, 0, true, true, true);
                        Txt(Perks[i], 13.f, FBUI::Cream, CardX + CardW * 0.5f, CardY + 50.f * S, 1, false);
                    }
                    Txt(TEXT("Stacks for this run   •   Quicksilver if time runs out"), 12.5f, FBUI::Muted, Cx, TopY + 136.f * S, 1, false);
                }
                else
                {
                    const float PickW = 320.f * S;
                    Plaque(Cx - PickW * 0.5f, TopY + 18.f * S, PickW, 46.f * S, Colors[Pick - 1], 0.92f, true);
                    Txt(FString::Printf(TEXT("%s   •   RANK %d"), Titles[Pick - 1], P->Rank(Pick)), 16.f, Colors[Pick - 1], Cx, TopY + 29.f * S, 1, true, true, true);
                }
            }
        }
        FString Goal;
        if (Hall->bDeckDuel && Hall->Winner >= 0)
            Goal = FString::Printf(TEXT("BACK TO FREE PATROL IN %d"), Hall->Countdown);
        else if (Hall->bWaiting)
        {
            Goal = PadSes ? PadSes->HostDetails() : FString();
            if (Goal.IsEmpty()) Goal = TEXT("Waiting for a friend   •   Join from Play LAN");
            else Goal += PadSes->bPrivate ? TEXT("   •   Join by Code") : TEXT("   •   Waiting for a friend");
        }
        else if (Hall->IsRivet() && Hall->Winner > 0)
        {
            int32 Left = 0;
            for (const TCHAR Tag : Hall->RivetTags) Left += Tag == '1' ? 1 : 0;
            Goal = FString::Printf(TEXT("FULL TIME   /   %s  %d - %d  %s"),
                FBRivet::Name(Hall->RivetSeats[0]), Left, Hall->RivetTags.Len() - Left, FBRivet::Name(Hall->RivetSeats[1]));
        }
        else if (Hall->Winner >= 0) Goal = FString::Printf(TEXT("Next round in %d   •   %s for menu"), Hall->Countdown, bPad ? TEXT("START") : TEXT("ESC"));
        else if (Hall->Together.Room != EFBGame::None)
        {
            const auto& Match = Hall->Together;
            const int32 Seat = P->PlayerIndex;
            const bool GoldTeam = Match.IsSun(Seat);
            auto Marker = [&](FVector Point, const TCHAR* Text, FLinearColor Color)
            {
                const FVector Pos = Project(Point + FVector(0,0,85));
                const bool Behind = Pos.Z <= 0;
                const float Side = FVector::DotProduct(Point - P->GetActorLocation(), P->GetActorRightVector());
                const float X = FMath::Clamp(Behind ? (Side < 0 ? 0.f : W) : float(Pos.X), 85*S, W-85*S);
                const float My = FMath::Clamp(Behind ? Cy : float(Pos.Y), H*.33f, H*.68f);
                const int32 Metres = FMath::RoundToInt(FVector::Dist(Point, P->GetActorLocation()) / 100.);
                Plaque(X-76*S,My-13*S,152*S,26*S,Color,.9f,false);
                Txt(FString::Printf(TEXT("%s  %dm"),Text,Metres),13.f,Color,X,My-9*S,1,true,true,true);
                if (Hall->Defense() || Match.Game == EFBGame::Festival) Diamond(X,My+18*S,4*S,Color);
                else
                {
                    DrawRect(Color,X-2*S,My+14*S,2*S,25*S);
                    for (int32 Stripe=0; Stripe<12; ++Stripe)
                        DrawRect(Color,X,My+(15+Stripe)*S,(19-FMath::Abs(Stripe-6))*S,1.1f*S);
                }
            };
            if (Hall->Defense())
            {
                Marker(FBTogether::Base(), TEXT("CORE"), FBUI::Aether);
                Goal = FString::Printf(TEXT("Core %d   +%d shield   |   %s"), Match.Core, Match.Shield,
                    Hall->Countdown ? *FString::Printf(TEXT("Stand at the core to build  %ds"),Hall->Countdown) :
                    *FString::Printf(TEXT("Wave %d/3   Stop %d raiders"),Hall->Wave,Hall->Left));
            }
            else if (Hall->Countdown)
            {
                const auto& Run = Hall->Party;
                const int32 Next = Run.RoundKey(Hall->Wave+1);
                Goal = Match.Room == EFBGame::Party ?
                    FString::Printf(TEXT("%s    %s    |    %d"), Hall->Wave == 0 ? TEXT("First up") :
                        Run.Tournament() && Hall->Wave+1 == Run.Length() ? TEXT("Double points!") :
                        !Match.Winners ? TEXT("Draw. Next up") : (Match.Winners & Match.Bit(Seat)) ? TEXT("You won! Next up") : TEXT("Next up"),
                        FBParty::Name(Next),Hall->Countdown) :
                    FString::Printf(TEXT("%s  in %d"),ModeTitle,Hall->Countdown);
                if (Match.Room == EFBGame::Party)
                    Txt(FBParty::Rule(Next),16.f,FBUI::Cream,Cx,Y+80*S,1,true,true,true);
            }
            else if (Match.Game == EFBGame::Festival && Match.Bit(Seat))
            {
                const auto& Run = Hall->Party;
                const bool Buttons = FBParty::Buttons(Run.Key);
                Goal = FString::Printf(TEXT("%s    |    %ds"),FBParty::Rule(Run.Key),Match.Seconds);
                if (!Buttons)
                {
                    const TCHAR* Label = Run.Key == FBParty::Water ? (Run.Progress[Seat]%2 ? TEXT("FIRE") : TEXT("PUMP")) :
                        Run.Key == FBParty::Hold ? TEXT("LIGHT") : Run.Key == FBParty::Rooftop ? TEXT("GATE") :
                        Run.Key == FBParty::Beacon && Run.Progress[Seat]<3 ? TEXT("BEACON") : TEXT("BELL");
                    Marker(FBParty::Gate(Run.Target(Seat)), Label, FBUI::Aether);
                }
                const float CardY = Buttons ? Cy-64*S : H*.74f;
                const float Wide = FMath::Min(W-32*S,660*S);
                Plaque(Cx-Wide*.5f,CardY,Wide,(Buttons ? 148:72)*S,FBUI::Brass,.94f,true);
                Txt(Run.Hint(Seat),23.f,FBUI::Gold,Cx,CardY+8*S,1,true,true,true);
                Txt(FString::Printf(TEXT("%s   |   %d this round"),FBParty::Teams(Run.Key) ?
                    (GoldTeam ? TEXT("SUN TEAM") : TEXT("MOON TEAM")) : TEXT("YOUR SCORE"),Run.Points[Seat]),
                    15.f,FBUI::Cream,Cx,CardY+43*S,1,true,true,true);
                if (Buttons)
                    for (int32 B=1; B<=3; ++B)
                    {
                        const float BX = Cx+(B-2)*Wide*.30f;
                        const bool Lit = Run.Pick[Seat]==B;
                        const FLinearColor Tint = Lit ? FBUI::Gold : FBUI::Parchment;
                        Plaque(BX-Wide*.135f,CardY+76*S,Wide*.27f,51*S,Tint,.94f,Lit);
                        Txt(FString::Printf(TEXT("%d   %s"),B,bPad ? (B==1 ? TEXT("LEFT") : B==2 ? TEXT("DOWN") : TEXT("RIGHT")) :
                            (Lit ? TEXT("PICKED") : TEXT("KEY"))),16.f,Tint,BX,CardY+90*S,1,true,true,true);
                    }
            }
            else if (Match.Game == EFBGame::Flags)
            {
                const int32 Carrier = GoldTeam ? Match.SunRunner : Match.MoonRunner;
                const int32 Thief = GoldTeam ? Match.MoonRunner : Match.SunRunner;
                if (Carrier >= 0 || FVector::Dist(P->GetActorLocation(), FBTogether::Flag(GoldTeam)) > 300.)
                    Marker(FBTogether::Flag(GoldTeam), TEXT("HOME"), FBUI::Aether);
                if (Carrier < 0) Marker(FBTogether::Flag(!GoldTeam), TEXT("TAKE FLAG"), FBUI::Gold);
                Goal = FString::Printf(TEXT("%s   Sun %d - %d Moon   |   %s   %ds"), GoldTeam ? TEXT("SUN") : TEXT("MOON"),
                    Match.SunGoals,Match.MoonGoals, Carrier == Seat ? TEXT("Run home!") : Carrier >= 0 ? TEXT("Guard your runner") :
                    Thief >= 0 ? TEXT("Stop the thief!") : TEXT("Steal their flag"),Match.Seconds);
            }
            else
            {
                const bool Hide = Match.Game == EFBGame::Hide;
                if (Match.Blind(Seat))
                {
                    DrawRect(FBUI::IronDeep,0,0,W,H);
                    Txt(Hide ? TEXT("YOU SEEK") : TEXT("YOU ARE IT"),42,FBUI::Gold,Cx,Cy-68*S,1,true,true,true);
                    Txt(Hide ? TEXT("Look at a friend from within 6 m to find them.") : TEXT("Get close to tag a runner. They join your side."),
                        21,FBUI::Cream,Cx,Cy+12*S,1);
                }
                const TCHAR* Hint = Match.HeadStart ? (Match.Blind(Seat) ? TEXT("Give them a head start") : Hide ? TEXT("Find a hiding spot!") : TEXT("Run and hide!")) :
                    Match.Seeking(Seat) ? (Hide ? TEXT("Seek   Look at a friend within 6 m") : TEXT("Infected   Touch a runner")) :
                    (Match.Caught & Match.Bit(Seat)) ? TEXT("Found! Play the bell pattern below") :
                    Hide ? TEXT("Stay out of sight") : TEXT("Stay away from the infected");
                Goal = FString::Printf(TEXT("%s   |   %ds"), Hint, Match.HeadStart ? Match.HeadStart : Match.Seconds);
            }
            if (Match.Room == EFBGame::Party && Hall->Wave > 0)
            {
                const auto& Run = Hall->Party;
                Plaque(Cx-206*S,Y+40*S,412*S,28*S,FBUI::Gold,.86f,false);
                Txt(FString::Printf(TEXT("%d / %d    %s     |     %d %s"),Hall->Wave,Run.Length(),FBParty::Name(Run.Key),P->HallScore,
                    Run.Tournament() ? TEXT("pts") : P->HallScore == 1 ? TEXT("star") : TEXT("stars")),15,FBUI::Gold,Cx,Y+44*S,1);
            }
            if (Match.Game == EFBGame::Hide && (Match.Caught & Match.Bit(Seat)) && !Match.Seeking(Seat) && !Hall->Countdown)
            {
                const int32 Count = Hall->Party.Rhythm[Seat];
                const int32 Key = Hall->Party.Correct(Count);
                DrawRect(FBUI::A(FBUI::IronDeep,1.f),0,H*.2f,W,H*.8f);
                Txt(FString::Printf(TEXT("PLAY BELL %d    /    %d RINGS"),Key,Count),30.f,FBUI::Gold,Cx,Cy,1,true,true,true);
                Txt(bPad ? TEXT("1 Left     2 Down     3 Right") : TEXT("Press 1, 2 or 3"),16.f,FBUI::Cream,Cx,Cy+52*S,1);
            }
        }
        else if (Hall->bFinale)
        {
            if ((Hall->bMarch || Hall->bContract) && SaidLeg < 100)
            {
                SaidLeg = 100;
                const FString Line = Hall->bContract ? FString(Hall->Contract().BossRadio) : FString(TEXT("RECKONER: ASHGATE: 97% COUNTED. REMAINDER: ONE FLAME."));
                const FLinearColor Tone = SpeakerTone(Line);
                if (Hall->bContract)
                {
                    const FName BossCue(*FString::Printf(TEXT("radio_%s_boss"), Hall->Contract().Id));
                    Say(Line, 5.4f, Tone, BossCue);
                    if (Hall->Contract().ReckonerBossRadio && Hall->Contract().ReckonerBossRadio[0])
                    {
                        const FName ReckCue(*FString::Printf(TEXT("radio_%s_reckoner"), Hall->Contract().Id));
                        QueueSay(Hall->Contract().ReckonerBossRadio, 6.2f, FBUI::Blood, ReckCue);
                    }
                    // Dynamic Neighbor-Memory Callback in Act III (greatfire) grounded in real FBWorldDrama state
                    if (FCString::Stricmp(Hall->Contract().Id, TEXT("greatfire")) == 0)
                    {
                        const FFBWorldDramaState& Drama = FBWorldDrama::State();
                        for (const FFBMemoryCallbackDef& Mem : FBContracts::MemoryCallbacks())
                        {
                            if (Mem.StageSlot != 100) continue;
                            const bool bMatch = (FCString::Stricmp(Mem.TriggerKey, TEXT("deals_cut")) == 0 && Drama.DealsCut > 0)
                                || (FCString::Stricmp(Mem.TriggerKey, TEXT("grudge_high")) == 0 && Drama.DealsCut == 0 && Drama.SyndicateGrudge >= 45);
                            if (bMatch)
                            {
                                const FName MemCue(*FString::Printf(TEXT("radio_mem_%s"), Mem.Id));
                                QueueSay(Mem.Radio, 5.6f, SpeakerTone(Mem.Radio), MemCue);
                                break;
                            }
                        }
                    }
                }
                else
                {
                    Say(Line, 5.4f, Tone);
                    FB::Sound2D(this, TEXT("riley_radio"), .6f);
                }
                UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Line);
            }
            const auto* Boss = Hall->Titan;
            Goal = Hall->bGiants ? FString::Printf(TEXT("A COLOSSAL GIANT APPROACHES   •   %d"), Hall->Countdown)
                : FString::Printf(TEXT("THE GIANT BOSS RISES   •   %d"), Hall->Countdown);
            if (IsValid(Boss))
            {
                const bool Windup = Boss->State == EHollowState::Windup;
                const float Reach = FVector::Dist2D(Boss->GetActorLocation(), P->GetActorLocation()) - Boss->Radius();
                const TCHAR* Phase = Boss->LifeFraction > .5f ? TEXT("PHASE I") : TEXT("PHASE II");
                Goal = Hall->bGiants
                    ? FString::Printf(TEXT("BOSS %d / 3   •   %s   •   %s"), FMath::Clamp(Hall->Wave - 1, 1, 3), Boss->BossTitle(), Phase)
                    : FString::Printf(TEXT("%s   •   %s"), Boss->BossTitle(), Phase);
                FString Cue;
                if (Boss->IsCracked()) Cue = FString::Printf(TEXT("Move close   •   %s to free the %s"), bPad ? TEXT("LB") : TEXT("F"), Boss->BossTitle());
                else if (Boss->PulseAt >= 0 && Reach > 0)
                    Cue = Reach < Boss->ActivePulseSpeed() * .39f ? TEXT("JUMP NOW") : TEXT("Jump over the red ring");
                else if (Windup && Boss->bPulse) Cue = TEXT("Shockwave   •   Get ready to jump");
                else if (Windup && Boss->ForgeCounterDue()) Cue = Boss->MarkedSeat == P->PlayerIndex ?
                    TEXT("Five shots at you! Dash sideways") : TEXT("Five shots! Stay clear of the marked player");
                else if (Boss->ForgeCounterDue() && Boss->Pulses > 0) Cue = TEXT("Armor up until the five shots   /   Save your dash");
                else if (Windup) Cue = Boss->MarkedSeat == P->PlayerIndex ? TEXT("Marked   •   Dodge sideways") : FString::Printf(TEXT("P%d marked   •   Move clear"), Boss->MarkedSeat + 1);
                const FLinearColor Tone = Boss->IsCracked() ? FBUI::Gold : FBUI::Ember;
                const float BossBarW = 416.f * S;
                BrassBar(Cx - BossBarW * 0.5f, Y + 42.f * S, BossBarW, 10.f * S, Boss->LifeFraction, 0.f, Tone, 0.96f, 2);
                Diamond(Cx - BossBarW * 0.5f - 2.f * S, Y + 47.f * S, 3.8f * S, FBUI::Gold);
                Diamond(Cx + BossBarW * 0.5f + 2.f * S, Y + 47.f * S, 3.8f * S, FBUI::Gold);
                if (!Cue.IsEmpty())
                {
                    const float Box = Measure(Cue, 15.f).X + 40 * S;
                    Plaque(Cx - Box * 0.5f, Y + 58 * S, Box, 34 * S, Boss->IsCracked() ? FBUI::Gold : FBUI::Ember, 0.88f, false);
                    Txt(Cue, 15.f, FBUI::Cream, Cx, Y + 65 * S, 1);
                }
            }
        }
        else if (Hall->bContract)
        {
            const FFBContractStage& St = Hall->ContractStage();
            const FVector Site = St.At;
            const FVector Delta = Site - P->GetActorLocation();
            Goal = St.Goal;
            if (SaidLeg < Hall->Step && PlayT > 0.8f)
            {
                SaidLeg = Hall->Step;
                const FString Line = St.Radio;
                const FName CueA(*FString::Printf(TEXT("radio_%s_s%d_a"), Hall->Contract().Id, Hall->Step));
                Say(Line, 5.4f, SpeakerTone(Line), CueA);
                bool bQueuedMem = false;
                if (FCString::Stricmp(Hall->Contract().Id, TEXT("greatfire")) == 0)
                {
                    const FFBWorldDramaState& Drama = FBWorldDrama::State();
                    for (const FFBMemoryCallbackDef& Mem : FBContracts::MemoryCallbacks())
                    {
                        if (Mem.StageSlot != Hall->Step) continue;
                        const bool bMatch = (FCString::Stricmp(Mem.TriggerKey, TEXT("cleared_fire")) == 0 && Drama.ClearedContracts.Contains(TEXT("fire")))
                            || (FCString::Stricmp(Mem.TriggerKey, TEXT("cleared_canton")) == 0 && Drama.ClearedContracts.Contains(TEXT("canton")))
                            || (FCString::Stricmp(Mem.TriggerKey, TEXT("convoys_2")) == 0 && Drama.ConvoysIntercepted >= 2)
                            || (FCString::Stricmp(Mem.TriggerKey, TEXT("cleared_antkin")) == 0 && Drama.ClearedContracts.Contains(TEXT("antkin")));
                        if (bMatch)
                        {
                            const FName MemCue(*FString::Printf(TEXT("radio_mem_%s"), Mem.Id));
                            QueueSay(Mem.Radio, 5.4f, SpeakerTone(Mem.Radio), MemCue);
                            bQueuedMem = true;
                            break;
                        }
                    }
                }
                if (!bQueuedMem && St.FollowUpRadio && St.FollowUpRadio[0])
                {
                    const FName CueB(*FString::Printf(TEXT("radio_%s_s%d_b"), Hall->Contract().Id, Hall->Step));
                    QueueSay(St.FollowUpRadio, 5.2f, SpeakerTone(St.FollowUpRadio), CueB);
                }
                UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Line);
            }
            const bool bInZoneNow = Delta.Size2D() <= St.Radius && FMath::Abs(Delta.Z) <= 220.f;
            if (Hall->Left > 0) Goal += FString::Printf(TEXT("   •   %d LEFT"), Hall->Left);
            if (!bInZoneNow && Hall->Charge > 0 && Hall->Charge < 100) Goal += FString::Printf(TEXT("   •   %s %d%%"), St.ActionVerb, Hall->Charge);
            if (Hall->Countdown) Goal += FString::Printf(TEXT("   •   BLESSING  %d"), Hall->Countdown);
            if (Hall->Charge < 100)
            {
                const bool Inside = Delta.Size2D() <= St.Radius && FMath::Abs(Delta.Z) <= 220.f;
                const FVector Marker = Project(Site + FVector(0, 0, 170));
                const bool RightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y)) > 0;
                const float X = Inside ? Cx : Marker.Z > 0 ? FMath::Clamp(float(Marker.X), 110 * S, W - 110 * S) : RightSide ? W - 110 * S : 110 * S;
                const float My = Inside ? H * .76f : Marker.Z > 0 ? FMath::Clamp(float(Marker.Y), 120 * S, H - 155 * S) : Cy - 40 * S;
                const FString Label = Inside
                    ? (St.HoldSec > 0.f ? FString::Printf(TEXT("%s   %d%%"), St.ActionVerb, Hall->Charge) : FString(St.Marker))
                    : FString::Printf(TEXT("%s %s   %dm"), Marker.Z > 0 ? TEXT("") : RightSide ? TEXT(">>") : TEXT("<<"), St.Marker, FMath::CeilToInt(Delta.Size2D() / 100.f));
                const float Mw = FMath::Max(184.f * S, Measure(Label, 13.5f, true, true).X + 34.f * S);
                Plaque(X - Mw * 0.5f, My - 4 * S, Mw, (St.HoldSec > 0.f ? 38.f : 28.f) * S, FBUI::Gold, 0.88f, false);
                Txt(Label, 13.5f, FBUI::Gold, X, My + 2 * S, 1, true, true, true);
                if (St.HoldSec > 0.f)
                    BrassBar(X - (Mw * 0.5f - 10 * S), My + 24 * S, Mw - 20 * S, 5.5f * S, Hall->Charge / 100.f, 0.f, FBUI::Gold, 0.96f, 1);
            }
        }
        else if (Hall->bMarch)
        {
            const FVector Site = Hall->Beacon();
            const FVector Delta = Site - P->GetActorLocation();
            Goal = Hall->Stop().Goal;
            const FVector Here = P->GetActorLocation();
            if (Hall->Step == 3 && Hall->QuayAvailable() && Here.Y < -1710.f && Here.X < -4400.f)
            {
                if (Here.X < -6650.f && !Hall->bQuayDown)
                    Goal = Hall->QuayRelease < 0.f ? TEXT("SHOOT THE RED LOCK") : TEXT("BRIDGE LOWERING");
                else if (Hall->bQuayDown)
                    Goal = Here.X < -5150.f ? TEXT("CROSS THE FREIGHT BRIDGE") : TEXT("UP THE QUAY STAIRS");
            }
            if (SaidLeg < Hall->Step && PlayT > 1.f)        // each line once, as its leg begins; a second try stays quiet
            {
                SaidLeg = Hall->Step;
                const FString Line = Hall->Step == 2 && Hall->bLaneSafe
                    ? TEXT("ODO: BACK STAIRS CLEAR! SPARKS ON THE BOOKSELLER'S BALCONY.")
                    : Hall->Stop().Radio;
                Say(Line, 5.f, Line.StartsWith(TEXT("ODO")) ? FBUI::Gold : FBUI::Aether);
                FB::Sound2D(this, TEXT("riley_radio"), .6f);
                UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Line);
            }
            if (Hall->Left) Goal += FString::Printf(TEXT("   •   %d LEFT"), Hall->Left);
            if (Hall->Countdown) Goal += FString::Printf(TEXT("   •   BLESSING  %d"), Hall->Countdown);
            // Arrival is a line across the road. Once across it the player
            // needs the remaining count, even when they took the high route.
            if (Delta.X > 150.f && Hall->Winner < 0)
            {
                const FVector Marker = Project(Site + FVector(0, 0, 230));
                const bool RightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y)) > 0;
                const bool OnScreen = Marker.Z > 0 && Marker.X >= 70 * S && Marker.X <= W - 70 * S;
                const float X = OnScreen ? Marker.X : RightSide ? W - 70 * S : 70 * S;
                const float Top = (BannerT > 0.f ? 132.f : 90.f) * S;
                const float Bottom = Cy - 132.f * S;
                const float My = OnScreen ? FMath::Clamp(float(Marker.Y), Top, Bottom) : Bottom;
                const FString Far = FString::Printf(TEXT("%s%dm"), OnScreen ? TEXT("") : RightSide ? TEXT(">> ") : TEXT("<< "), FMath::CeilToInt(Delta.Size2D() / 100));
                const float Box = Measure(Far, 13.f).X + 24 * S;
                MarkerBounds.Emplace(FVector2D(X - Box * .5f, My), FVector2D(X + Box * .5f, My + 26 * S));
                Plaque(X - Box * 0.5f, My, Box, 26 * S, FBUI::Gold, 0.80f, false);
                Txt(Far, 13.f, FBUI::Gold, X, My + 5 * S, 1);
            }
        }
        else if (Hall->bMission && !Hall->Countdown)
        {
            Goal = FString::Printf(TEXT("RELAY %d / 3   •   %s   •   %d LEFT"), Hall->Wave,
                Hall->Charge == 100 ? TEXT("SECURED") : *FString::Printf(TEXT("HOLD %d%%"), Hall->Charge), Hall->Left);
            if (Hall->Charge < 100)
            {
                const FVector Site = Hall->Beacon();
                const FVector Marker = Project(Site + FVector(0, 0, 150));
                const FVector Delta = Site - P->GetActorLocation();
                const bool Inside = Delta.Size2D() <= 240;
                const bool RightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y)) > 0;
                const float X = Inside ? Cx : Marker.Z > 0 ? FMath::Clamp(float(Marker.X), 100 * S, W - 100 * S) : RightSide ? W - 100 * S : 100 * S;
                const float My = Inside ? H * .78f : Marker.Z > 0 ? FMath::Clamp(float(Marker.Y), 125 * S, H - 155 * S) : Cy;
                Plaque(X - 84 * S, My - 4 * S, 168 * S, 36 * S, FBUI::Aether, 0.88f, false);
                Txt(Inside ? FString(TEXT("HOLD HERE")) : FString::Printf(TEXT("%s RELAY   %dm"), Marker.Z > 0 ? TEXT("") : RightSide ? TEXT(">>") : TEXT("<<"), FMath::CeilToInt(Delta.Size2D() / 100)), 14.f, FBUI::Aether, X, My + 2 * S, 1, true, true, true);
                BrassBar(X - 74 * S, My + 23 * S, 148 * S, 5 * S, Hall->Charge / 100.f, 0.f, FBUI::Aether, 0.95f, 1);
            }
        }
        else if (Hall->bPatrol && Hall->DeckOffer)
            Goal = Hall->DeckOffer == P->PlayerIndex + 1 ? TEXT("DUEL INVITE SENT   /   WAITING FOR A REPLY") :
                FString::Printf(TEXT("P%d OFFERS A DUEL   /   %s TO ANSWER"), Hall->DeckOffer, bPad ? TEXT("START") : TEXT("ESC"));
        else if (Hall->bPatrol && GetWorld()->GetTimeSeconds() - P->AllyHintAt < FBDeck::HintSeconds)
            Goal = Hall->OnSkylark() && Players == 2 ?
                FString::Printf(TEXT("ALLY   /   SHOTS PASS THROUGH   /   %s FOR DUEL"), bPad ? TEXT("START") : TEXT("ESC")) :
                FString(TEXT("ALLY   /   SHOTS PASS THROUGH TEAMMATES"));
        else if (Hall->bPatrol && Hall->OnSkylark())
            Goal = FString::Printf(TEXT("THE SKYLARK   /   %s FOR DECK DUEL"), bPad ? TEXT("START") : TEXT("ESC"));
        else if (Hall->bPatrol)
            Goal = TEXT("LIVING PORT   •   ROAM ASHGATE, INTERCEPT CONVOYS & DEALS   •   [U] LEDGER   •   [N] DAY/NIGHT");
        else if (Hall->bHorde && !Hall->Countdown)
            Goal = Hall->Lights > 0
                ? FString::Printf(TEXT("SWARM  %d / %d   •   %d LEFT   •   %d %s"), Hall->Wave, AFBHall::HordeWaves, Hall->Left, Hall->Lights, Hall->Lights == 1 ? TEXT("COMEBACK") : TEXT("COMEBACKS"))
                : FString::Printf(TEXT("SWARM  %d / %d   •   %d LEFT   •   FINAL STAND"), Hall->Wave, AFBHall::HordeWaves, Hall->Left);
        else if ((Hall->bMission || Hall->bHorde) && Hall->Countdown)
            Goal = FString::Printf(TEXT("%s   •   %d"), Hall->Wave ? TEXT("REGROUP") : Hall->bMission ? TEXT("HOLD EACH RELAY FOR 4 SECONDS") : TEXT("SURVIVE FIVE SWARMS"), Hall->Countdown);
        else if (Hall->bArena) Goal = Hall->Countdown ? FString::Printf(TEXT("%s   •   %d"), AFBHall::IsTown(GetWorld()) ? TEXT("ASHGATE FFA") : TEXT("CINDER YARD"), Hall->Countdown) : TEXT("FREE FOR ALL   •   FIRST TO 8 TAGS");
        else if (Hall->IsRivet()) Goal = FString::Printf(TEXT("RIVET   /   %s  vs  %s   /   FIRST TO 3"),
            FBRivet::Name(Hall->RivetSeats[0]), FBRivet::Name(Hall->RivetSeats[1]));
        else if (Hall->bDuel) Goal = Hall->Countdown ? FString::Printf(TEXT("DUEL STARTS IN %d"), Hall->Countdown) : FString::Printf(TEXT("FIRST TO %d TAGS"), Hall->TagGoal());
        else if (Hall->Countdown > 0) Goal = FString::Printf(TEXT("%s   •   %d"), Rush ? TEXT("First to beat 10") : Hall->bGiants ? (Hall->Wave ? TEXT("Giant felled! Prepare for the next") : TEXT("Defeat the Giants and all 3 Bosses")) : Hall->Wave ? TEXT("Wave clear! Regroup") : TEXT("Defend the town for 3 waves"), Hall->Countdown);
        else if (Rush) Goal = FString::Printf(TEXT("FIRST TO %d   •   BEAT THE CREWS"), AFBHall::Goal);
        else Goal = FString::Printf(TEXT("WAVE  %d / %d   •   %d LEFT"), Hall->Wave, AFBHall::Waves, Hall->Left);
        if (!Rush && !Hall->bDuel && !Hall->Defense() && !Hall->bWaiting && Hall->Wave == 0 && Hall->Countdown)
            Txt(bPad ? TEXT("LB on a stunned enemy heals your team") : TEXT("F on a stunned enemy heals your team"), 15.f, FBUI::Aether, Cx, Y + 48 * S, 1);
        const float MaxTopW = FMath::Max(260.f * S, W - (Hall->Together.Versus() ? 610.f : 490.f) * S);
        const float RawGoalW = Measure(Goal, 15.f, true, true).X;
        const float GoalFont = RawGoalW + 58.f * S > MaxTopW ? 15.f * (MaxTopW - 58.f * S) / FMath::Max(1.f, RawGoalW) : 15.f;
        const float Pw = FMath::Min(MaxTopW, Hall->bFinale && Hall->Winner < 0 ? FMath::Max(424 * S, RawGoalW + 58 * S) : RawGoalW + 58 * S);
        Plaque(Cx - Pw * 0.5f, Y, Pw, 38 * S, Accent, 0.88f, true);
        Txt(Goal, GoalFont, FBUI::Cream, Cx, Y + (19.f - GoalFont * 0.6f) * S, 1, true, true, true);
        if (Hall->Winner >= 0)
        {
            // Quiet-after-loud warm post-boss epilogue beat (Talk Director / Linden Street pattern)
            if (Hall->bContract && Hall->Winner == 0 && SaidLeg < 200 && Hall->Contract().EpilogueRadio && Hall->Contract().EpilogueRadio[0])
            {
                SaidLeg = 200;
                const FString Epi(Hall->Contract().EpilogueRadio);
                const FName EpiCue(*FString::Printf(TEXT("radio_%s_epilogue"), Hall->Contract().Id));
                Say(Epi, 6.2f, SpeakerTone(Epi), EpiCue);
                UE_LOG(LogFirebird, Display, TEXT("FB_RADIO %s"), *Epi);
            }
            const auto& Match = Hall->Together;
            const FString Result = Hall->IsRivet() && Hall->Winner >= 1 && Hall->Winner <= 2 && Hall->RivetSeats[Hall->Winner-1] >= 0 ?
                FString::Printf(TEXT("%s WINS"), FBRivet::Name(Hall->RivetSeats[Hall->Winner-1])) :
                Hall->Defense() ? (Match.Core ? TEXT("CORE SAVED") : TEXT("CORE LOST")) :
                Match.Room == EFBGame::Party ? (Hall->Winner ? FString::Printf(TEXT("P%d WINS NIX GAMES"),Hall->Winner) : FString(TEXT("SHARED VICTORY"))) :
                Match.Game == EFBGame::Flags ? (!Match.Winners ? TEXT("DRAW") : Match.Winners == Match.Sun ? TEXT("SUN WINS") : TEXT("MOON WINS")) :
                Match.Game == EFBGame::Hide ? (Match.Caught == Match.Members ? TEXT("SEEKER WINS") : TEXT("HIDERS WIN")) :
                Match.Game == EFBGame::Infection ? (Match.Caught == Match.Members ? TEXT("INFECTED WIN") : TEXT("RUNNERS WIN")) :
                Hall->RivalSkill ? (Hall->Winner == 1 ? TEXT("YOU WIN") : TEXT("RIVAL WINS")) :
                Hall->bHorde ? (Hall->Winner == 5 ? TEXT("OVERRUN") : TEXT("SURVIVED")) :
                Hall->bContract ? FString(Hall->Contract().VictoryTitle) :
                Hall->bGiants ? TEXT("GIANTS VANQUISHED") :
                Hall->bMission ? TEXT("FURNACE ONLINE") : Hall->Winner == 0 ? (AFBHall::IsTown(GetWorld()) ? TEXT("TOWN SAVED") : TEXT("HALL RESTORED")) : FString::Printf(TEXT("P%d WINS"), Hall->Winner);
            const bool bChronicle = Hall->bContract && Hall->Contract().ChronicleHeadline && Hall->Contract().ChronicleHeadline[0];
            const float BandTop = Cy - (bChronicle ? 92.f : 78.f) * S;
            const float BandH = (bChronicle ? 182.f : 156.f) * S;
            FBGradient(Canvas, 0, BandTop, W, BandH, FBUI::A(FBUI::IronDeep, 0.88f), FBUI::A(FBUI::Soot, 0.84f), true);
            DrawRect(FBUI::A(FBUI::Gold, 0.92f), 0, BandTop, W, 2 * S);
            DrawRect(FBUI::A(FBUI::BrassDark, 0.9f), 0, BandTop + 4 * S, W, 1 * S);
            DrawRect(FBUI::A(FBUI::BrassDark, 0.9f), 0, BandTop + BandH - 4 * S, W, 1 * S);
            DrawRect(FBUI::A(FBUI::Gold, 0.92f), 0, BandTop + BandH - 2 * S, W, 2 * S);
            Txt(Result, 50.f, FBUI::Gold, Cx, BandTop + 16 * S, 1, true, true, true);
            FiligreeRule(Cx, BandTop + 82 * S, 220.f * S, FBUI::Brass, 0.95f);
            if (bChronicle)
            {
                const FString News(Hall->Contract().ChronicleHeadline);
                const float NewsSz = 14.5f * FMath::Min(1.f, (W - 96.f * S) / FMath::Max(1.f, Measure(News, 14.5f, false).X));
                Txt(News, NewsSz, FBUI::Cream, Cx, BandTop + 96 * S, 1, false);
                if (Hall->Contract().LedgerClue && Hall->Contract().LedgerClue[0])
                {
                    const FString Clue(Hall->Contract().LedgerClue);
                    const float ClueSz = 13.f * FMath::Min(1.f, (W - 96.f * S) / FMath::Max(1.f, Measure(Clue, 13.f, true, true).X));
                    Txt(Clue, ClueSz, FBUI::Ember, Cx, BandTop + 124 * S, 1, true, true, true);
                }
                if (Hall->ReleasedBy)
                    Txt(FString::Printf(TEXT("P%d FREED THE GIANT BOSS"), Hall->ReleasedBy), 13.f, FBUI::Parchment, Cx, BandTop + 150 * S, 1, true, true, true);
            }
            else if (Hall->ReleasedBy) Txt(FString::Printf(TEXT("P%d FREED THE GIANT BOSS"), Hall->ReleasedBy), 16.f, FBUI::Cream, Cx, Cy + 24 * S, 1, true, true, true);
            else Spaced(AFBHall::IsTown(GetWorld()) ? TEXT("ASHGATE") : Hall->bArena ? TEXT("CINDER YARD") : Hall->bHorde || Hall->bMission || Hall->Defense() ? TEXT("THE FURNACE") : TEXT("ASHGATE"), 13.f, FBUI::Parchment, Cx - 52 * S, Cy + 24 * S, 5 * S, true);

            // Post-match Honors Plaque ("Who Did What") + 1-key Instant Rematch / Day-Night Flip
            TArray<FString> Honors;
            if (P->WeakHits > 0) Honors.Add(FString::Printf(TEXT("SHARPEST SHOT (%d)"), P->WeakHits));
            if (P->RicochetHits > 0) Honors.Add(FString::Printf(TEXT("BRASS RICOCHET (%d)"), P->RicochetHits));
            if (P->Releases > 0) Honors.Add(FString::Printf(TEXT("LIGHT BEARER (%d)"), P->Releases));
            if (P->BellHits > 0 || P->SaluteCount > 0) Honors.Add(TEXT("BELL RINGER"));
            if (P->AirTime >= 5.f) Honors.Add(FString::Printf(TEXT("SKY WALKER (%ds)"), FMath::RoundToInt(P->AirTime)));
            if (Match.Room != EFBGame::None)
            {
                Honors.Reset();
                if (Match.Room == EFBGame::Party)
                    Honors.Add(FString::Printf(TEXT("YOUR TOTAL   %d %s   |   %s"),P->HallScore,
                        Hall->Party.Tournament() ? TEXT("POINTS") : TEXT("STARS"),*FBParty::FormatName(Hall->Party.Format)));
                else if (Hall->Defense())
                    Honors.Add(FString::Printf(TEXT("CORE   %d / 100     |     SHIELD   %d     |     WAVE   %d"), Match.Core,Match.Shield,Hall->Wave));
                else if (Match.Game == EFBGame::Flags)
                    Honors.Add(FString::Printf(TEXT("SUN   %d     |     MOON   %d"),Match.SunGoals,Match.MoonGoals));
                else
                    Honors.Add(FString::Printf(TEXT("%d CAUGHT    |    %d FREE"),int32(FMath::CountBits(uint32(Match.Caught & ~Match.Hunter))),
                        int32(FMath::CountBits(uint32(Match.Members & ~Match.Caught)))));
            }
            if (Honors.IsEmpty()) Honors.Add(FString::Printf(TEXT("DAMAGE DEALT  %d"), FMath::RoundToInt(P->DamageDealt)));
            const FString HonorLine = FString::Join(Honors, TEXT("   •   "));
            const float Hw = FMath::Clamp(Measure(HonorLine, 13.f, true, true).X + 64.f * S, 360.f * S, W - 80.f * S);
            // the duel rule test adds a third line below the prompt
            const bool bRulesLine = Hall->bDuel && !Hall->bArena && !Hall->Together.Versus() && FFBDuelRules::Letter();
            const float HonorTop = bChronicle ? (BandTop + BandH + 14.f * S) : (Cy + 92.f * S);
            Plaque(Cx - Hw * 0.5f, HonorTop, Hw, (bRulesLine ? 84.f : 64.f) * S, FBUI::Brass, 0.90f, true);
            Txt(HonorLine, 13.f, FBUI::Gold, Cx, HonorTop + 12.f * S, 1, true, true, true);
            const bool bHasPair = !Hall->IsRivet() && AFirebirdCharacter::DayNightPairMap(GetWorld()) != nullptr;
            if (Match.Room == EFBGame::Party)
            {
                const auto& Run = Hall->Party;
                const int32 Mine = Match.Bit(P->PlayerIndex) ? Run.VoteOf(P->PlayerIndex) : 0;
                const float Gap = FMath::Min(W*.30f,255*S);
                for (int32 B=1; B<=3; ++B)
                {
                    const float X = Cx + Gap*(B-2), Top = Cy+172*S;
                    const FLinearColor Tint = B == Mine ? FBUI::Gold : FBUI::Parchment;
                    Plaque(X-Gap*.48f,Top,Gap*.96f,72*S,Tint,.93f,B==Mine);
                    Txt(FString::Printf(TEXT("%d   %s"),B,B==1 ? TEXT("Replay") : *FBParty::FormatName(Run.Option(B))),
                        16.f,Tint,X,Top+9*S,1,true,true,true);
                    FString Voters;
                    for (int32 SeatIndex=0; SeatIndex<4; ++SeatIndex)
                    {
                        if (Run.VoteOf(SeatIndex) != B) continue;
                        if (!Voters.IsEmpty()) Voters += TEXT("  ");
                        Voters += SeatIndex == P->PlayerIndex ? FString(TEXT("YOU")) : FString::Printf(TEXT("P%d"),SeatIndex+1);
                    }
                    Txt(Voters.IsEmpty() ? FString(TEXT("0 VOTES")) : Voters,13.f,Tint,X,Top+40*S,1,true,true,true);
                }
            }
            const FString Prompt = Hall->bDeckDuel ? TEXT("STAY ON DECK   /   FREE PATROL RESUMES AUTOMATICALLY") : Match.Room == EFBGame::Party ?
                (bPad ? TEXT("VOTE NEXT   /   D-PAD LEFT, DOWN OR RIGHT") : TEXT("VOTE NEXT   /   PRESS 1, 2 OR 3")) :
                Hall->Together.Room != EFBGame::None ? TEXT("STAY TO PLAY AGAIN") : bHasPair
                ? (bPad ? TEXT("A: INSTANT REMATCH   •   Y: FLIP DAY / NIGHT   •   START: MENU") : TEXT("R: INSTANT REMATCH   •   N: FLIP DAY / NIGHT   •   ESC: MENU"))
                : (bPad ? TEXT("A: INSTANT REMATCH   •   START: MENU") : TEXT("R: INSTANT REMATCH   •   ESC: MENU"));
            Txt(Prompt, 12.f, FBUI::Parchment, Cx, HonorTop + 38.f * S, 1, false);
            // Family rule test: blind letters only, so nobody knows which set is which.
            if (Hall->bDuel && !Hall->bDeckDuel && !Hall->bArena && !Hall->Together.Versus())
                if (const TCHAR Letter = FFBDuelRules::Letter())
                    Txt(FString::Printf(TEXT("RULES %c   •   %s: TRY THE OTHER RULES"), Letter, bPad ? TEXT("D-PAD RIGHT") : TEXT("V")),
                        12.f, FBUI::Gold, Cx, HonorTop + 58.f * S, 1, false);
        }
    }
    const bool bWave = R && R->Wave > 0 && !R->bArenaClear;
    {
        const float Rx = W - M;
        float Ty = 22.f * S;
        if (bWave)
        {
            const FString Left = FString::FromInt(R->HollowsLeft);
            Txt(FString::Printf(TEXT("WAVE %d OF %d"), R->Wave, R->WaveCount), 13.f, FBUI::BrassBright, Rx, Ty, 2, true, true, true);
            Txt(Left, 38.f, FBUI::Cream, Rx, Ty + 16.f * S, 2);
            Txt(R->HollowsLeft == 1 ? TEXT("ENEMY LEFT") : TEXT("ENEMIES LEFT"), 12.f, FBUI::Brass, Rx - Measure(Left, 38.f).X - 10.f * S, Ty + 42.f * S, 2, true, true, true);
            FadeRight(FBUI::Brass, Rx - 150.f * S, Ty + 68.f * S, 150.f * S, 1.5f * S, 0.f, 0.9f);
            Diamond(Rx - 2.f * S, Ty + 68.7f * S, 3.f * S, FBUI::Gold);
            Ty += 78.f * S;
        }
        if (!Hall && Players > 1)
            Txt(FString::Printf(TEXT("YOU ARE P%d  •  %d PLAYERS"), P->PlayerIndex + 1, Players), 13.f, AFirebirdCharacter::PlayerColor(P->PlayerIndex), Rx, Ty, 2);
    }

    // Keep the victory and the way home visible until the player leaves the arena.
    const bool bArenaClear = R && R->bArenaClear;
    if (BigT > 0.f || bArenaClear)
    {
        const float A = bArenaClear ? 1.f : FMath::Min(1.f, BigT);
        FString Head = BigText, Sub;
        BigText.Split(TEXT("  "), &Head, &Sub);
        FBGradient(Canvas, 0, Cy - 110 * S, W, 174 * S, FBUI::A(FBUI::IronDeep, 0.80f * A), FBUI::A(FBUI::Soot, 0.74f * A), true);
        DrawRect(FBUI::A(FBUI::Gold, A), 0, Cy - 110 * S, W, 2.5f * S);
        DrawRect(FBUI::A(FBUI::Gold, A), 0, Cy + 62 * S, W, 2.5f * S);
        Txt(Head.IsEmpty() ? BigText : Head, 54.f, FBUI::A(FBUI::Gold, A), Cx, Cy - 96 * S, 1, true, true, true);
        FiligreeRule(Cx, Cy - 24 * S, 200.f * S, FBUI::Brass, A);
        if (!Sub.IsEmpty()) Txt(FString::Printf(TEXT("TIME  %s"), *Sub), 22.f, FBUI::A(FBUI::Cream, A), Cx, Cy - 10 * S, 1);
        const bool bUsingPad = PadSes && PadSes->bUsingPad;
        Txt(bUsingPad ? TEXT("Press START for the menu") : TEXT("Press Esc for the menu"),
            18.f, FBUI::A(FBUI::Parchment, A), Cx, Cy + 26 * S, 1, false);
    }

    // Co-op world ping markers (3D-projected engraved brass diamonds + distance)
    APlayerController* PingPC = GetOwningPlayerController();
    for (int32 i = WorldPings.Num() - 1; i >= 0; --i)
    {
        WorldPings[i].T -= Dt;
        if (WorldPings[i].T <= 0.f) { WorldPings.RemoveAt(i); continue; }
        const FWorldPing& Wp = WorldPings[i];
        FVector2D ScPos;
        if (!PingPC || !PingPC->ProjectWorldLocationToScreen(Wp.At, ScPos, true)) continue;
        if (ScPos.X < 24.f || ScPos.X > W - 24.f || ScPos.Y < 24.f || ScPos.Y > H - 24.f) continue;
        const float Pa = FMath::Min(1.f, Wp.T * 1.6f);
        const FLinearColor Col = Wp.bDanger ? FB::Crimson : FBUI::Gold;
        const float Pulse = 1.f + 0.16f * FMath::Sin(Wp.T * 8.f);
        const int32 DistM = FMath::Max(1, FMath::RoundToInt(FVector::Dist(P->GetActorLocation(), Wp.At) / 100.f));
        const FString Tag = FString::Printf(TEXT("P%d  %s  %dm"), Wp.BySeat + 1, *Wp.Label, DistM);
        const float Margin = Measure(Tag, 11.5f, true, true).X * .5f + 12.f * S;
        ScPos.X = FMath::Clamp(double(ScPos.X), double(Margin), double(W - Margin));
        // Keep the tagged target visible through irons, below the radio and
        // above the sights. Never put a solid diamond on a head or a joint.
        if (FMath::Abs(ScPos.X - Cx) < Margin + 36.f * S && FMath::Abs(ScPos.Y - Cy) < 92.f * S)
            ScPos.Y = Cy - 66.f * S;
        const float Top = (BannerT > 0.f ? 160.f : 104.f) * S;
        ScPos.Y = FMath::Clamp(double(ScPos.Y), double(Top), double(H - 125.f * S));
        // Newest ping wins its position. Stack older ones above or below
        // it without drifting horizontally away from the target.
        auto Free = [&](double Y) {
            if (Y < Top || Y > H - 125.f * S) return false;
            const FBox2D Bounds({ScPos.X - Margin, Y - 29 * S}, {ScPos.X + Margin, Y + 13 * S});
            if (Bounds.Intersect(FBox2D({Cx - 36 * S, Cy - 46 * S}, {Cx + 36 * S, Cy + 58 * S}))) return false;
            for (const auto& Existing : MarkerBounds) if (Bounds.Intersect(Existing)) return false;
            MarkerBounds.Add(Bounds);
            ScPos.Y = Y;
            return true;
        };
        if (!Free(ScPos.Y))
        {
            bool Placed = false;
            for (int Row = 1; Row <= 6 && !Placed; ++Row)
                Placed = Free(ScPos.Y - Row * 48 * S) || Free(ScPos.Y + Row * 48 * S);
            if (!Placed) continue;
        }
        Diamond(ScPos.X, ScPos.Y, 9.5f * S * Pulse, FBUI::A(FBUI::IronDeep, 0.85f * Pa));
        Diamond(ScPos.X, ScPos.Y, 6.5f * S * Pulse, FBUI::A(Col, Pa));
        const float TagW = Measure(Tag, 11.5f, true, true).X + 18.f * S;
        Plaque(ScPos.X - TagW * 0.5f, ScPos.Y - 30.f * S, TagW, 20.f * S, Col, 0.82f * Pa, false);
        Txt(Tag, 11.5f, FBUI::A(Col, Pa), ScPos.X, ScPos.Y - 27.f * S, 1, true, true, true);
    }

    // Clara / Vane / Reckoner / Riley / Odo / Elder Lin field-radio dispatch: framed brass telegraph plate + speaker medallion
    if (BannerT > 0.f && !Banner.IsEmpty())
    {
        const float A = FMath::Min(1.f, BannerT * 2.f);
        FString Who, Line = Banner;
        if (Banner.Split(TEXT(": "), &Who, &Line) && Who.Len() > 18) { Who.Reset(); Line = Banner; }
        const float MedSize = Who.IsEmpty() ? 0.f : 34.f * S;
        const float MedPad = Who.IsEmpty() ? 0.f : MedSize + 12.f * S;
        const float Tag = Who.IsEmpty() ? 0.f : Measure(Who, 14.f, true, true).X + 26 * S;
        const float Lw = Measure(Line, 16.5f, false).X;
        const float Pw = FMath::Min(W - 40 * S, MedPad + Tag + Lw + 54 * S), Px = Cx - Pw * 0.5f, Py = (Hall ? 76 : 18) * S;
        Plaque(Px, Py, Pw, 50 * S, BannerColor, 0.90f * A, true);
        if (!Who.IsEmpty())
        {
            DrawSpeakerMedallion(Who, Px + 14 * S, Py + 8 * S, MedSize, BannerColor, A);
            Txt(Who, 14.f, FBUI::A(BannerColor, A), Px + 18 * S + MedPad, Py + 16 * S, 0, true, true, true);
            DrawRect(FBUI::A(FBUI::BrassDark, 0.8f * A), Px + 14 * S + MedPad + Tag - 10 * S, Py + 12 * S, 1.5f * S, 26 * S);
        }
        const float Font = 16.5f * FMath::Min(1.f, (Pw - MedPad - Tag - 44 * S) / FMath::Max(1.f, Lw));
        Txt(Line, Font, FBUI::A(FBUI::Cream, A), Px + 18 * S + MedPad + Tag, Py + (23.f - Font * .5f) * S, 0, false);
    }

    // Live Underworld Map Drama: 3D convoy markers over bridges, timed mid-battle Syndicate Offers, & [U] Ledger
    DrawUnderworld(P, bPad, Dt);

    // Sleek, non-intrusive bottom-center action ribbon for the opening seconds (never blocks the world!)
    // Full categorized controls live cleanly in ESC -> Controls.
    bool bFight = Hall || bWave;
    if (PlayT < 14.f)
        for (TActorIterator<AHollow> It(GetWorld()); It && !bFight; ++It)
            bFight = FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) < 2600.f;
    CtlFade = FMath::FInterpTo(CtlFade, (PlayT < 14.f && !bFight) ? 1.f : 0.f, Dt, 4.f);
    const float CtlA = CtlFade;
    if (CtlA > 0.02f)
    {
        struct FHint { const TCHAR* Cap; const TCHAR* Label; };
        const UFirebirdSession* Sess = UFirebirdSession::Get(this);
        const bool bPadCtl = Sess && Sess->bUsingPad;
        static const FHint KbHints[] = {
            { TEXT("SHIFT"), TEXT("Dash") },
            { TEXT("CTRL"), TEXT("Slide") },
            { TEXT("F"), TEXT("Finish") },
            { TEXT("U"), TEXT("Underworld") },
            { TEXT("H"), TEXT("Day / Night") },
            { TEXT("ESC"), TEXT("Controls") },
        };
        static const FHint PadHints[] = {
            { TEXT("RB"), TEXT("Dash") },
            { TEXT("B"), TEXT("Slide") },
            { TEXT("LB"), TEXT("Finish") },
            { TEXT("START"), TEXT("Controls") },
        };
        const FHint* Hints = bPadCtl ? PadHints : KbHints;
        const int32 N = bPadCtl ? UE_ARRAY_COUNT(PadHints) : UE_ARRAY_COUNT(KbHints);
        const float Gap = 18.f * S;
        float TotalW = 24.f * S;
        for (int32 i = 0; i < N; ++i)
        {
            const float CapW = FMath::Max(24.f * S, Measure(Hints[i].Cap, 11.5f, true, false).X + 14.f * S);
            const float LabW = Measure(Hints[i].Label, 13.f, false).X;
            TotalW += CapW + 7.f * S + LabW + (i + 1 < N ? Gap : 0.f);
        }
        const float CtlBarH = 36.f * S;
        const float CtlBarX = Cx - TotalW * 0.5f;
        const float CtlBarY = H - M - CtlBarH;
        Plaque(CtlBarX, CtlBarY, TotalW, CtlBarH, FBUI::Brass, 0.78f * CtlA, false);
        float Rx = CtlBarX + 12.f * S;
        const float KeyY = CtlBarY + (CtlBarH - 22.f * S) * 0.5f;
        for (int32 i = 0; i < N; ++i)
        {
            Key(Hints[i].Cap, Rx, KeyY, CtlA);
            const float CapW = FMath::Max(24.f * S, Measure(Hints[i].Cap, 11.5f, true, false).X + 14.f * S);
            Rx += CapW + 7.f * S;
            Txt(Hints[i].Label, 13.f, FBUI::A(FBUI::Cream, 0.92f * CtlA), Rx, KeyY + 2.5f * S, 0, false);
            Rx += Measure(Hints[i].Label, 13.f, false).X;
            if (i + 1 < N)
            {
                Diamond(Rx + Gap * 0.5f, CtlBarY + CtlBarH * 0.5f, 2.2f * S, FBUI::A(FBUI::Brass, 0.7f * CtlA));
                Rx += Gap;
            }
        }
    }
}

void AFirebirdHUD::DrawUnderworld(AFirebirdCharacter* P, bool bPad, float Dt)
{
    if (!Canvas || !P || !GetWorld()) return;
    const float W = Canvas->ClipX, H = Canvas->ClipY, S = Sc;
    const float Cx = W * 0.5f, Cy = H * 0.5f, M = 30.f * S;
    const AFBUnderworldDirector* Dir = AFBUnderworldDirector::Get(GetWorld());

    // 1) Live 3D World Convoy Plates (Smuggler Caravans & Cartel Convoys rolling across bridges)
    for (TActorIterator<AFBSmugglerConvoy> It(GetWorld()); It; ++It)
    {
        const AFBSmugglerConvoy* C = *It;
        if (!C || !C->IsActiveConvoy()) continue;
        const FVector WorldPos = C->GetActorLocation() + FVector(0.f, 0.f, 278.f);
        const FVector Delta = C->GetActorLocation() - P->GetActorLocation();
        const int32 DistM = FMath::Max(1, FMath::RoundToInt(Delta.Size2D() / 100.f));
        const FVector Proj = Project(WorldPos);
        const bool bInFront = Proj.Z > 0.f;
        const bool bRightSide = FVector::DotProduct(Delta, FRotationMatrix(P->GetControlRotation()).GetScaledAxis(EAxis::Y)) > 0.f;
        const FLinearColor Accent = C->bTruce ? FBUI::Gold : C->bMarshalBounty ? FBUI::Ember : FMath::Lerp(C->BannerColor, FBUI::Gold, 0.42f);

        const TCHAR* KindTxt = (C->ConvoyKind == EFBConvoyKind::CartelConvoy) ? TEXT("CARTEL CONVOY") : TEXT("SMUGGLER CARAVAN");
        const TCHAR* StateTag = C->bTruce ? TEXT("TRUCE") : C->bMarshalBounty ? TEXT("2x BOUNTY") : KindTxt;
        const FString TopLine = FString::Printf(TEXT("%s  •  %s"), *C->FactionName.ToUpper(), StateTag);
        const FString SubLine = FString::Printf(TEXT("%s  •  %s  •  %dm"), *C->RouteName, *C->CargoLabel, DistM);

        if (bInFront && Proj.X > 90.f * S && Proj.X < W - 90.f * S && Proj.Y > 95.f * S && Proj.Y < H - 150.f * S)
        {
            const float Pw = FMath::Clamp(FMath::Max(Measure(TopLine, 11.5f, true, true).X, Measure(SubLine, 10.5f, false).X) + 32.f * S, 212.f * S, 340.f * S);
            const float Ph = 48.f * S;
            float Px = FMath::Clamp(float(Proj.X) - Pw * 0.5f, 36.f * S, W - Pw - 36.f * S);
            float Py = FMath::Clamp(float(Proj.Y) - Ph, 86.f * S, H - 175.f * S);
            // Keep center crosshair completely clear when aiming straight at the convoy
            if (FMath::Abs(Px + Pw * 0.5f - Cx) < Pw * 0.52f && FMath::Abs(Py + Ph * 0.5f - Cy) < 62.f * S)
                Py = FMath::Max(86.f * S, Cy - 96.f * S - Ph);

            Plaque(Px, Py, Pw, Ph, Accent, 0.86f, false);
            Txt(TopLine, 11.5f, Accent, Px + Pw * 0.5f, Py + 5.f * S, 1, true, true, true);
            Txt(SubLine, 10.5f, FBUI::Cream, Px + Pw * 0.5f, Py + 20.f * S, 1, false);
            BrassBar(Px + 12.f * S, Py + 36.f * S, Pw - 24.f * S, 6.f * S, C->HealthFraction(), 0.f, C->bTruce ? FBUI::Gold : FBUI::Ember, 0.96f, 4);
        }
        else
        {
            // Clean off-screen directional edge wire so players spot bridge convoys without opening any menu!
            const FString EdgeTag = FString::Printf(TEXT("%s%s  •  %s  %dm%s"),
                bRightSide ? TEXT("") : TEXT("<< "),
                StateTag, *C->RouteName, DistM,
                bRightSide ? TEXT(" >>") : TEXT(""));
            const float Ew = Measure(EdgeTag, 12.f, true, true).X + 28.f * S;
            const float Ex = bRightSide ? (W - M - Ew) : M;
            const float Ey = 132.f * S;
            Plaque(Ex, Ey, Ew, 34.f * S, Accent, 0.84f, false);
            Txt(EdgeTag, 12.f, Accent, Ex + Ew * 0.5f, Ey + 5.f * S, 1, true, true, true);
            BrassBar(Ex + 10.f * S, Ey + 23.f * S, Ew - 20.f * S, 4.5f * S, C->HealthFraction(), 0.f, C->bTruce ? FBUI::Gold : FBUI::Ember, 0.92f, 2);
        }
    }

    // 2) Timed Live Syndicate Offer Card (slides in mid-battle on the right side — zero pause, zero menu!)
    const bool bHasOffer = Dir && Dir->IsOfferActive();
    OfferEase = FMath::FInterpTo(OfferEase, bHasOffer ? 1.f : 0.f, Dt, 8.f);
    if (OfferEase > 0.02f && Dir && Dir->ActiveOffer.bActive)
    {
        const FFBSyndicateOffer& O = Dir->ActiveOffer;
        const float Pw = 412.f * S, Ph = 204.f * S;
        const float SlideOff = (1.f - OfferEase) * (Pw + 40.f * S);
        const float Px = W - M - Pw + SlideOff;
        const float Py = H * 0.25f;
        const float Alpha = OfferEase;
        const float Frac = O.Duration > 0.f ? FMath::Clamp(O.TimeLeft / O.Duration, 0.f, 1.f) : 0.f;

        Plaque(Px, Py, Pw, Ph, O.Accent, 0.92f * Alpha, true);
        // Header row: broker badge + live countdown seconds
        Spaced(TEXT("SYNDICATE WIRE"), 10.f, FBUI::A(O.Accent, 0.92f * Alpha), Px + 16.f * S, Py + 11.f * S, 2.2f * S, true);
        Txt(FString::Printf(TEXT("%ds"), FMath::CeilToInt(O.TimeLeft)), 13.f, FBUI::A(O.TimeLeft <= 5.f ? FBUI::Blood : FBUI::Gold, Alpha), Px + Pw - 16.f * S, Py + 9.f * S, 2, true, true, true);
        Txt(O.BrokerName.ToUpper(), 13.f, FBUI::A(FBUI::BrassBright, Alpha), Px + 16.f * S, Py + 27.f * S, 0, true, true, true);
        Txt(O.Title, 15.f, FBUI::A(FBUI::Cream, Alpha), Px + 16.f * S, Py + 45.f * S, 0, true, true, true);
        FiligreeRule(Px + Pw * 0.5f, Py + 69.f * S, Pw * 0.42f, FBUI::Brass, 0.85f * Alpha);

        // Two-line pitch wrap
        FString Line1 = O.Pitch, Line2;
        if (Measure(O.Pitch, 12.5f, false).X > Pw - 32.f * S)
        {
            const int32 SplitAt = O.Pitch.Find(TEXT(" "), ESearchCase::IgnoreCase, ESearchDir::FromEnd, O.Pitch.Len() / 2 + 6);
            if (SplitAt > 8 && SplitAt < O.Pitch.Len() - 4)
            {
                Line1 = O.Pitch.Left(SplitAt);
                Line2 = O.Pitch.Mid(SplitAt + 1);
            }
        }
        Txt(Line1, 12.5f, FBUI::A(FBUI::Parchment, 0.96f * Alpha), Px + 16.f * S, Py + 76.f * S, 0, false);
        if (!Line2.IsEmpty())
            Txt(Line2, 12.5f, FBUI::A(FBUI::Parchment, 0.96f * Alpha), Px + 16.f * S, Py + 93.f * S, 0, false);

        // [Y] ACCEPT / [N] DEFY brass keycap rows
        const FString AccKey = bPad ? TEXT("D-DN") : TEXT("Y");
        const FString DecKey = bPad ? TEXT("D-LT") : TEXT("N");
        const float Row1Y = Py + 118.f * S;
        const float Row2Y = Py + 148.f * S;
        Key(AccKey, Px + 16.f * S, Row1Y, Alpha);
        const float AccW = FMath::Max(24.f * S, Measure(AccKey, 11.5f, true, false).X + 14.f * S);
        Txt(TEXT("ACCEPT"), 11.5f, FBUI::A(FBUI::Gold, Alpha), Px + 24.f * S + AccW, Row1Y + 2.5f * S, 0, true, true, true);
        Txt(O.AcceptTag, 11.f, FBUI::A(FBUI::Cream, 0.94f * Alpha), Px + Pw - 14.f * S, Row1Y + 3.f * S, 2, false);

        Key(DecKey, Px + 16.f * S, Row2Y, Alpha);
        const float DecW = FMath::Max(24.f * S, Measure(DecKey, 11.5f, true, false).X + 14.f * S);
        Txt(TEXT("DEFY"), 11.5f, FBUI::A(FBUI::Ember, Alpha), Px + 24.f * S + DecW, Row2Y + 2.5f * S, 0, true, true, true);
        Txt(O.DeclineTag, 11.f, FBUI::A(FBUI::Muted, 0.96f * Alpha), Px + Pw - 14.f * S, Row2Y + 3.f * S, 2, false);

        // Draining brass countdown gauge along the bottom
        BrassBar(Px + 16.f * S, Py + Ph - 18.f * S, Pw - 32.f * S, 7.f * S, Frac, 0.f, O.TimeLeft <= 5.f ? FBUI::Blood : O.Accent, Alpha, 4);
    }

    // 3) Clean [U] Underworld Ledger Overlay (glanceable on left without pausing or hiding crosshair)
    LedgerEase = FMath::FInterpTo(LedgerEase, bShowUnderworldPanel ? 1.f : 0.f, Dt, 9.f);
    if (LedgerEase > 0.02f)
    {
        const FFBWorldDramaState& Drama = FBWorldDrama::State();
        const float Lw = 420.f * S, Lh = 378.f * S;
        const float SlideX = M - (1.f - LedgerEase) * (Lw + 36.f * S);
        const float Ly = 176.f * S;
        const float Alpha = LedgerEase;

        Plaque(SlideX, Ly, Lw, Lh, FBUI::Brass, 0.92f * Alpha, true);
        Spaced(TEXT("UNDERWORLD LEDGER"), 11.5f, FBUI::A(FBUI::Gold, Alpha), SlideX + 16.f * S, Ly + 12.f * S, 2.2f * S, true);
        Txt(bPad ? TEXT("VIEW: CLOSE") : TEXT("[U] CLOSE"), 10.5f, FBUI::A(FBUI::Muted, Alpha), SlideX + Lw - 16.f * S, Ly + 12.f * S, 2, true, true, true);
        FiligreeRule(SlideX + Lw * 0.5f, Ly + 36.f * S, Lw * 0.43f, FBUI::Brass, 0.82f * Alpha);

        // Live World Meters (Grudge, Watch, Gold Flow, Ant-Kin)
        float CyRow = Ly + 44.f * S;
        auto MeterRow = [&](const TCHAR* Name, const FString& ValStr, float Fill, const FLinearColor& Col)
        {
            Txt(Name, 11.f, FBUI::A(FBUI::Parchment, Alpha), SlideX + 16.f * S, CyRow, 0, true, true, true);
            Txt(ValStr, 11.f, FBUI::A(Col, Alpha), SlideX + Lw - 16.f * S, CyRow, 2, true, true, true);
            BrassBar(SlideX + 16.f * S, CyRow + 16.f * S, Lw - 32.f * S, 6.f * S, Fill, 0.f, Col, 0.92f * Alpha, 4);
            CyRow += 29.f * S;
        };
        MeterRow(TEXT("SYNDICATE GRUDGE"), FString::Printf(TEXT("%d%%  (%s)"), Drama.SyndicateGrudge, Drama.bTurfWarActive ? TEXT("TURF WAR") : TEXT("SIMMERING")), Drama.SyndicateGrudge / 100.f, Drama.SyndicateGrudge >= 45 ? FBUI::Blood : FBUI::Ember);
        MeterRow(TEXT("ASHGATE WATCH TRUST"), FString::Printf(TEXT("%+d"), Drama.WatchTrust), (Drama.WatchTrust + 100.f) / 200.f, FBUI::Aether);
        MeterRow(TEXT("HARBOR GOLD FLOW"), FString::Printf(TEXT("%d%%  •  CONVOYS SMASHED: %d"), Drama.GoldFlow, Drama.ConvoysIntercepted), Drama.GoldFlow / 100.f, FBUI::Gold);

        // Active Map Convoy block
        CyRow += 4.f * S;
        Spaced(TEXT("LIVE ON BRIDGES"), 10.f, FBUI::A(FBUI::BrassBright, Alpha), SlideX + 16.f * S, CyRow, 2.f * S, true);
        CyRow += 18.f * S;
        const AFBSmugglerConvoy* LiveC = Dir ? Dir->GetActiveConvoy() : nullptr;
        if (LiveC && LiveC->IsActiveConvoy())
        {
            const FString CLine = FString::Printf(TEXT("%s  •  %s  (%d%% HP)"), *LiveC->FactionName.ToUpper(), *LiveC->RouteName, FMath::RoundToInt(LiveC->HealthFraction() * 100.f));
            Txt(CLine, 11.5f, FBUI::A(LiveC->bTruce ? FBUI::Gold : FBUI::Ember, Alpha), SlideX + 16.f * S, CyRow, 0, true, true, false);
        }
        else
        {
            Txt(TEXT("Roads quiet — scouts watching the canal & piers."), 11.5f, FBUI::A(FBUI::Muted, Alpha), SlideX + 16.f * S, CyRow, 0, false);
        }
        CyRow += 24.f * S;

        // Top Pairwise Faction Rivalries & Deals from ashgate-factions.json
        Spaced(TEXT("GRUDGE WEB & DEALS"), 10.f, FBUI::A(FBUI::BrassBright, Alpha), SlideX + 16.f * S, CyRow, 2.f * S, true);
        CyRow += 18.f * S;
        const int32 ShowT = FMath::Min(4, Drama.Tensions.Num());
        for (int32 i = 0; i < ShowT; ++i)
        {
            const FFBFactionTension& T = Drama.Tensions[i];
            const FLinearColor TCol = T.Score <= -40 ? FBUI::Blood : T.Score < 0 ? FBUI::Ember : FBUI::Moss;
            Txt(FString::Printf(TEXT("%s  <->  %s"), *T.A.ToUpper(), *T.B.ToUpper()), 11.f, FBUI::A(FBUI::Cream, Alpha), SlideX + 16.f * S, CyRow, 0, true, false, false);
            Txt(FString::Printf(TEXT("%s  %+d"), *T.State.ToUpper(), T.Score), 11.f, FBUI::A(TCol, Alpha), SlideX + Lw - 16.f * S, CyRow, 2, true, false, true);
            CyRow += 18.f * S;
        }

        // Live Street Wire Feed
        CyRow += 6.f * S;
        Spaced(TEXT("STREET WIRE"), 10.f, FBUI::A(FBUI::BrassBright, Alpha), SlideX + 16.f * S, CyRow, 2.f * S, true);
        CyRow += 18.f * S;
        const int32 ShowE = FMath::Min(4, Drama.RecentEvents.Num());
        if (ShowE == 0)
        {
            Txt(TEXT("No street wire traffic yet this shift."), 11.f, FBUI::A(FBUI::Muted, Alpha), SlideX + 16.f * S, CyRow, 0, false);
        }
        else
        {
            for (int32 i = 0; i < ShowE; ++i)
            {
                FString Ev = Drama.RecentEvents[i];
                if (Ev.Len() > 54) Ev = Ev.Left(51) + TEXT("...");
                Txt(TEXT("•  ") + Ev, 10.5f, FBUI::A(i == 0 ? FBUI::Cream : FBUI::Muted, Alpha), SlideX + 16.f * S, CyRow, 0, false);
                CyRow += 16.5f * S;
            }
        }

        // Companion Right Plaque: Reckoner Conspiracy Ledger (persistent clues unlocked across all 7 contracts!)
        if (OfferEase < 0.05f)
        {
            const float Rw = 432.f * S;
            const float RSlideX = W - M - Rw + (1.f - LedgerEase) * (Rw + 36.f * S);
            const int32 TotalC = FBContracts::Count();
            int32 Solved = 0;
            for (int32 i = 0; i < TotalC; ++i)
                if (Drama.ClearedContracts.Contains(FString(FBContracts::Get(i).Id).ToLower())) ++Solved;

            Plaque(RSlideX, Ly, Rw, Lh, Solved >= TotalC ? FBUI::Gold : FBUI::Blood, 0.92f * Alpha, true);
            Spaced(TEXT("RECKONER CONSPIRACY"), 11.5f, FBUI::A(Solved >= TotalC ? FBUI::Gold : FBUI::Ember, Alpha), RSlideX + 16.f * S, Ly + 12.f * S, 2.0f * S, true);
            Txt(FString::Printf(TEXT("%d / %d CLUES"), Solved, TotalC), 11.f, FBUI::A(FBUI::Gold, Alpha), RSlideX + Rw - 16.f * S, Ly + 12.f * S, 2, true, true, true);
            FiligreeRule(RSlideX + Rw * 0.5f, Ly + 36.f * S, Rw * 0.43f, FBUI::Brass, 0.82f * Alpha);

            float Ry = Ly + 45.f * S;
            const float AvailH = FMath::Max(160.f * S, Lh - 76.f * S);
            const float RowStep = FMath::Clamp(AvailH / float(FMath::Max(1, TotalC)), 20.f * S, 41.5f * S);
            const bool bCompactRows = RowStep < 32.f * S;
            for (int32 i = 0; i < TotalC; ++i)
            {
                const FFBContractDef& C = FBContracts::Get(i);
                const bool bDone = Drama.ClearedContracts.Contains(FString(C.Id).ToLower());
                const bool bHot = (i == Drama.HotContractIndex);
                const FLinearColor DotCol = bDone ? FBUI::Gold : bHot ? FBUI::Ember : FBUI::BrassDark;
                const TCHAR* CustodyTag = bDone ? TEXT("RECOVERED") : bHot ? TEXT("TRACED") : TEXT("AT LARGE");
                const FLinearColor CustodyCol = bDone ? FBUI::Moss : bHot ? FBUI::Ember : FBUI::Blood;
                Diamond(RSlideX + 20.f * S, Ry + 6.5f * S, 3.5f * S, FBUI::A(DotCol, Alpha));
                const FString ArtLabel = (C.ArtifactName && C.ArtifactName[0])
                    ? FString::Printf(TEXT("%d. %s  •  %s"), i + 1, C.Name, C.ArtifactName)
                    : FString::Printf(TEXT("%d. %s"), i + 1, C.Name);
                Txt(ArtLabel.Len() > 42 ? ArtLabel.Left(39) + TEXT("...") : ArtLabel, bCompactRows ? 9.8f : 10.5f, FBUI::A(bDone ? FBUI::Gold : FBUI::Parchment, Alpha), RSlideX + 32.f * S, Ry, 0, true, true, true);
                Txt(CustodyTag, bCompactRows ? 9.2f : 9.8f, FBUI::A(CustodyCol, Alpha), RSlideX + Rw - 16.f * S, Ry + 1.f * S, 2, true, false, true);

                if (!bCompactRows)
                {
                    FString ClueTxt = bDone && C.LedgerClue && C.LedgerClue[0]
                        ? FString(C.LedgerClue)
                        : FString(TEXT("[ REDACTED — RUN CONTRACT TO RECOVER CLUE ]"));
                    if (ClueTxt.Len() > 62) ClueTxt = ClueTxt.Left(59) + TEXT("...");
                    Txt(ClueTxt, 10.f, FBUI::A(bDone ? FBUI::Cream : FBUI::Muted, Alpha), RSlideX + 32.f * S, Ry + 15.f * S, 0, false);
                }
                Ry += RowStep;
            }
            BrassBar(RSlideX + 16.f * S, Ly + Lh - 22.f * S, Rw - 32.f * S, 7.f * S,
                TotalC > 0 ? float(Solved) / float(TotalC) : 0.f, 0.f, Solved >= TotalC ? FBUI::Gold : FBUI::Ember, 0.94f * Alpha, FMath::Max(1, TotalC));
        }
    }
}

// ---- the menus: the title menu and the pause menu -----------------------------------------------
//
// Period 1870-1910 engraved brass & walnut presentation: the burning town stays visible on the
// right, a warm iron-soot vignette anchors the left column, an architectural brass rule frames the
// list, and the chosen row glows with burnished copper and a brass diamond clasp.

void AFirebirdHUD::Spaced(const FString& T, float Size, const FLinearColor& C, float X, float Y, float Gap, bool bDisplay)
{
    for (int32 i = 0; i < T.Len(); ++i)
    {
        const FString Ch = T.Mid(i, 1);
        if (Ch != TEXT(" ")) Txt(Ch, Size, C, X, Y, 0, true, false, bDisplay);
        X += (Ch == TEXT(" ") ? Size * Sc * 0.45f : Measure(Ch, Size, true, bDisplay).X) + Gap;
    }
}

void AFirebirdHUD::FadeRight(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1)
{
    FBGradient(Canvas, X, Y, W, H, FBUI::A(C, A0), FBUI::A(C, A1), false);
}

void AFirebirdHUD::FadeDown(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1)
{
    FBGradient(Canvas, X, Y, W, H, FBUI::A(C, A0), FBUI::A(C, A1), true);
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
        Add(TEXT("BELLFOUNDERS' ROW"), TEXT("solo_row"), TEXT("One sixgun. Shoot the Wickman's ember, then close in for the release.")).Value = TEXT("SOLO DUEL");
        Add(TEXT("FURNACE MISSION"),TEXT("furnace"),TEXT("Capture three relays and clear the Furnace with friends.")).Value = TEXT("HOST CO-OP");
        Add(TEXT("ZOMBIE SWARMS"),TEXT("horde"),TEXT("Hold out for five waves. Keep at least one player standing.")).Value = TEXT("HOST CO-OP");
        Add(TEXT("FREE FOR ALL"),TEXT("arena"),TEXT("Fight friends in Cinder Yard. First to eight tags wins.")).Value = TEXT("HOST 2-4");
        Add(TEXT("SOLO MISSION"),TEXT("solo_furnace"),TEXT("Restore power to all three relays alone."));
        Add(TEXT("SOLO ZOMBIES"),TEXT("solo_horde"),TEXT("Five swarms. One life. Use the ramps to escape."));
        Add(TEXT("JOIN A FRIEND"),TEXT("multiplayer"),TEXT("Find a friend's game or enter a private code."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Town:
        Add(TEXT("PORT CONTRACTS"), TEXT("contracts"), TEXT("6 living-port co-op & solo missions: Hostage Rescue, Bank Heist, Fire Brigade, Harbor Raiders, Ant-Kin & Twin Yards.")).Value = TEXT("6 CONTRACTS");
        Add(TEXT("CHARACTER"), TEXT("characters"), TEXT("Choose from 20 heroes: Nix, animal kin, Ashgate townsfolk, and Old-Earth archetypes.")).Value = FBHeroes::Get(S->HeroIndex).Name;
        {
            FMenuItem& Who = Add(TEXT("PLAY WITH"), TEXT("town_who"), TEXT("Switch between playing alone (with AI rivals in competitive modes) and hosting on LAN for 2-4 friends."));
            Who.Value = S->bTownFriends ? TEXT("FRIENDS (LAN)") : TEXT("ALONE");
            Who.bAdjust = true;
            FMenuItem& ModeRow = Add(TEXT("GAME MODE"), TEXT("town_mode"), TEXT("Play ANY Ashgate district as Siege Co-op, Living Port Free Patrol, 1v1 Duel, 4-Player FFA, Spark Rush, or Zombies!"));
            ModeRow.Value = UFirebirdSession::TownModeName(S->TownMode);
            ModeRow.bAdjust = true;
            FMenuItem& AiRow = Add(TEXT("AI OPPONENTS"), TEXT("town_ai"), TEXT("AI rival difficulty when playing Solo Duel, 4-Player Free For All (vs 3 AI bots), or Spark Rush on any Ashgate map."));
            AiRow.Value = UFirebirdSession::AISkillName(S->TownAISkill);
            AiRow.bAdjust = true;
        }
    {
        static const TCHAR* Rows[][4] = {
            { TEXT("MISSION: TAKE BACK THE TOWN"), TEXT("march"), TEXT("WHOLE TOWN"), TEXT("From the town gate, through the market and over the canal, into the burning palace.") },
            { TEXT("DAWN: FIRST TORCHES"), TEXT("dawn"), TEXT("THE MARKET"), TEXT("The crews slip in with the morning mist. Hold the narrow market street.") },
            { TEXT("DAY: HOLD THE SQUARE"), TEXT("day"), TEXT("THE SQUARE"), TEXT("The palace has just caught fire. Keep them out of the square.") },
            { TEXT("DUSK: THE LAST BRIDGE"), TEXT("dusk"), TEXT("THE CANAL"), TEXT("The crews are cut off on the far bank. Win the bridge before dark.") },
            { TEXT("NIGHT: UNDER THE DOME"), TEXT("fire"), TEXT("THE PALACE"), TEXT("Everything is burning. Fight up the steps and under the dome.") },
            { TEXT("THE MORNING AFTER"), TEXT("ash"), TEXT("THE RUINS"), TEXT("The fire is out. Drive the last crews from the ash and fallen stone.") },
            { TEXT("INSIDE: THE BELL ENGINE"), TEXT("vault"), TEXT("THE VAULT"), TEXT("Defend Ashgate's vaulted copper-coil dynamo hall as the city burns outside.") },
            { TEXT("GIANTS' GAUNTLET"), TEXT("giants"), TEXT("3 GIANT BOSSES"), TEXT("Face towering Giants and all three colossal bosses back-to-back. Built for co-op.") },
            { TEXT("TWIN YARDS: HANSEATIC DAY"), TEXT("twin_day"), TEXT("GUILD DAY"), TEXT("German Fachwerk guildhouses, open courtyard, stalls in south alley, cellar shut. Live True-Earth sky.") },
            { TEXT("TWIN YARDS: HANSEATIC NIGHT"), TEXT("twin_night"), TEXT("GUILD NIGHT"), TEXT("Barricade seals mid, south alley opens, vaulted cellar unbars, roof bridge up. Live True-Earth stars.") },
            { TEXT("SUBWAY: CENTRAL DAY"), TEXT("subway_day"), TEXT("UNDERWAY DAY"), TEXT("1870s Guastavino glazed-tile pneumatic subway. Parked brass train spans mid; pneumatic vents launch up.") },
            { TEXT("SUBWAY: CENTRAL NIGHT"), TEXT("subway_night"), TEXT("UNDERWAY NIGHT"), TEXT("Train pulls into west tunnel: open sunken track trench, south culvert unbars, track vents fire up.") },
            { TEXT("CANTON QUARTER: SILK DAY"), TEXT("canton_day"), TEXT("CANTON DAY"), TEXT("Chinatown S-bend Silk Lane: Jade Pavilion, Stone Moon-Gate, hanging silk banners & CQB tea stalls.") },
            { TEXT("CANTON QUARTER: LANTERN NIGHT"), TEXT("canton_night"), TEXT("CANTON NIGHT"), TEXT("Stalls clear into glowing paper-lantern alleys, breachable Moon-Gate barricade & high timber catwalk.") },
            { TEXT("HARBOR QUAY: MOORING DAY"), TEXT("harbor_day"), TEXT("HARBOR DAY"), TEXT("Boat piers, customs warehouses, moored steam barge & Brass Dirigible Spire beneath a tethered airship.") },
            { TEXT("HARBOR QUAY: FIRE NIGHT"), TEXT("harbor_night"), TEXT("HARBOR NIGHT"), TEXT("Barge departs for Ember-Dash boat-slip jumps, crane catwalks swing out & steam-hoist vents fire up.") },
            { TEXT("THE SKYLARK: AIRSHIP DUEL"), TEXT("skylark"), TEXT("THE SKYLARK"), TEXT("An airship circling high over Ashgate: crate lanes on deck, a bridge that watches it all, a hold below.") } };
        for (const auto& Row : Rows)
            Add(Row[0], *((S->bTownFriends ? FString(TEXT("host_town_")) : FString(TEXT("town_"))) + Row[1]), Row[3]).Value = Row[2];
    }
        Add(TEXT("JOIN A FRIEND"),TEXT("multiplayer"),TEXT("Find a friend's game or enter a private code."));
        Add(TEXT("BACK"),TEXT("back"),FString());
        break;
    case EFirebirdScreen::Contracts:
    {
        const FFBWorldDramaState& Drama = FBWorldDrama::State();
        Add(TEXT("CHARACTER"), TEXT("characters"), TEXT("Choose your townsfolk, Marshal, Fire Chief, or hero before heading out.")).Value = FBHeroes::Get(S->HeroIndex).Name;
        Add(TEXT("PLAY WITH"), TEXT("town_who"), TEXT("Run the contract solo, or host on LAN so friends drop right into town with you.")).Value = S->bTownFriends ? TEXT("FRIENDS") : TEXT("ALONE");
        Add(TEXT("ROLL NEXT SHIFT"), TEXT("roll_shift"), Drama.LastOutcomeNote.IsEmpty() ? Drama.Headline : Drama.LastOutcomeNote).Value = FString::Printf(TEXT("SHIFT %d"), Drama.ShiftNumber);
        for (int32 i = 0; i < FBContracts::Count(); ++i)
        {
            const FFBContractDef& C = FBContracts::Get(i);
            const FString Act = (S->bTownFriends ? FString(TEXT("host_contract_")) : FString(TEXT("contract_"))) + C.Id;
            const bool bHot = (i == Drama.HotContractIndex);
            const bool bSolved = Drama.ClearedContracts.Contains(FString(C.Id).ToLower());
            const FString Why = bHot ? (Drama.Headline + TEXT("  —  ") + C.Summary) : FString(C.Summary);
            FMenuItem& It = Add(C.Name, *Act, Why);
            It.Value = bHot
                ? (Drama.bTurfWarActive ? FString(TEXT("HOT  •  3-WAY TURF WAR")) : FString(TEXT("HOT DISPATCH")))
                : bSolved
                    ? FString::Printf(TEXT("CLUE LOGGED  •  %s"), C.Tag)
                    : FString(C.Tag);
        }
        Add(TEXT("BACK"), TEXT("back"), TEXT("Return to The Golden Town."));
        break;
    }
    case EFirebirdScreen::Characters:
    {
        for (int32 i = 0; i < FBHeroes::Count; ++i)
        {
            const FFBHeroDef& H = FBHeroes::Get(i);
            const FString Act = FString::Printf(TEXT("hero_%d"), i);
            FMenuItem& It = Add(H.Name, *Act, H.Bio);
            It.Value = i == S->HeroIndex ? FString::Printf(TEXT("EQUIPPED  •  %s"), H.Category) : FString(H.Category);
        }
        Add(TEXT("BACK"), TEXT("back"), TEXT("Return with your chosen character."));
        break;
    }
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
            const TCHAR* Activity = R.Activity == TEXT("patrol") ? TEXT("FREE PATROL") : R.Activity == TEXT("contract") ? TEXT("PORT CONTRACT") : R.Activity == TEXT("march") ? TEXT("TOWN MISSION") : R.Activity == TEXT("giants") ? TEXT("GIANTS") : R.Activity == TEXT("furnace") ? TEXT("MISSION") : R.Activity == TEXT("horde") ? TEXT("ZOMBIES") :
                R.Activity == TEXT("arena") ? TEXT("FFA") : R.Activity == TEXT("duel") ? TEXT("DUEL") : R.Activity == TEXT("rush") ? TEXT("RUSH") : R.Activity == TEXT("siege") ? TEXT("SIEGE") : TEXT("COURSE");
            for (const auto& Entry : FBTogether::Entries) if (R.Activity == Entry.Key) Activity = FBTogether::Title(Entry.Game);
            It.Value = FString::Printf(TEXT("%s    %d / %d"), Activity, R.Players, R.MaxPlayers);
            It.bEnabled = R.bSameBuild && R.Players < R.MaxPlayers;
            It.Why = !R.bSameBuild ? R.BuildMessage : (R.Players >= R.MaxPlayers ? FString(UFirebirdArcadeLan::MSG_FULL) : FString::Printf(TEXT("Join %s."), *R.Host));
        }
        Add(TEXT("HOST THE GOLDEN TOWN"),TEXT("town_lan"),TEXT("The mission, six levels, and Giants' Gauntlet with up to four players.")).Value = TEXT("CO-OP");
        Add(TEXT("HOST GIANTS' GAUNTLET"),TEXT("giants"),TEXT("Take on towering Giants and all three colossal bosses together in Ashgate Square.")).Value = TEXT("CO-OP   •   3 BOSSES");
        Add(TEXT("CHOOSE CHARACTER"),TEXT("characters"),TEXT("Pick from 20 heroes (Nix, animals, people, archetypes) before hosting or joining.")).Value = FBHeroes::Get(S->HeroIndex).Name;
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
        FMenuItem& Style = Add(TEXT("PLAY STYLE"), TEXT("play_style"), TEXT("Whose rules. NIX is the game as Phoenix locked it. On a LAN the host's style sets everyone's speed; how fast your view turns is always your own."));
        Style.Value = FBPlayStyles::Get(S->PlayStyle).Name;
        Style.bAdjust = true;
        FMenuItem& HeroRow = Add(TEXT("CHARACTER"), TEXT("hero_cycle"), TEXT("Cycle through all 20 playable heroes with left/right, or open Character Select from Town & LAN."));
        HeroRow.Value = FBHeroes::Get(S->HeroIndex).Name;
        HeroRow.bAdjust = true;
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
        if (const auto* Deck = AFBHall::Get(GetWorld()); Deck && Deck->OnSkylark())
        {
            const auto* Me = Cast<AFirebirdCharacter>(GetOwningPawn());
            if (Deck->bDeckDuel)
                Add(TEXT("END DECK DUEL"), TEXT("deck_stop"), TEXT("Both players return to Free Patrol here on the Skylark."));
            else if (Deck->bPatrol && Deck->DeckOffer && Me)
            {
                if (Deck->DeckOffer == Me->PlayerIndex + 1)
                    Add(TEXT("CANCEL DUEL INVITE"), TEXT("deck_stop"), TEXT("Keep exploring the ship together."));
                else
                {
                    Add(TEXT("ACCEPT DECK DUEL"), TEXT("deck_accept"), TEXT("Fight right here. Free Patrol resumes after the duel."));
                    Add(TEXT("DECLINE DUEL"), TEXT("deck_stop"), TEXT("Stay on the same team."));
                }
            }
            else if (Deck->bPatrol && Net == NM_Standalone)
                Add(TEXT("DUEL A RIVAL"), TEXT("deck_bot"), TEXT("Fight an AI on the Skylark. End the duel here to resume Free Patrol."));
            else if (Deck->bPatrol)
            {
                int32 Seats = 0;
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It) ++Seats;
                if (Seats == 2)
                    Add(TEXT("INVITE TO DECK DUEL"), TEXT("deck_invite"), TEXT("Your teammate has 20 seconds to accept. Both stay on the ship."));
                else
                {
                    auto& Waiting = Add(TEXT("DECK DUEL"), TEXT("none"), TEXT("A deck duel needs exactly two players in Free Patrol."));
                    Waiting.Value = TEXT("NEEDS 2");
                    Waiting.bEnabled = false;
                }
            }
        }
        Add(TEXT("SETTINGS"), TEXT("settings"), TEXT("Look speed, sound and display."));
        Add(TEXT("CONTROLS"), TEXT("controls"), TEXT("What every key and button does."));
        Add(TEXT("LEAVE GAME"), TEXT("leave"), LeaveWhy);
        break;
    case EFirebirdScreen::Leave:
        Add(TEXT("KEEP PLAYING"), TEXT("back"), FString());
        Add(TEXT("LEAVE TO THE TITLE MENU"), TEXT("leave_yes"), LeaveWhy);
        break;
    case EFirebirdScreen::QuickPlay:
        Add(TEXT("THE GOLDEN TOWN"), TEXT("town"), TEXT("All districts, port contracts and custom rules.")).Value = TEXT("CUSTOM GAME");
        Add(TEXT("THE OLD HALL"), TEXT("play"), TEXT("The first level. Defend the hall for three waves, then face the Forge Titan."));
        Add(TEXT("NEW MISSIONS"),TEXT("foundry"),TEXT("Duel the Wickman on Bellfounders' Row, capture relays or survive the swarms.")).Value = TEXT("SOLO + CO-OP");
        Add(TEXT("DUEL"), TEXT("duel"), TEXT("Fight an AI or a friend. First to three tags wins.")).Value = TEXT("AI OR FRIEND");
        Add(TEXT("SPARK RUSH VS AI"), TEXT("rival"), TEXT("Race a computer rival to ten enemies. No connection needed."));
        Add(TEXT("TRAINING COURSE"), TEXT("course"), TEXT("Learn to jump, dash and slide on the way to the arena."));
        Add(TEXT("BACK"), TEXT("back"), FString());
        break;
    default:
    {
        Add(TEXT("PLAY"), TEXT("pick_game"), TEXT("Choose a mode, a place and who to play with.")).Value = TEXT("6 MODES");
        const int32 Open = S->Rooms().Num();
        FMenuItem& Multi = Add(TEXT("PLAY LAN"), TEXT("multiplayer"), TEXT("Play co-op or race friends on the same home network."));
        Multi.Value = TEXT("HOST OR JOIN");
        if (Open > 0) Multi.Value = Open == 1 ? FString(TEXT("1 GAME OPEN")) : FString::Printf(TEXT("%d GAMES OPEN"), Open);
        auto& Family = Add(TEXT("PLAY WITH FAMILY"), TEXT("family"), TEXT("Host a party, hide, chase or defend the core. Choose a game together."));
        Family.Value = TEXT("2-4 PLAYERS");
        const auto LiveRooms = S->Rooms();
        if (LiveRooms.Num() == 1)
        {
            const auto& R = LiveRooms[0];
            for (const auto& Entry : FBTogether::Entries)
                if (Entry.Key == R.Activity && R.bSameBuild && R.Players < R.MaxPlayers)
                {
                    Family.Label = TEXT("JOIN  ") + R.Host.Left(14);
                    Family.Action = TEXT("join");
                    Family.Room = R.Room;
                    Family.Value = FString::Printf(TEXT("%s   %d/%d"),FBTogether::Title(Entry.Game),R.Players,R.MaxPlayers);
                    Family.Why = FString::Printf(TEXT("Join %s in %s. %d open seats."), *R.Host, FBTogether::Title(Entry.Game), R.MaxPlayers-R.Players);
                }
        }
        Add(TEXT("QUICK PLAY"), TEXT("quick_play"), TEXT("Jump into the Old Hall or set custom rules for a district.")).Value = TEXT("CUSTOM GAMES");
        Add(TEXT("CHARACTER"), TEXT("characters"), TEXT("Choose your hero for the next match.")).Value = FBHeroes::Get(S->HeroIndex).Name;
        Add(TEXT("SETTINGS"), TEXT("settings"), TEXT("Look speed, sound and display."));
        Add(TEXT("CONTROLS"), TEXT("controls"), TEXT("What every key and button does."));
        Add(TEXT("QUIT"), TEXT("quit"), TEXT("Close Firebird."));
        break;
    }
    }
}

int32 AFirebirdHUD::ScrollFirst(int32 First, int32 Chosen, int32 Count, int32 Visible, bool bLookAhead)
{
    Visible = FMath::Max(1, Visible);
    const int32 Edge = bLookAhead && Visible > 2 ? 1 : 0;
    First = FMath::Min(First, Chosen - Edge);                    // the chosen row is not above the window
    First = FMath::Max(First, Chosen + Edge - (Visible - 1));    // and not below it
    return FMath::Clamp(First, 0, FMath::Max(0, Count - Visible));
}

void AFirebirdHUD::ScrollMenu(int32 Rows, int32& Chosen)
{
    MenuFirst = FMath::Clamp(MenuFirst + Rows, 0, FMath::Max(0, MenuItems.Num() - MenuVisible));
    Chosen = FMath::Clamp(Chosen, MenuFirst, MenuFirst + MenuVisible - 1);   // the chosen row rides along at the edge
}

void AFirebirdHUD::DrawMenuBackdrop(const FString& Key, float Dt, float DimAlpha, bool bKenBurns)
{
    if (!Canvas || Key.IsEmpty()) return;
    if (Key != ActiveBackdropKey)
    {
        PrevBackdropKey = ActiveBackdropKey;
        ActiveBackdropKey = Key;
        BackdropFade = PrevBackdropKey.IsEmpty() ? 1.f : 0.f;
    }
    if (BackdropFade < 1.f)
        BackdropFade = FMath::Min(1.f, BackdropFade + Dt / 0.20f);

    auto LoadArt = [this](const FString& ArtKey) -> UTexture2D*
    {
        if (ArtKey.IsEmpty()) return nullptr;
        return PictureRail::Load(MenuArt, FPaths::ProjectContentDir() / TEXT("Firebird/UI/Play") / (ArtKey + TEXT(".jpg")));
    };

    const float W = Canvas->ClipX, H = Canvas->ClipY;
    const float Zoom = bKenBurns ? (1.05f + 0.035f * (0.5f + 0.5f * FMath::Sin(MenuClock * 0.22f))) : 1.04f;
    const float Fx = bKenBurns ? (0.50f + 0.04f * FMath::Sin(MenuClock * 0.16f)) : 0.5f;
    const float Fy = bKenBurns ? (0.48f + 0.025f * FMath::Cos(MenuClock * 0.13f)) : 0.5f;

    if (BackdropFade < 0.995f && !PrevBackdropKey.IsEmpty())
    {
        if (UTexture2D* PrevTex = LoadArt(PrevBackdropKey))
            PictureRail::CoverAlpha(Canvas, PrevTex, 0.f, 0.f, W, H, 1.f, Zoom, Fx, Fy);
    }
    if (UTexture2D* CurTex = LoadArt(ActiveBackdropKey))
    {
        const float Eased = FMath::InterpEaseInOut(0.f, 1.f, BackdropFade, 2.f);
        PictureRail::CoverAlpha(Canvas, CurTex, 0.f, 0.f, W, H, Eased, Zoom, Fx, Fy);
    }
    if (DimAlpha > 0.005f)
        DrawRect(FBUI::A(FBUI::IronDeep, DimAlpha), 0.f, 0.f, W, H);
}

FString AFirebirdHUD::ResolveMenuBackdrop(const UFirebirdSession* S, FString& OutTag, FString& OutDetail) const
{
    OutTag.Reset();
    OutDetail.Reset();
    if (!S) return TEXT("gold");

    FString Act;
    if (MenuItems.IsValidIndex(S->SelectedItem))
    {
        const FMenuItem& It = MenuItems[S->SelectedItem];
        Act = It.Action.ToString();
        OutDetail = It.Why;
        if (!It.Value.IsEmpty()) OutTag = It.Value;
    }

    auto MapArt = [](const FString& Key, FString& Tag) -> FString
    {
        if (Key.Contains(TEXT("barcelona"))) { if (Tag.IsEmpty()) Tag = TEXT("BARCELONA 1888"); return TEXT("barcelona"); }
        if (Key.Contains(TEXT("skylark")))   { if (Tag.IsEmpty()) Tag = TEXT("THE SKYLARK AIRSHIP"); return TEXT("sky"); }
        if (Key.Contains(TEXT("twin_night")) || Key.EndsWith(TEXT("_twin"))) { if (Tag.IsEmpty()) Tag = TEXT("HANSEATIC NIGHT"); return TEXT("dark"); }
        if (Key.Contains(TEXT("twin_day")))  { if (Tag.IsEmpty()) Tag = TEXT("HANSEATIC DAY"); return TEXT("twin"); }
        if (Key.Contains(TEXT("subway")) || Key.Contains(TEXT("antkin"))) { if (Tag.IsEmpty()) Tag = TEXT("CENTRAL UNDERWAY"); return TEXT("station"); }
        if (Key.Contains(TEXT("canton")))    { if (Tag.IsEmpty()) Tag = TEXT("CANTON QUARTER"); return TEXT("street"); }
        if (Key.Contains(TEXT("harbor")))    { if (Tag.IsEmpty()) Tag = TEXT("HARBOR QUAY"); return TEXT("bridge"); }
        if (Key.Contains(TEXT("march")))     { if (Tag.IsEmpty()) Tag = TEXT("ASHGATE CAMPAIGN"); return TEXT("square"); }
        if (Key.Contains(TEXT("dawn")))      { if (Tag.IsEmpty()) Tag = TEXT("DAWN MARKET"); return TEXT("street"); }
        if (Key.Contains(TEXT("dusk")) || Key.EndsWith(TEXT("_fire"))) { if (Tag.IsEmpty()) Tag = TEXT("VENETIAN CANAL"); return TEXT("bridge"); }
        if (Key.Contains(TEXT("fire")) && !Key.Contains(TEXT("contract_fire"))) { if (Tag.IsEmpty()) Tag = TEXT("BURNING PALACE"); return TEXT("night"); }
        if (Key.Contains(TEXT("ash")))       { if (Tag.IsEmpty()) Tag = TEXT("THE RUINS"); return TEXT("ash"); }
        if (Key.Contains(TEXT("vault")) || Key.Contains(TEXT("furnace"))) { if (Tag.IsEmpty()) Tag = TEXT("THE BELL ENGINE"); return TEXT("vault"); }
        if (Key.Contains(TEXT("giants")))    { if (Tag.IsEmpty()) Tag = TEXT("3 COLOSSAL BOSSES"); return TEXT("giant"); }
        if (Key.Contains(TEXT("horde")))     { if (Tag.IsEmpty()) Tag = TEXT("5 SWARMS"); return TEXT("swarm"); }
        if (Key.Contains(TEXT("arena")))     { if (Tag.IsEmpty()) Tag = TEXT("CINDER YARD"); return TEXT("dark"); }
        if (Key.Contains(TEXT("bank")))      { if (Tag.IsEmpty()) Tag = TEXT("ASHGATE SQUARE"); return TEXT("square"); }
        if (Key.Contains(TEXT("day")))       { if (Tag.IsEmpty()) Tag = TEXT("ASHGATE SQUARE"); return TEXT("siege"); }
        return FString();
    };

    if (Act == TEXT("pick_game"))   { OutTag = TEXT("6 CATEGORIES  •  PICK & PLAY"); return TEXT("gold"); }
    if (Act == TEXT("multiplayer")) { OutTag = TEXT("HOME NETWORK  •  2-4 PLAYERS"); return TEXT("siege"); }
    if (Act == TEXT("family") || Act == TEXT("join")) { if (OutTag.IsEmpty()) OutTag = TEXT("NIX GAMES  •  PARTY"); return TEXT("rounds"); }
    if (Act == TEXT("quick_play"))  { OutTag = TEXT("DISTRICTS & CUSTOM RULES"); return TEXT("square"); }
    if (Act == TEXT("characters") || Act == TEXT("hero_cycle")) { OutTag = FString::Printf(TEXT("20 HEROES  •  %s"), FBHeroes::Get(S->HeroIndex).Name); return TEXT("street"); }
    if (Act == TEXT("settings") || Act == TEXT("sens") || Act == TEXT("invert") || Act == TEXT("volume") || Act == TEXT("display") || Act == TEXT("quality") || Act == TEXT("play_style"))
        { OutTag = TEXT("LOCAL PREFERENCES"); return TEXT("vault"); }
    if (Act == TEXT("controls"))    { OutTag = TEXT("KEYBOARD, MOUSE & CONTROLLER"); return TEXT("course"); }
    if (Act == TEXT("quit") || Act == TEXT("quit_yes")) { OutTag = TEXT("ASHGATE, 1893"); return TEXT("night"); }
    if (Act == TEXT("town") || Act == TEXT("town_lan") || Act == TEXT("town_who") || Act == TEXT("town_mode") || Act == TEXT("town_ai"))
        { if (OutTag.IsEmpty()) OutTag = TEXT("THE GOLDEN TOWN"); return TEXT("gold"); }
    if (Act == TEXT("contracts") || Act == TEXT("roll_shift")) { if (OutTag.IsEmpty()) OutTag = TEXT("6 LIVING-PORT MISSIONS"); return TEXT("street"); }
    if (Act == TEXT("foundry"))     { OutTag = TEXT("BELLFOUNDERS' ROW & FURNACE"); return TEXT("vault"); }
    if (Act == TEXT("solo_row"))    { OutTag = TEXT("BELLFOUNDERS' ROW"); return TEXT("hall"); }
    if (Act == TEXT("play") || Act == TEXT("host")) { OutTag = TEXT("3 WAVES + FORGE TITAN"); return TEXT("siege"); }
    if (Act == TEXT("duel") || Act == TEXT("host_duel") || Act == TEXT("duel_ai")) { OutTag = TEXT("1 VS 1  •  FIRST TO 3"); return TEXT("twin"); }
    if (Act == TEXT("rival") || Act == TEXT("rush")) { OutTag = TEXT("RACE TO 10"); return TEXT("spark"); }
    if (Act == TEXT("course") || Act == TEXT("host_course")) { OutTag = TEXT("JUMP, DASH & SLIDE"); return TEXT("course"); }
    if (Act == TEXT("enter_code") || Act == TEXT("join_code") || Act == TEXT("invite")) { OutTag = TEXT("PRIVATE LAN ROOM"); return TEXT("night"); }
    if (Act == TEXT("rookie") || Act == TEXT("runner") || Act == TEXT("veteran") || Act == TEXT("champion"))
        return S->Screen == EFirebirdScreen::DuelAI ? TEXT("twin") : TEXT("spark");

    if (const FString Found = MapArt(Act, OutTag); !Found.IsEmpty()) return Found;

    switch (S->Screen)
    {
    case EFirebirdScreen::HostSetup:
    {
        if (!S->Place.IsEmpty())
        {
            const FString Low = S->Place.ToLower();
            if (Low.Contains(TEXT("barcelona"))) return TEXT("barcelona");
            if (Low.Contains(TEXT("skylark")))   return TEXT("sky");
            if (Low.Contains(TEXT("twinnight"))) return TEXT("dark");
            if (Low.Contains(TEXT("twinday")))   return TEXT("twin");
            if (Low.Contains(TEXT("subway")))    return TEXT("station");
            if (Low.Contains(TEXT("canton")))    return TEXT("street");
            if (Low.Contains(TEXT("harbor")))    return TEXT("bridge");
            if (Low.Contains(TEXT("townfire")))  return TEXT("night");
            if (Low.Contains(TEXT("townash")))   return TEXT("ash");
            if (Low.Contains(TEXT("towndusk")))  return TEXT("bridge");
            if (Low.Contains(TEXT("towndawn")))  return TEXT("street");
            if (Low.Contains(TEXT("townvault"))) return TEXT("vault");
            if (Low.Contains(TEXT("townroad")))  return TEXT("square");
            if (Low.Contains(TEXT("town")))      return TEXT("gold");
        }
        if (S->PendingActivity == EFirebirdActivity::Party)     return TEXT("rounds");
        if (S->PendingActivity == EFirebirdActivity::Flags)     return TEXT("flags");
        if (S->PendingActivity == EFirebirdActivity::Hide)      return TEXT("seek");
        if (S->PendingActivity == EFirebirdActivity::Infection) return TEXT("tag");
        if (S->PendingActivity == EFirebirdActivity::Defense)   return TEXT("base");
        if (S->PendingActivity == EFirebirdActivity::Horde)     return TEXT("swarm");
        if (S->PendingActivity == EFirebirdActivity::Furnace)   return TEXT("vault");
        if (S->PendingActivity == EFirebirdActivity::Arena)     return TEXT("dark");
        if (S->PendingActivity == EFirebirdActivity::Duel)      return TEXT("twin");
        if (S->PendingActivity == EFirebirdActivity::Rush)      return TEXT("spark");
        if (S->PendingActivity == EFirebirdActivity::Course)    return TEXT("course");
        return TEXT("siege");
    }
    case EFirebirdScreen::EnterCode:   return TEXT("night");
    case EFirebirdScreen::Multiplayer: return TEXT("siege");
    case EFirebirdScreen::Town:        return TEXT("gold");
    case EFirebirdScreen::Contracts:   return TEXT("street");
    case EFirebirdScreen::Foundry:     return TEXT("vault");
    case EFirebirdScreen::Duel:
    case EFirebirdScreen::DuelAI:      return TEXT("twin");
    case EFirebirdScreen::Rival:       return TEXT("spark");
    case EFirebirdScreen::Controls:    return TEXT("course");
    case EFirebirdScreen::Settings:    return TEXT("vault");
    case EFirebirdScreen::Quit:        return TEXT("night");
    default:                           return TEXT("gold");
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
        MenuFirst = 0;
        bMenuLookAhead = true;
    }
    ScreenT += Dt;
    if (S->PickingCards() || S->Screen == EFirebirdScreen::PickPlayers)
    {
        UpdateHeroShowcase(false, -1);
        DrawPlayMenu(S, Dt);
        return;
    }
    const float In = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(ScreenT / 0.22f, 0.f, 1.f), 2.f);   // each screen eases in
    const bool bTitleMenu = !S->bPaused;
    const bool bMain = bTitleMenu && S->Screen == EFirebirdScreen::Main;
    const bool bCharScreen = S->Screen == EFirebirdScreen::Characters;
    const float L = 76.f * Sc - (1.f - In) * 16.f * Sc;
    const FLinearColor Black(0.f, 0.f, 0.f);
    const FLinearColor Muted = FBUI::Muted;

    // Build menu items first so the dynamic backdrop & right-side preview reflect the chosen option immediately.
    BuildMenuItems(S);
    S->SelectedItem = FMath::Clamp(S->SelectedItem, 0, MenuItems.Num() - 1);
    ItemEase.SetNumZeroed(MenuItems.Num());

    FString PreviewTag, PreviewDetail;
    const FString BgKey = ResolveMenuBackdrop(S, PreviewTag, PreviewDetail);

    // Dynamic option-reactive backdrop on title menus (Characters keeps the live 3D studio; Pause keeps the live match!)
    if (bTitleMenu && !bCharScreen)
    {
        DrawMenuBackdrop(BgKey, Dt, 0.20f, true);
        FadeRight(FBUI::IronDeep, 0, 0, 520 * Sc, H, .93f, .72f);
        FadeRight(FBUI::IronDeep, 520 * Sc, 0, 360 * Sc, H, .72f, 0.f);
    }
    else
    {
        DrawRect(FBUI::A(Black, bTitleMenu ? 0.08f : 0.60f), 0, 0, W, H);
        FadeRight(FBUI::IronDeep, 0, 0, 520 * Sc, H, .96f, .78f);
        FadeRight(FBUI::IronDeep, 520 * Sc, 0, 380 * Sc, H, .78f, 0.f);
    }
    FadeDown(FBUI::IronDeep, 0, 0, W, 96.f * Sc, 0.56f, 0.f);
    FadeDown(FBUI::IronDeep, 0, H - 155.f * Sc, W, 155.f * Sc, 0.f, 0.86f);

    // Architectural brass margin rule along the left side of the menu column
    const float RuleX = L - 28.f * Sc;
    FadeDown(FBUI::BrassDark, RuleX, 42.f * Sc, 1.5f * Sc, H - 118.f * Sc, 0.25f * In, 0.65f * In);
    Diamond(RuleX + 0.75f * Sc, 42.f * Sc, 3.8f * Sc, FBUI::A(FBUI::BrassBright, In));
    Diamond(RuleX + 0.75f * Sc, H - 76.f * Sc, 3.8f * Sc, FBUI::A(FBUI::BrassBright, In));

    // Warm embers drifting gently across the title menu
    if (bTitleMenu)
        for (int32 i = 0; i < 44; ++i)
        {
            const float H1 = FMath::Frac(i * .618034f), H2 = FMath::Frac(i * .414214f), H3 = FMath::Frac(i * .754878f);
            const float Rise = FMath::Frac(MenuClock * (0.03f + 0.05f * H2) + H3);
            const float X = (H1 + 0.02f * FMath::Sin(MenuClock * (0.4f + H2) + i)) * W, Y = (1.f - Rise) * H;
            const float Size = (1.5f + 2.5f * H3) * Sc, A = FMath::Sin(Rise * PI) * (0.3f + 0.52f * H2);
            const FLinearColor C = FMath::Lerp(FBUI::Ember, FBUI::Gold, H2);
            DrawRect(FBUI::A(C, A), X, Y, Size, Size);
        }

    // the heading: grand engraved Palatino wordmark on the title screen, screen plaque name elsewhere
    float ListY;
    if (bMain)
    {
        const float Ty = 66.f * Sc, Tw = Measure(TEXT("FIREBIRD"), 92.f, true, true).X;
        Spaced(TEXT("NIX GAMES   •   ASHGATE, 1893"), 12.f, FBUI::A(FBUI::BrassBright, In), L + 5 * Sc, Ty - 18 * Sc, 3.5f * Sc, true);
        // A folded flame with six swept flight feathers in burnished gilt and copper.
        TArray<FCanvasUVTri> Crest;
        const FVector2D Origin(L + Tw + 68 * Sc, Ty + 58 * Sc);
        auto Feather = [&](int Side, FVector2D A, FVector2D B, FVector2D C)
        {
            const FVector2D Scale(Side * Sc, Sc);
            FCanvasUVTri& T = Crest.AddDefaulted_GetRef();
            T.V0_Pos = Origin + A * Scale;
            T.V1_Pos = Origin + B * Scale;
            T.V2_Pos = Origin + C * Scale;
            T.V0_Color = FBUI::A(FBUI::Gold, In);
            T.V1_Color = FBUI::A(FBUI::Cream, In);
            T.V2_Color = FBUI::A(FBUI::Copper, In);
        };
        for (int Side : {-1, 1})
        {
            Feather(Side, {9, -6}, {60, -41}, {24, -3});
            Feather(Side, {11, 0}, {44, -13}, {18, 9});
            Feather(Side, {8, 11}, {30, 4}, {6, 25});
            Feather(Side, {0, -26}, {9, 1}, {0, 42});
        }
        FCanvasTriangleItem Mark(Crest, GWhiteTexture);
        Mark.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Mark);
        const float Glow = 0.24f + 0.08f * FMath::Sin(MenuClock * 1.7f);
        Txt(TEXT("FIREBIRD"), 92.f, FBUI::A(FBUI::Ember, Glow * In), L + 3.f * Sc, Ty + 4.f * Sc, 0, true, false, true);
        Txt(TEXT("FIREBIRD"), 92.f, FBUI::A(FBUI::Gold, In), L, Ty, 0, true, true, true);
        // Double brass rule with diamond finial under the wordmark
        DrawRect(FBUI::A(FBUI::Brass, In), L + 4.f * Sc, Ty + 114.f * Sc, Tw - 8.f * Sc, 2.f * Sc);
        FadeRight(FBUI::Brass, L + Tw - 4.f * Sc, Ty + 114.f * Sc, 190.f * Sc, 2.f * Sc, In, 0.f);
        DrawRect(FBUI::A(FBUI::BrassDark, 0.85f * In), L + 4.f * Sc, Ty + 118.f * Sc, Tw * 0.65f, 1.f * Sc);
        Diamond(L + 4.f * Sc, Ty + 115.f * Sc, 3.6f * Sc, FBUI::A(FBUI::Gold, In));
        Spaced(TEXT("SET THE LIGHT FREE"), 13.5f, FBUI::A(FBUI::Parchment, In), L + 16.f * Sc, Ty + 128.f * Sc, 6.5f * Sc, true);
        ListY = 228.f * Sc;   // room for all eight title rows without scrolling
    }
    else
    {
        const ENetMode Net = GetWorld()->GetNetMode();
        const TCHAR* Name = TEXT("");
        FString Under;
        switch (S->Screen)
        {
        case EFirebirdScreen::Multiplayer: Name = TEXT("PLAY LAN"); Under = TEXT("2-4 players   •   Same Wi-Fi or wired network   •   One PC each"); break;
        case EFirebirdScreen::HostSetup:
            Name = FBTogether::GameFor(S->PendingActivity) != EFBGame::None ? FBTogether::Title(FBTogether::GameFor(S->PendingActivity)) : S->PendingActivity == EFirebirdActivity::Contract ? TEXT("HOST PORT CONTRACT") : S->PendingActivity == EFirebirdActivity::March ? TEXT("HOST THE TOWN MISSION") : S->PendingActivity == EFirebirdActivity::Giants ? TEXT("HOST GIANTS' GAUNTLET") : S->PendingActivity == EFirebirdActivity::Furnace ? TEXT("HOST MISSION") :
                S->PendingActivity == EFirebirdActivity::Horde ? TEXT("HOST ZOMBIES") :
                S->PendingActivity == EFirebirdActivity::Arena ? TEXT("FREE FOR ALL") :
                S->PendingActivity == EFirebirdActivity::Course ? TEXT("HOST COURSE") :
                S->PendingActivity == EFirebirdActivity::Duel ? TEXT("HOST DUEL") : S->PendingActivity == EFirebirdActivity::Rush ? TEXT("HOST SPARK RUSH") : TEXT("HOST SIEGE");
            Under = S->bPrivate ? TEXT("Only friends with the code can join. Find it in the pause menu.")
                                : TEXT("Anyone on your home network can see and join this game.");
            break;
        case EFirebirdScreen::EnterCode: Name = TEXT("JOIN BY CODE"); Under = TEXT("Ask the host for the eight-character code."); break;
        case EFirebirdScreen::QuickPlay: Name = TEXT("QUICK PLAY"); Under = TEXT("Classic modes and custom games"); break;
        case EFirebirdScreen::Foundry: Name = TEXT("FOUNDRY"); Under = TEXT("Play solo or host a game for friends in Teneo Play"); break;
        case EFirebirdScreen::Town: Name = TEXT("THE GOLDEN TOWN"); Under = TEXT("Ashgate, from dawn to the morning after   •   Alone or with friends"); break;
        case EFirebirdScreen::Contracts: Name = TEXT("PORT CONTRACTS"); Under = FBWorldDrama::StatusLine(); break;
        case EFirebirdScreen::Characters: Name = TEXT("CHOOSE YOUR HERO"); Under = TEXT("20 playable characters   •   Nix, animal kin, townsfolk, and archetypes"); break;
        case EFirebirdScreen::Duel: Name = TEXT("DUEL"); Under = TEXT("One on one   •   First to three tags wins"); break;
        case EFirebirdScreen::DuelAI: Name = TEXT("FIGHT AI"); Under = TEXT("Choose your opponent   •   First to three tags wins"); break;
        case EFirebirdScreen::Rival: Name = TEXT("SPARK RUSH"); Under = TEXT("Choose your AI rival   •   First to ten enemies wins"); break;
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
        FString Breadcrumb = S->bPaused ? TEXT("FIREBIRD  >  IN MATCH") : TEXT("FIREBIRD");
        switch (S->Screen)
        {
        case EFirebirdScreen::Town:      Breadcrumb = TEXT("FIREBIRD  >  QUICK PLAY  >  GOLDEN TOWN"); break;
        case EFirebirdScreen::Contracts: Breadcrumb = TEXT("FIREBIRD  >  GOLDEN TOWN  >  CONTRACTS"); break;
        case EFirebirdScreen::Foundry:   Breadcrumb = TEXT("FIREBIRD  >  QUICK PLAY  >  NEW MISSIONS"); break;
        case EFirebirdScreen::Duel:      Breadcrumb = TEXT("FIREBIRD  >  QUICK PLAY  >  DUEL"); break;
        case EFirebirdScreen::DuelAI:    Breadcrumb = TEXT("FIREBIRD  >  DUEL  >  FIGHT AI"); break;
        case EFirebirdScreen::Rival:     Breadcrumb = TEXT("FIREBIRD  >  QUICK PLAY  >  SPARK RUSH"); break;
        case EFirebirdScreen::HostSetup: Breadcrumb = TEXT("FIREBIRD  >  PLAY LAN  >  HOST SETUP"); break;
        case EFirebirdScreen::EnterCode: Breadcrumb = TEXT("FIREBIRD  >  PLAY LAN  >  JOIN BY CODE"); break;
        case EFirebirdScreen::Multiplayer: Breadcrumb = TEXT("FIREBIRD  >  HOME NETWORK"); break;
        case EFirebirdScreen::Characters:  Breadcrumb = TEXT("FIREBIRD  >  ROSTER"); break;
        default: break;
        }
        Spaced(Breadcrumb, 12.f, FBUI::A(FBUI::Brass, In), L + 2.f * Sc, 56.f * Sc, 3.6f * Sc, true);
        Txt(Name, 48.f, FBUI::A(FBUI::Gold, In), L, 78.f * Sc, 0, true, true, true);
        DrawRect(FBUI::A(FBUI::Brass, In), L + 2.f * Sc, 146.f * Sc, 88.f * Sc, 2.f * Sc);
        FadeRight(FBUI::Brass, L + 90.f * Sc, 146.f * Sc, 180.f * Sc, 2.f * Sc, In, 0.f);
        Diamond(L + 2.f * Sc, 147.f * Sc, 3.2f * Sc, FBUI::A(FBUI::Gold, In));
        if (!Under.IsEmpty()) Txt(Under, 15.f, FBUI::A(Muted, In), L + 2.f * Sc, 160.f * Sc, 0, false);
        ListY = 212.f * Sc;
        if (S->Screen == EFirebirdScreen::Controls)
        {
            Spaced(S->bUsingPad ? TEXT("CONTROLLER") : TEXT("KEYBOARD AND MOUSE"), 12.f, FBUI::A(FBUI::Gold, In), L + 2.f * Sc, ListY - 24.f * Sc, 4.f * Sc, true);
            Plaque(L - 14.f * Sc, ListY - 2.f * Sc, 760.f * Sc, 266.f * Sc, FBUI::Brass, 0.78f * In, true);
            DrawControls(L + 10.f * Sc, ListY + 16.f * Sc, In, true);
            ListY += 282.f * Sc;
        }
    }

    // Top-right equipped Hero chip on title screens (so you always know who you are launching as)
    if (bTitleMenu && !bCharScreen)
    {
        const FFBHeroDef& MyHero = FBHeroes::Get(S->HeroIndex);
        const FString HeroLabel = FString(MyHero.Name).ToUpper();
        const float ChipW = FMath::Max(168.f * Sc, Measure(HeroLabel, 13.5f, true, true).X + 68.f * Sc);
        const float ChipH = 38.f * Sc;
        const float ChipX = W - 52.f * Sc - ChipW;
        const float ChipY = 44.f * Sc;
        Plaque(ChipX, ChipY, ChipW, ChipH, FMath::Lerp(MyHero.Coat, FBUI::Gold, 0.35f), 0.84f * In, false);
        DrawHeroEmblem(ChipX + 20.f * Sc, ChipY + ChipH * 0.5f, 10.f * Sc, MyHero.Crest, MyHero.Coat, MyHero.Metal, In);
        Spaced(TEXT("HERO"), 9.f, FBUI::A(FBUI::Muted, In), ChipX + 38.f * Sc, ChipY + 5.f * Sc, 2.f * Sc, true);
        Txt(HeroLabel, 13.5f, FBUI::A(FBUI::Gold, In), ChipX + 38.f * Sc, ChipY + 16.f * Sc, 0, true, true, true);
    }

    // the list (already built above so backdrop & briefing stay in sync)
    const float RowW = (bCharScreen ? 348.f : 616.f) * Sc, RowH = 46.f * Sc, Size = bMain ? 26.f : 24.f;
    const int32 PreviewHero = (bCharScreen && S->SelectedItem >= 0 && S->SelectedItem < FBHeroes::Count) ? S->SelectedItem : S->HeroIndex;
    UpdateHeroShowcase(bCharScreen, PreviewHero);
    // as many rows as fit above the line about the chosen item and the key hints
    float Extra = 0.f;
    for (const FMenuItem& It : MenuItems) Extra += (It.Header.IsEmpty() ? 0.f : 38.f) + (It.Note.IsEmpty() ? 0.f : 34.f);
    MenuVisible = FMath::Clamp(FMath::FloorToInt((H / Sc - 94.f - ListY / Sc - Extra) / 49.f), 4, 10);
    const int32 VisibleRows = MenuVisible;
    MenuFirst = ScrollFirst(MenuFirst, S->SelectedItem, MenuItems.Num(), VisibleRows, bMenuLookAhead);
    bMenuLookAhead = false;
    const int32 First = MenuFirst;
    float Y = ListY;
    for (int32 i = 0; i < MenuItems.Num(); ++i)
    {
        FMenuItem& It = MenuItems[i];
        if (i < First || i >= First + VisibleRows) { It.Min = It.Max = FVector2D(-1, -1); continue; }
        const bool bSel = i == S->SelectedItem;
        if (!It.Header.IsEmpty())
        {
            Y += 12.f * Sc;
            Spaced(It.Header, 12.f, FBUI::A(FBUI::Gold, In), L + 2.f * Sc, Y, 4.f * Sc, true);
            Y += 26.f * Sc;
        }
        if (!It.Note.IsEmpty())
        {
            Txt(It.Note, 15.f, FBUI::A(Muted, In), L + 2.f * Sc, Y, 0, false);
            Y += 34.f * Sc;
        }
        float& E = ItemEase[i];
        E = FMath::FInterpTo(E, bSel ? 1.f : 0.f, Dt, 16.f);
        It.Min = FVector2D(L - 14.f * Sc, Y);
        It.Max = FVector2D(L - 14.f * Sc + RowW, Y + RowH);
        if (E > 0.01f)
        {
            FadeRight(FBUI::PlateSel, L - 14.f * Sc, Y, RowW, RowH, 0.88f * E * In, 0.f);
            FadeRight(FBUI::Brass, L - 14.f * Sc, Y, RowW * 0.85f, 1.2f * Sc, 0.85f * E * In, 0.f);
            FadeRight(FBUI::BrassDark, L - 14.f * Sc, Y + RowH - 1.2f * Sc, RowW * 0.85f, 1.2f * Sc, 0.85f * E * In, 0.f);
            DrawRect(FBUI::A(FBUI::Gold, E * In), L - 14.f * Sc, Y + 5.f * Sc, 3.f * Sc, RowH - 10.f * Sc);
            Diamond(L - 12.5f * Sc, Y + RowH * 0.5f, 4.2f * Sc * E, FBUI::A(FBUI::Gold, E * In));
        }
        const FLinearColor Off(0.48f, 0.43f, 0.37f);
        const FLinearColor C = !It.bEnabled ? Off : FMath::Lerp(FBUI::A(FBUI::Parchment, 0.84f), FBUI::Gold, E);
        const float Ty = Y + (RowH - Size * Sc * 1.28f) * 0.5f;
        float FontSize = It.Action == "join" ? FMath::Min(19.f, 19.f * 360.f * Sc / FMath::Max(1.f, float(Measure(It.Label, 19.f, true, true).X))) : Size;
        if (!It.Value.IsEmpty() && !It.bAdjust && It.Action != "join" && It.Action != "room_name" && It.Action != "invite")
        {
            // a long name gives way to the word on its right
            const float Room = RowW - 88.f * Sc - Measure(It.Value, 15.f, true, true).X;
            const float Need = Measure(It.Label, FontSize, true, true).X;
            if (Need > Room && Room > 0.f) FontSize *= Room / Need;
        }
        Txt(It.Label, FontSize, FBUI::A(C, In), L + 6.f * Sc + E * 10.f * Sc, Ty, 0, true, true, true);
        if (!It.Value.IsEmpty())
        {
            const float Vx = L + 334.f * Sc, Vy = Y + (RowH - 20.f * Sc * 1.28f) * 0.5f;
            const FLinearColor Vc = FBUI::A(!It.bEnabled ? Off : It.Action == "rush" || It.bAdjust ? FBUI::Gold : FBUI::BrassBright, In);
            if (It.Action == "room_name" || It.Action == "invite")
            {
                const float X = L + 225.f * Sc;
                Plaque(X, Y + 3 * Sc, 348 * Sc, 40 * Sc, bSel ? FBUI::Gold : FBUI::BrassDark, 0.88f * In, false);
                Txt(It.Value, 18.f, FBUI::A(It.Action == "room_name" && S->RoomName.IsEmpty() ? Muted : FBUI::Cream, In), X + 12 * Sc, Y + 11 * Sc);
                if (bSel && It.Action == "room_name" && FMath::Fmod(MenuClock, 1.f) < .6f)
                    DrawRect(FBUI::Gold, X + 10 * Sc + Measure(S->RoomName, 18.f).X, Y + 10 * Sc, 2 * Sc, 24 * Sc);
            }
            else if (!It.bAdjust) Txt(It.Value, 15.f, Vc, L - 14.f * Sc + RowW - 22.f * Sc, Y + (RowH - 15.f * Sc * 1.28f) * 0.5f, 2, true, true, true);
            else
            {
                // < value >, the arrows are there for the mouse and brighten on the chosen row
                const float Aw = 30.f * Sc, Span = 190.f * Sc;
                It.LessMin = FVector2D(Vx, Y); It.LessMax = FVector2D(Vx + Aw, Y + RowH);
                It.MoreMin = FVector2D(Vx + Aw + Span, Y); It.MoreMax = FVector2D(Vx + 2.f * Aw + Span, Y + RowH);
                const FLinearColor Ac = FBUI::A(FBUI::BrassBright, (0.35f + 0.65f * E) * In);
                Txt(TEXT("<"), 20.f, Ac, Vx + Aw * 0.5f, Vy, 1);
                Txt(TEXT(">"), 20.f, Ac, Vx + Aw * 1.5f + Span, Vy, 1);
                if (It.Fill < 0.f) Txt(It.Value, 20.f, Vc, Vx + Aw + Span * 0.5f, Vy, 1, true, true, true);
                else
                {
                    const float Bx = Vx + Aw + 10.f * Sc, Bw = Span - 20.f * Sc, By = Y + RowH * 0.5f - 3.5f * Sc;
                    BrassBar(Bx, By, Bw, 7.f * Sc, It.Fill, 0.f, FBUI::Ember, In, 1);
                    Diamond(Bx + Bw * FMath::Clamp(It.Fill, 0.f, 1.f), By + 3.5f * Sc, 5.5f * Sc, FBUI::A(FBUI::Gold, In));
                    Txt(It.Value, 20.f, Vc, Vx + 2.f * Aw + Span + 14.f * Sc, Vy, 0, true, true, true);
                }
            }
        }
        Y += RowH + 3.f * Sc;
    }

    // Scroll indicator tucked cleanly above the right edge of the list (never colliding with description)
    if (MenuItems.Num() > VisibleRows)
    {
        const FString More = FString::Printf(TEXT("%d / %d"), S->SelectedItem + 1, MenuItems.Num());
        Txt(More, 11.5f, FBUI::A(FBUI::Brass, 0.80f * In), L - 14.f * Sc + RowW - 22.f * Sc, ListY - 20.f * Sc, 2, true, true, true);
        // a small brass chevron where there are more rows above or below
        const float Cx = L - 14.f * Sc + RowW - 10.f * Sc, Cw = 5.f * Sc;
        const FLinearColor Cc = FBUI::A(FBUI::BrassBright, 0.9f * In);
        if (First > 0)
        {
            DrawLine(Cx - Cw, ListY - 8.f * Sc, Cx, ListY - 13.f * Sc, Cc, 1.6f * Sc);
            DrawLine(Cx, ListY - 13.f * Sc, Cx + Cw, ListY - 8.f * Sc, Cc, 1.6f * Sc);
        }
        if (First + VisibleRows < MenuItems.Num())
        {
            DrawLine(Cx - Cw, Y + 1.f * Sc, Cx, Y + 6.f * Sc, Cc, 1.6f * Sc);
            DrawLine(Cx, Y + 6.f * Sc, Cx + Cw, Y + 1.f * Sc, Cc, 1.6f * Sc);
        }
    }

    // Hero Dossier Plaque on the right when browsing the 20-character roster (leaving the center stage open for the live 3D hero!)
    if (bCharScreen)
    {
        const int32 PreviewIdx = PreviewHero;
        const FFBHeroDef& Hero = FBHeroes::Get(PreviewIdx);
        const bool bActive = PreviewIdx == S->HeroIndex;
        const float CardW = 412.f * Sc, CardH = 342.f * Sc;
        const float CardX = FMath::Max(L + RowW + 24.f * Sc, W - CardW - 44.f * Sc);
        const float CardY = ListY - 6.f * Sc;
        if (CardX > L + RowW + 10.f * Sc)
        {
            const FLinearColor AccentCol = FMath::Lerp(Hero.Coat, FBUI::Gold, 0.32f);
            Plaque(CardX, CardY, CardW, CardH, AccentCol, 0.92f * In, true);
            const FString CatLine = FString::Printf(TEXT("#%02d   •   %s"), PreviewIdx + 1, Hero.Category);
            Spaced(CatLine, 11.5f, FBUI::A(FBUI::BrassBright, In), CardX + 24.f * Sc, CardY + 20.f * Sc, 3.f * Sc, true);
            if (bActive)
                Txt(TEXT("ACTIVE"), 11.5f, FBUI::A(FBUI::Gold, In), CardX + CardW - 24.f * Sc, CardY + 20.f * Sc, 2, true, true, true);
            Txt(Hero.Name, 36.f, FBUI::A(FBUI::Gold, In), CardX + 24.f * Sc, CardY + 46.f * Sc, 0, true, true, true);
            Txt(Hero.Title, 16.f, FBUI::A(FBUI::Parchment, In), CardX + 24.f * Sc, CardY + 92.f * Sc, 0, false);
            // Smoked-glass brass emblem medallion on the upper-right of the Hero Dossier
            Plaque(CardX + CardW - 86.f * Sc, CardY + 46.f * Sc, 62.f * Sc, 62.f * Sc, AccentCol, 0.88f * In, false);
            DrawHeroEmblem(CardX + CardW - 55.f * Sc, CardY + 77.f * Sc, 22.f * Sc, Hero.Crest, Hero.Coat, Hero.Metal, In);
            FiligreeRule(CardX + CardW * 0.5f, CardY + 126.f * Sc, CardW * 0.40f, FBUI::Brass, In);

            // Dyed-cloth & metal palette swatches (Coat, Trim, Metal)
            const float SwY = CardY + 142.f * Sc, SwH = 22.f * Sc, SwW = 104.f * Sc;
            const FLinearColor Swatches[3] = { Hero.Coat, Hero.Trim, Hero.Metal };
            const TCHAR* SwNames[3] = { TEXT("COAT"), TEXT("TRIM"), TEXT("METAL") };
            for (int32 k = 0; k < 3; ++k)
            {
                const float Sx = CardX + 24.f * Sc + k * (SwW + 20.f * Sc);
                DrawRect(FBUI::A(FBUI::BrassDark, In), Sx - Sc, SwY - Sc, SwW + 2.f * Sc, SwH + 2.f * Sc);
                DrawRect(FBUI::A(Swatches[k], In), Sx, SwY, SwW, SwH);
                DrawRect(FBUI::A(FBUI::Cream, 0.20f * In), Sx, SwY, SwW, 4.f * Sc);
                Txt(SwNames[k], 9.5f, FBUI::A(FBUI::Muted, In), Sx + SwW * 0.5f, SwY + SwH + 4.f * Sc, 1, true, true, true);
            }

            // Trait plaque
            const float TrY = CardY + 196.f * Sc;
            Plaque(CardX + 22.f * Sc, TrY, CardW - 44.f * Sc, 44.f * Sc, FBUI::Gold, 0.82f * In, false);
            Txt(Hero.TraitText, 13.5f, FBUI::A(FBUI::Gold, In), CardX + CardW * 0.5f, TrY + 13.f * Sc, 1, true, true, true);

            // Simple 2-line wrap of the hero bio inside the dossier card
            const FString Bio(Hero.Bio);
            const float MaxLineW = CardW - 52.f * Sc;
            FString Line1, Line2;
            TArray<FString> Words;
            Bio.ParseIntoArrayWS(Words);
            for (const FString& Wd : Words)
            {
                const FString Cand = Line1.IsEmpty() ? Wd : (Line1 + TEXT(" ") + Wd);
                if (Line2.IsEmpty() && Measure(Cand, 14.f, false).X <= MaxLineW) Line1 = Cand;
                else Line2 = Line2.IsEmpty() ? Wd : (Line2 + TEXT(" ") + Wd);
            }
            Txt(Line1, 14.f, FBUI::A(FBUI::Cream, In), CardX + 24.f * Sc, CardY + 258.f * Sc, 0, false);
            if (!Line2.IsEmpty())
                Txt(Line2, 14.f, FBUI::A(FBUI::Cream, In), CardX + 24.f * Sc, CardY + 282.f * Sc, 0, false);
        }
    }
    // Lower-right Live Preview Briefing Card on title screens (leaves the right-side vista wide open!)
    else if (bTitleMenu && S->Screen != EFirebirdScreen::Controls && MenuItems.IsValidIndex(S->SelectedItem))
    {
        const FMenuItem& SelIt = MenuItems[S->SelectedItem];
        const float CardW = 396.f * Sc, CardH = 148.f * Sc;
        const float CardX = W - 52.f * Sc - CardW;
        const float CardY = H - 102.f * Sc - CardH;
        if (CardX > L + RowW + 24.f * Sc && !SelIt.Label.IsEmpty() && SelIt.Action != "back")
        {
            Plaque(CardX, CardY, CardW, CardH, FBUI::Gold, 0.86f * In, true);
            const FString TagTxt = PreviewTag.IsEmpty() ? TEXT("ASHGATE, 1893") : PreviewTag.ToUpper();
            Spaced(TagTxt, 10.f, FBUI::A(FBUI::BrassBright, In), CardX + 20.f * Sc, CardY + 16.f * Sc, 2.2f * Sc, true);
            const float TitleMaxW = CardW - 40.f * Sc;
            const float TitleRawW = Measure(SelIt.Label, 22.f, true, true).X;
            const float TitleSz = TitleRawW > TitleMaxW ? 22.f * TitleMaxW / FMath::Max(1.f, TitleRawW) : 22.f;
            Txt(SelIt.Label, TitleSz, FBUI::A(FBUI::Gold, In), CardX + 20.f * Sc, CardY + 38.f * Sc, 0, true, true, true);
            FiligreeRule(CardX + CardW * 0.5f, CardY + 76.f * Sc, CardW * 0.41f, FBUI::Brass, 0.85f * In);
            const FString Detail = PreviewDetail.IsEmpty() ? FString(TEXT("Press Enter or A to open.")) : PreviewDetail;
            FString L1, L2;
            TArray<FString> Words;
            Detail.ParseIntoArrayWS(Words);
            for (const FString& Wd : Words)
            {
                const FString Cand = L1.IsEmpty() ? Wd : (L1 + TEXT(" ") + Wd);
                if (L2.IsEmpty() && Measure(Cand, 13.f, false).X <= TitleMaxW) L1 = Cand;
                else L2 = L2.IsEmpty() ? Wd : (L2 + TEXT(" ") + Wd);
            }
            Txt(L1, 13.f, FBUI::A(FBUI::Cream, 0.96f * In), CardX + 20.f * Sc, CardY + 88.f * Sc, 0, false);
            if (!L2.IsEmpty())
                Txt(L2, 13.f, FBUI::A(FBUI::Parchment, 0.92f * In), CardX + 20.f * Sc, CardY + 110.f * Sc, 0, false);
        }
    }
    // Pause Menu Match Status & Private Invite Code Card on the right
    else if (!bTitleMenu && S->Screen == EFirebirdScreen::Pause)
    {
        const float CardW = 372.f * Sc;
        const bool bPrivateHost = S->Mode == EFirebirdSessionMode::Hosting && S->bPrivate && !S->InviteCode.IsEmpty();
        const float CardH = (bPrivateHost ? 216.f : 148.f) * Sc;
        const float CardX = W - 52.f * Sc - CardW;
        const float CardY = ListY;
        if (CardX > L + RowW + 24.f * Sc)
        {
            const AFBHall* PauseHall = AFBHall::Get(GetWorld());
            const FFBHeroDef& MyHero = FBHeroes::Get(S->HeroIndex);
            Plaque(CardX, CardY, CardW, CardH, bPrivateHost ? FBUI::Gold : FBUI::Brass, 0.90f * In, true);
            Spaced(TEXT("MATCH STATUS"), 10.5f, FBUI::A(FBUI::BrassBright, In), CardX + 20.f * Sc, CardY + 16.f * Sc, 2.5f * Sc, true);
            const FString RawMap = GetWorld() ? UGameplayStatics::GetCurrentLevelName(GetWorld(), true) : TEXT("");
            auto FriendlyMap = [](const FString& M) -> FString
            {
                if (M.Equals(TEXT("L_LookRoom"), ESearchCase::IgnoreCase))        return TEXT("The Old Hall");
                if (M.Equals(TEXT("L_Town"), ESearchCase::IgnoreCase))            return TEXT("Ashgate Square");
                if (M.Equals(TEXT("L_TownRoad"), ESearchCase::IgnoreCase))        return TEXT("Ashgate Road");
                if (M.Equals(TEXT("L_TownDawn"), ESearchCase::IgnoreCase))        return TEXT("Dawn Market");
                if (M.Equals(TEXT("L_TownDusk"), ESearchCase::IgnoreCase))        return TEXT("Venetian Canal");
                if (M.Equals(TEXT("L_TownFire"), ESearchCase::IgnoreCase))        return TEXT("Burning Palace");
                if (M.Equals(TEXT("L_TownAsh"), ESearchCase::IgnoreCase))         return TEXT("Ashgate Ruins");
                if (M.Equals(TEXT("L_TownVault"), ESearchCase::IgnoreCase))       return TEXT("Bell Engine Vault");
                if (M.Equals(TEXT("L_TownTwinDay"), ESearchCase::IgnoreCase))     return TEXT("Twin Yards (Day)");
                if (M.Equals(TEXT("L_TownTwinNight"), ESearchCase::IgnoreCase))   return TEXT("Twin Yards (Night)");
                if (M.Equals(TEXT("L_TownSubwayDay"), ESearchCase::IgnoreCase))   return TEXT("Central Subway (Day)");
                if (M.Equals(TEXT("L_TownSubwayNight"), ESearchCase::IgnoreCase)) return TEXT("Central Subway (Night)");
                if (M.Equals(TEXT("L_TownCantonDay"), ESearchCase::IgnoreCase))   return TEXT("Canton Quarter (Day)");
                if (M.Equals(TEXT("L_TownCantonNight"), ESearchCase::IgnoreCase)) return TEXT("Canton Quarter (Night)");
                if (M.Equals(TEXT("L_TownHarborDay"), ESearchCase::IgnoreCase))   return TEXT("Harbor Quay (Day)");
                if (M.Equals(TEXT("L_TownHarborNight"), ESearchCase::IgnoreCase)) return TEXT("Harbor Quay (Night)");
                if (M.Equals(TEXT("L_BarcelonaPlaca"), ESearchCase::IgnoreCase))  return TEXT("Plaça Reial");
                if (M.Equals(TEXT("L_Skylark"), ESearchCase::IgnoreCase))         return TEXT("The Skylark");
                if (M.Equals(TEXT("L_Furnace"), ESearchCase::IgnoreCase))         return TEXT("The Furnace");
                if (M.Equals(TEXT("L_CinderYard"), ESearchCase::IgnoreCase))      return TEXT("Cinder Yard");
                if (M.Equals(TEXT("Entry"), ESearchCase::IgnoreCase))             return TEXT("Training Course");
                return M.IsEmpty() ? TEXT("Ashgate") : M;
            };
            const FString MapClean = FriendlyMap(RawMap);
            const FString ModeLabel = PauseHall ? (PauseHall->bContract ? FString(PauseHall->Contract().Name) : PauseHall->bMarch ? TEXT("TAKE BACK THE TOWN") : PauseHall->bGiants ? TEXT("GIANTS' GAUNTLET") : PauseHall->bHorde ? TEXT("ZOMBIE SWARMS") : PauseHall->bDuel ? TEXT("DUEL") : PauseHall->bArena ? TEXT("FREE FOR ALL") : PauseHall->bPatrol ? TEXT("FREE PATROL") : TEXT("SIEGE")) : TEXT("ASHGATE");
            Txt(ModeLabel, 22.f, FBUI::A(FBUI::Gold, In), CardX + 20.f * Sc, CardY + 38.f * Sc, 0, true, true, true);
            FiligreeRule(CardX + CardW * 0.5f, CardY + 74.f * Sc, CardW * 0.40f, FBUI::Brass, 0.85f * In);
            Txt(FString::Printf(TEXT("HERO   %s   •   MAP   %s"), MyHero.Name, *MapClean), 13.f, FBUI::A(FBUI::Cream, In), CardX + 20.f * Sc, CardY + 86.f * Sc, 0, false);
            const FString NetLine = S->Mode == EFirebirdSessionMode::Hosting ? TEXT("Hosting LAN room (live)")
                : S->Mode == EFirebirdSessionMode::Joined ? TEXT("Connected to friend's LAN room")
                : TEXT("Solo session (world paused)");
            Txt(NetLine, 13.f, FBUI::A(FBUI::Parchment, In), CardX + 20.f * Sc, CardY + 110.f * Sc, 0, false);
            if (bPrivateHost)
            {
                Plaque(CardX + 18.f * Sc, CardY + 142.f * Sc, CardW - 36.f * Sc, 56.f * Sc, FBUI::Gold, 0.92f * In, false);
                Spaced(TEXT("PRIVATE INVITE CODE"), 9.5f, FBUI::A(FBUI::BrassBright, In), CardX + 32.f * Sc, CardY + 150.f * Sc, 2.f * Sc, true);
                Txt(S->InviteCode, 22.f, FBUI::A(FBUI::Gold, In), CardX + CardW * 0.5f, CardY + 168.f * Sc, 1, true, true, true);
            }
        }
    }

    // one line about the chosen item, always anchored cleanly below the list
    if (MenuItems.IsValidIndex(S->SelectedItem))
    {
        const FMenuItem& It = MenuItems[S->SelectedItem];
        if (!It.Why.IsEmpty())
        {
            FadeRight(FBUI::BrassDark, L + 2.f * Sc, Y + 6.f * Sc, 320.f * Sc, 1.f * Sc, 0.65f * In, 0.f);
            Txt(It.Why, 15.5f, FBUI::A(It.bEnabled ? FBUI::Parchment : FLinearColor(0.95f, 0.52f, 0.38f), In), L + 2.f * Sc, Y + 14.f * Sc, 0, false);
        }
    }
    // what the game has to say: joining, or why a join did not work
    if (!S->Status.IsEmpty())
    {
        const float Sy = Y + 52.f * Sc, Sw = FMath::Max(RowW, Measure(S->Status, 16.f).X + 48.f * Sc);
        Plaque(L - 14.f * Sc, Sy, Sw, 42.f * Sc, FBUI::Ember, 0.92f, true);
        Txt(S->Status, 16.f, FBUI::Gold, L + 8.f * Sc, Sy + 10.f * Sc);
    }

    // the bottom edge: brass keycap legend and credit
    const float Fy = H - 50.f * Sc;
    const bool bAdjust = MenuItems.IsValidIndex(S->SelectedItem) && MenuItems[S->SelectedItem].bAdjust;
    const TCHAR* BackWord = bMain ? TEXT("Quit") : (S->Screen == EFirebirdScreen::Pause ? TEXT("Resume") : TEXT("Back"));
    float Fx = 76.f * Sc;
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
        Txt(TEXT("A Nix Games production by Phoenix"), 13.5f, Muted, W - 72.f * Sc, Fy + 3.f * Sc, 2, false);
        if (!S->BuildId.IsEmpty()) Txt(FString::Printf(TEXT("build %s"), *S->BuildId.Left(8)), 11.5f, FBUI::A(Muted, 0.6f), W - 72.f * Sc, Fy - 15.f * Sc, 2, false);
    }
}

void AFirebirdHUD::UpdateHeroShowcase(bool bShow, int32 PreviewIdx)
{
    UWorld* W = GetWorld();
    if (!bShow || !W)
    {
        if (IsValid(ShowcaseActor)) ShowcaseActor->SetActorHiddenInGame(true);
        return;
    }
    if (!IsValid(ShowcaseActor))
    {
        FActorSpawnParameters Args;
        Args.ObjectFlags |= RF_Transient;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        ShowcaseActor = W->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, Args);
        if (!IsValid(ShowcaseActor)) return;
        USceneComponent* Root = NewObject<USceneComponent>(ShowcaseActor, TEXT("ShowcaseRoot"));
        ShowcaseActor->SetRootComponent(Root);
        Root->RegisterComponent();

        ShowcaseMesh = NewObject<USkeletalMeshComponent>(ShowcaseActor, TEXT("ShowcaseMesh"));
        if (USkeletalMesh* Armor = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Firebird/ArtKitV01/Meshes/SK_FB_Firebird.SK_FB_Firebird")))
            ShowcaseMesh->SetSkeletalMesh(Armor);
        ShowcaseMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        ShowcaseMesh->SetCanEverAffectNavigation(false);
        ShowcaseMesh->SetRelativeLocation(FVector(0.f, 0.f, -92.f));
        ShowcaseMesh->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
        ShowcaseMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        ShowcaseMesh->SetAnimInstanceClass(UFBPlayerAnimInstance::StaticClass());
        ShowcaseMesh->SetupAttachment(Root);
        ShowcaseMesh->RegisterComponent();

        // Warm 1890s lantern key light so the 3D hero stands out heroically in the dark stone arch
        UPointLightComponent* KeyLight = NewObject<UPointLightComponent>(ShowcaseActor, TEXT("ShowcaseKey"));
        KeyLight->SetIntensityUnits(ELightUnits::Candelas);
        KeyLight->SetIntensity(36.f);
        KeyLight->SetAttenuationRadius(420.f);
        KeyLight->SetLightColor(FLinearColor(1.f, 0.78f, 0.48f));
        KeyLight->SetCastShadows(false);
        KeyLight->SetupAttachment(Root);
        KeyLight->SetRelativeLocation(FVector(120.f, -75.f, 65.f));
        KeyLight->RegisterComponent();
        ShowcaseHeroIdx = -1;
    }

    ShowcaseActor->SetActorHiddenInGame(false);
    if (ShowcaseHeroIdx != PreviewIdx && IsValid(ShowcaseMesh))
    {
        ShowcaseHeroIdx = PreviewIdx;
        FBHeroes::Dress(ShowcaseActor, ShowcaseMesh, PreviewIdx, ShowcaseProps);
    }

    if (APlayerController* PC = GetOwningPlayerController())
    {
        FVector CamLoc; FRotator CamRot;
        PC->GetPlayerViewPoint(CamLoc, CamRot);
        const FRotationMatrix Mat(CamRot);
        const FVector At = CamLoc + Mat.GetUnitAxis(EAxis::X) * 260.f + Mat.GetUnitAxis(EAxis::Y) * (-6.f) - Mat.GetUnitAxis(EAxis::Z) * 20.f;
        ShowcaseActor->SetActorLocationAndRotation(At, FRotator(0.f, CamRot.Yaw + 172.f + MenuClock * 26.f, 0.f));
    }
}
