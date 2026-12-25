#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "FBHudStyle.h"
#include "FBHeroes.h"
#include "FirebirdSession.h"
#include "FirebirdHUD.generated.h"

// Turn-of-the-century Ashgate HUD & menus (1870-1910 Tartaria / Great Fires):
// wrought iron, burnished brass frames with corner rivets, serif typography, upright brass
// cartridges, and zero neon. Keeps the center of the screen clear for aiming.
UCLASS()
class FIREBIRD_API AFirebirdHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;

    // a line at the top (Clara, Vane, Reckoner, Riley, Odo, Elder Lin), set by the game
    struct FRadioBeat
    {
        FString Text;
        float Seconds = 5.2f;
        FLinearColor Color = FBUI::Gold;
        FName VoiceCue = NAME_None;
    };
    FString Banner;
    FLinearColor BannerColor = FBUI::Aether;
    int32 SaidLeg = -1;         // the last mission line shown on this screen
    float BannerT = 0.f;
    TArray<FRadioBeat> RadioQueue;
    TWeakObjectPtr<class UAudioComponent> ActiveRadioVoice;
    void Say(const FString& Text, float Seconds = 4.f, FLinearColor Color = FBUI::Aether, FName VoiceCue = NAME_None);
    void QueueSay(const FString& Text, float Seconds = 5.2f, FLinearColor Color = FBUI::Gold, FName VoiceCue = NAME_None);
    static FLinearColor SpeakerTone(const FString& Line);
    // co-op world ping marker (3D projected brass diamond + callout tag)
    struct FWorldPing
    {
        FVector At = FVector::ZeroVector;
        FString Label;
        bool bDanger = false;
        int32 BySeat = 0;
        float T = 0.f;
    };
    TArray<FWorldPing> WorldPings;
    void ShowPing(const FVector& At, const FString& Label, bool bDanger, int32 BySeat);
    // a big centred moment (ARENA CLEAR): pride gets a proper moment (contract K4)
    void Celebrate(const FString& Text, float Seconds = 8.f) { BigText = Text; BigT = Seconds; }
    FString BigText;
    float BigT = 0.f;
    bool bShowUnderworldPanel = false;   // toggled cleanly mid-match with [U] / View without pausing combat

    // The menus (the title menu and the pause menu): the items of the screen that is up, and where
    // each was drawn (for the mouse). Rebuilt every frame from UFirebirdSession::Screen and the rooms
    // heard on the network. Choosing an item is UFirebirdSession::Activate(Action, Room).
    struct FMenuItem
    {
        FString Label;
        FName Action;
        FString Room;               // for a join
        bool bEnabled = true;
        FString Why;                // one line about it, shown for the chosen item (or why it is off)
        FString Value;              // a setting's value, drawn on the right
        float Fill = -1.f;          // 0..1 draws a bar under the value
        bool bAdjust = false;       // left and right change it
        FString Header, Note;       // a section title and a line of plain text above this item
        FVector2D Min, Max;         // the row
        FVector2D LessMin, LessMax, MoreMin, MoreMax;   // its < and > arrows
    };
    TArray<FMenuItem> MenuItems;
    // A long list shows MenuVisible rows starting at MenuFirst. The list moves only as far as it
    // must to keep the chosen row on screen, so a row the mouse points at never slides away.
    int32 MenuFirst = 0;
    int32 MenuVisible = 7;
    bool bMenuLookAhead = false;   // set by a key move: show one row past the chosen one
    static int32 ScrollFirst(int32 First, int32 Chosen, int32 Count, int32 Visible, bool bLookAhead);
    void ScrollMenu(int32 Rows, int32& Chosen);   // the mouse wheel
    void DrawMenu(class UFirebirdSession* S);
    void DrawPlayMenu(UFirebirdSession* S, float Dt);
    UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture2D>> PlayArt;
    UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture2D>> MenuArt;
    UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture2D>> SpeakerPortraits;
    TSet<FString> SpeakerPortraitChecked;

private:
    friend class UFirebirdAutomation; // Headless LAN checks build the same menu without a canvas.
    // text at a real size (Slate points at 720p, scaled to the screen); Align 0 left, 1 centre, 2 right
    void Txt(const FString& T, float Size, const FLinearColor& C, float X, float Y, int32 Align = 0, bool bBold = true, bool bShadow = true, bool bDisplay = false);
    FVector2D Measure(const FString& T, float Size, bool bBold = true, bool bDisplay = false) const;
    void Diamond(float Cx, float Cy, float R, const FLinearColor& C);
    void DrawHeroEmblem(float Cx, float Cy, float R, EFBHeroCrest Crest, const FLinearColor& Primary, const FLinearColor& Accent, float Alpha = 1.f);
    void DrawSpeakerMedallion(const FString& Who, float X, float Y, float Size, const FLinearColor& Tone, float Alpha);
    void FiligreeRule(float Cx, float Y, float HalfW, const FLinearColor& C, float Alpha = 1.f);
    void Plaque(float X, float Y, float W, float H, const FLinearColor& Accent = FBUI::Brass, float Alpha = 0.88f, bool bOrnate = true);
    void BrassBar(float X, float Y, float W, float H, float Fill, float GhostFill, const FLinearColor& FillCol, float Alpha = 1.f, int32 Ticks = 4);
    void Plate(float X, float Y, float W, float H, float Alpha = 0.86f, bool bRim = true);
    void Key(const FString& Cap, float X, float Y, float Alpha = 1.f);   // a brass-rimmed parchment keycap
    void DrawControls(float X, float Y, float Alpha, bool bMouseRow = false);   // bMouseRow: the [ ] sensitivity keys too (in play)
    void Spaced(const FString& T, float Size, const FLinearColor& C, float X, float Y, float Gap, bool bDisplay = true);   // small capitals set wide
    void FadeRight(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1);   // a band whose alpha runs A0 to A1
    void FadeDown(const FLinearColor& C, float X, float Y, float W, float H, float A0, float A1);
    float KeyHint(const FString& Cap, const FString& What, float X, float Y, float Alpha);         // a keycap and its word; returns the next X
    void BuildMenuItems(class UFirebirdSession* S);
    void DrawMenuBackdrop(const FString& Key, float Dt, float DimAlpha, bool bKenBurns = true);
    FString ResolveMenuBackdrop(const UFirebirdSession* S, FString& OutTag, FString& OutDetail) const;
    // FBWeaponHud.cpp
    void DrawCartridge(float X, float Y, float W, float H, bool bLit, bool bReloading, float Alpha = 1.f);
    void DrawAim(class AFirebirdCharacter* P, bool bRescue);
    void DrawScope(class AFirebirdCharacter* P, float Alpha);
    void DrawArms(class AFirebirdCharacter* P, bool bPad, bool bRescue);
    void DrawUnderworld(class AFirebirdCharacter* P, bool bPad, float Dt);
    void UpdateHeroShowcase(bool bShow, int32 PreviewIdx);

    UPROPERTY() TObjectPtr<AActor> ShowcaseActor;
    UPROPERTY() TObjectPtr<class USkeletalMeshComponent> ShowcaseMesh;
    UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> ShowcaseProps;
    int32 ShowcaseHeroIdx = -1;

    TArray<float> ItemEase;      // each menu row's slide toward "chosen", 0..1
    float MenuClock = 0.f;       // real seconds the menus have been drawn (they move while the world is stopped)
    float ScreenT = 0.f;         // real seconds since the screen changed (each screen eases in)
    EFirebirdScreen ShownScreen = EFirebirdScreen::Count;
    bool bShownPaused = false;
    float Sc = 1.f;              // screen height / 720
    mutable TMap<uint32, FVector2D> Measured;   // text sizes already measured at this screen scale
    mutable float MeasuredAtSc = 0.f;
    float HpShown = -1.f;        // the health bar, eased toward the real value (-1: not set yet)
    float HpGhost = 0.f;         // the pale part behind it: what was just lost
    float HpLast = 0.f;
    float HpGhostHold = 0.f;     // seconds the pale part waits before it drains
    float PlayT = 0.f;           // seconds since the menu last closed (the controls card fades out)
    float CtlFade = 0.f;         // the controls card, eased in and out
    float OfferEase = 0.f;       // timed mid-battle Syndicate Offer slide-in
    float LedgerEase = 0.f;      // [U] Underworld Ledger slide-in
    bool bHidPawnForMenu = false;
    FString ActiveBackdropKey;   // current full-bleed menu backdrop art key (Content/Firebird/UI/Play/<key>.jpg)
    FString PrevBackdropKey;     // previous backdrop key for smooth 0.35s cross-fade
    float BackdropFade = 1.f;
};
