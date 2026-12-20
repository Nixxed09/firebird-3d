#include "FirebirdHUD.h"
#include "FBPlay.h"
#include "FBRivet.h"
#include "PictureRail.h"
#include "Engine/Canvas.h"
#include "Misc/Paths.h"

void AFirebirdHUD::DrawPlayMenu(UFirebirdSession* S, float Dt)
{
    using namespace FBUI;
    using E = EFirebirdScreen;
    const bool Modes = S->Screen == E::PickMode;
    const bool Players = S->Screen == E::PickPlayers;
    const auto& Catalog = FBPlay::Modes();
    const auto& Mode = Catalog[S->PlayModeIndex];
    const auto& Place = Mode.Places[S->PlayPlaceIndex];
    const float W = Canvas->ClipX, H = Canvas->ClipY;
    const float U = Sc;
    const float Width = FMath::Min(W - 94*U, 1350*U), Left = (W-Width)/2, Right = Left+Width;
    const float Top = (H-720*U)/2;
    const int32 Step = Modes ? 0 : Players ? 2 : 1;
    auto Image = [&](const TCHAR* Name) {
        return PictureRail::Load(PlayArt, FPaths::ProjectContentDir() / TEXT("Firebird/UI/Play") / (FString(Name)+TEXT(".jpg")));
    };
    auto Frame = [&](float X, float Y, float DX, float DY, FLinearColor Color, float Thick) {
        DrawRect(Color,X,Y,DX,Thick);
        DrawRect(Color,X,Y+DY-Thick,DX,Thick);
        DrawRect(Color,X,Y,Thick,DY);
        DrawRect(Color,X+DX-Thick,Y,Thick,DY);
    };
    auto Label = [&](FString T, float Size, FLinearColor Color, float X, float Y, float MaxWidth, int Align = 0) {
        const float Length = Measure(T,Size,true,true).X;
        if (Length > MaxWidth) Size *= (MaxWidth-3*U)/Length;
        Txt(T,Size,Color,X,Y,Align,true,true,true);
    };
    PictureRail::Cover(*this,Image(Modes ? TEXT("gold") : Mode.Card.Art),0,0,W,H,1.28f);
    DrawRect(A(IronDeep,.90f),0,0,W,H);
    FadeDown(IronDeep,0,H*.45f,W,H*.55f,0,1);
    // Folded wings, matching the title crest.
    for (int Side : {-1, 1})
        for (int Wing = 0; Wing < 3; ++Wing)
            DrawLine(Left+18*U+Side*3*U, Top+(52+Wing*5)*U,
                Left+18*U+Side*(19-Wing*5)*U,Top+(37+Wing*9)*U,Gold,3*U);
    Diamond(Left+18*U,Top+52*U,4*U,Gold);
    Txt(TEXT("FIREBIRD"),29,Gold,Left+49*U,Top+30*U,0,true,true,true);
    const TCHAR* Steps[] = {TEXT("01   MODE"), TEXT("02   PLACE"), TEXT("03   PLAYERS")};
    for (int I = 0; I < 3; ++I)
    {
        const float Cx = W*.5f + Width*(.06f+.155f*(I-1));
        Txt(Steps[I],15,I == Step ? Gold : Parchment,Cx,Top+42*U,1);
        if (I == Step) Diamond(Cx,Top+84*U,5*U,Gold);
    }
    Label(FBHeroes::Get(S->HeroIndex).Name,18,Cream,Right,Top+39*U,Width*.155f,2);
    DrawRect(A(Brass,.6f),Left,Top+84*U,Width,U);
    const FString Title = Modes ? TEXT("Choose your mode") : Players ? TEXT("Who's playing?") : TEXT("Choose a place");
    Txt(Title,44,Cream,Left,Top+108*U,0,true,true,true);
    if (!Modes) Label(Mode.Card.Name,22,Gold,Right,Top+126*U,Width*.35f,2);

    MenuItems.Reset();
    auto Item = [&](const FString& Name, const TCHAR* Action, const FString& Tip) -> FMenuItem& {
        auto& It = MenuItems.AddDefaulted_GetRef();
        It.Label = Name;
        It.Action = Action;
        It.Why = Tip;
        return It;
    };
    const float Y = Top+192*U, Height = 390*U;
    if (!Players)
    {
        const int32 Count = Modes ? Catalog.Num() : Mode.Places.Num();
        const int32 Chosen = S->SelectedItem < Count ? S->SelectedItem : INDEX_NONE;
        PictureRail::Layout(Count,Chosen,ItemEase,Dt,Left,Y,Width,Height,16*U,Count > 2 ? .88f : .25f,
            [&](int32 I, const PictureRail::FSlot& Slot) {
                const auto& Card = Modes ? Catalog[I].Card : Mode.Places[I].Card;
                auto& It = Item(Card.Name,Modes ? TEXT("pick_mode") : TEXT("pick_place"),Card.Tip);
                It.Min = Slot.Min;
                It.Max = Slot.Max;
                const float X = Slot.Min.X, DX = Slot.Max.X-X, Mid = X+DX*.5f;
                const bool Selected = I == Chosen;
                PictureRail::Cover(*this,Image(Card.Art),X,Y,DX,Height,1.15f);
                DrawRect(A(IronDeep,.23f*(1-Slot.Focus)),X,Y,DX,Height);
                FadeDown(IronDeep,X,Y+Height*.24f,DX,Height*.76f,0,1);
                FadeDown(IronDeep,X,Y+Height*.60f,DX,Height*.4f,0,.93f);
                Frame(X,Y,DX,Height,Selected ? Gold : Brass,U);
                if (Selected)
                {
                    Frame(X-5*U,Y-5*U,DX+10*U,Height+10*U,Gold,2*U);
                    Diamond(Mid,Y-4*U,7*U,Gold);
                }
                FiligreeRule(Mid,Y+245*U,DX*.22f,Selected ? Gold : BrassBright);
                Label(It.Label.ToUpper(),(Modes?25.f:23.f)+10*Slot.Focus,Selected?Gold:Cream,Mid,Y+(278-8*Slot.Focus)*U,DX-14*U,1);
                const FString Tag = Card.Tag;
                Label(Tag,17,Parchment,Mid,Y+325*U,DX-10*U,1);
            });
    }
    else
    {
        const float DX = Width*.46f, X = Left+Width*.49f;
        PictureRail::Cover(*this,Image(Place.Card.Art),Left,Y,DX,Height,1.16f);
        FadeDown(IronDeep,Left,Y+Height*.3f,DX,Height*.7f,0,1);
        Frame(Left,Y,DX,Height,Brass,U);
        Label(Place.Card.Name,34,Cream,Left+24*U,Y+283*U,DX-46*U);
        Txt(Place.Card.Tag,18,Gold,Left+25*U,Y+335*U);
        const bool AI = Place.HasRivals();
        Item(AI ? TEXT("Play against AI") : TEXT("Play solo"),TEXT("pick_local"),Place.Card.Tip);
        if (AI)
        {
            auto& Skill = Item(TEXT("AI skill"),TEXT("town_ai"),TEXT("Change how tough the computer plays."));
            Skill.Value = S->AISkillName(S->TownAISkill);
            Skill.bAdjust = true;
            if (Place.Rules == 3 && FCString::Strcmp(Place.Local, TEXT("town_twin_day")) == 0)
            {
                auto& Challenge = Item(TEXT("RIVET Duel"), TEXT("rivet"), FBRivet::Tip(S->RivetPick));
                Challenge.bAdjust = true;
                Challenge.Value = FBRivet::Name(S->RivetPick);
            }
        }
        Item(TEXT("Host for friends"),TEXT("pick_host"),TEXT("Give your game a name and choose public or private."));
        Item(TEXT("Join a friend"),TEXT("multiplayer"),TEXT("Browse nearby games or enter a code. The host picks the map and rules."));
        const float HRow = (Height+12*U)/MenuItems.Num()-12*U;
        for (int I=0; I<MenuItems.Num(); ++I)
        {
            auto& It = MenuItems[I];
            const float Row = Y+I*(HRow+12*U), CY = Row+HRow*.5f;
            It.Min = {X,Row};
            It.Max = {Right,Row+HRow};
            const bool Active = I==S->SelectedItem;
            DrawRect(Active?PlateSel:IronTop,X,Row,Right-X,HRow);
            Frame(X,Row,Right-X,HRow,Active?Gold:BrassDark,Active?2*U:U);
            if (Active) Diamond(X+17*U,CY,5*U,Gold);
            Label(It.Label,25,Active?Gold:Cream,X+34*U,CY-16*U,Right-X-(It.bAdjust?300:60)*U);
            if (It.bAdjust)
            {
                It.LessMin={Right-255*U,Row}; It.LessMax={Right-199*U,Row+HRow};
                It.MoreMin={Right-56*U,Row}; It.MoreMax=It.Max;
                Txt(TEXT("<"),23,Gold,Right-227*U,CY-14*U,1);
                Txt(TEXT(">"),23,Gold,Right-28*U,CY-14*U,1);
                Label(It.Value,18,Cream,Right-128*U,CY-11*U,144*U,1);
            }
        }
    }
    auto& Back = Item(TEXT("Back"),TEXT("back"),TEXT("Return to the previous screen."));
    Back.Min = {Right-132*U,Top+655*U};
    Back.Max = {Right,Top+709*U};
    S->SelectedItem = FMath::Clamp(S->SelectedItem,0,MenuItems.Num()-1);
    Label(MenuItems[S->SelectedItem].Why,19,Cream,Left,Top+604*U,Width);
    DrawRect(A(Brass,.65f),Left,Top+647*U,Width,U);
    const float FY = Top+667*U;
    TGuardValue<float> LargerHints(Sc,U*1.18f);
    const bool Pad = S->bUsingPad;
    float HX = KeyHint(Pad?TEXT("D-pad"):Players?TEXT("W S"):TEXT("A D"),TEXT("Move"),Left,FY,1);
    HX = KeyHint(Pad?TEXT("A"):TEXT("Enter"),TEXT("Select"),HX,FY,1);
    if (Players && MenuItems[S->SelectedItem].bAdjust)
        KeyHint(Pad?TEXT("Left / Right"):TEXT("A D"),MenuItems[S->SelectedItem].Action == "rivet" ? TEXT("Change club") : TEXT("Change skill"),HX,FY,1);
    if (S->SelectedItem == MenuItems.Num()-1) Frame(Back.Min.X,Back.Min.Y,132*U,54*U,Gold,2*U);
    KeyHint(Pad?TEXT("B"):TEXT("Esc"),TEXT("Back"),Right-120*U,FY,1);
}
