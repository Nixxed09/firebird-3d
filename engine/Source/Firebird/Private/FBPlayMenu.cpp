#include "FirebirdHUD.h"
#include "FBPlay.h"
#include "FBParty.h"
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
    const int32 HoverMode = Modes && Catalog.IsValidIndex(S->SelectedItem) ? S->SelectedItem : S->PlayModeIndex;
    const int32 HoverPlace = !Modes && !Players && Mode.Places.IsValidIndex(S->SelectedItem) ? S->SelectedItem : S->PlayPlaceIndex;
    const FString BgKey = Modes ? FString(Catalog[HoverMode].Card.Art)
        : (Mode.Places.IsValidIndex(HoverPlace) ? FString(Mode.Places[HoverPlace].Card.Art) : FString(Mode.Card.Art));
    DrawMenuBackdrop(BgKey, Dt, Modes ? 0.56f : 0.62f, true);
    DrawRect(A(IronDeep, .94f), 0, 0, W, Top + 84.f * U);
    FadeDown(IronDeep,0,Top + 84.f * U,W,90.f * U,.94f,0);
    FadeDown(IronDeep,0,H*.48f,W,H*.52f,0,.96f);
    // Folded wings, matching the title crest.
    for (int Side : {-1, 1})
        for (int Wing = 0; Wing < 3; ++Wing)
            DrawLine(Left+18*U+Side*3*U, Top+(52+Wing*5)*U,
                Left+18*U+Side*(19-Wing*5)*U,Top+(37+Wing*9)*U,Gold,3*U);
    Diamond(Left+18*U,Top+52*U,4*U,Gold);
    Txt(TEXT("FIREBIRD"),29,Gold,Left+49*U,Top+30*U,0,true,true,true);
    const TCHAR* Steps[] = {TEXT("01   MODE"), TEXT("02   GAME"), TEXT("03   PLAYERS")};
    for (int I = 0; I < 3; ++I)
    {
        const float Cx = W*.5f + Width*(.06f+.155f*(I-1));
        Txt(Steps[I],15,I == Step ? Gold : Parchment,Cx,Top+42*U,1);
        if (I == Step) Diamond(Cx,Top+84*U,5*U,Gold);
    }
    {
        const FFBHeroDef& MyHero = FBHeroes::Get(S->HeroIndex);
        const float NameW = FMath::Min(float(Measure(MyHero.Name, 18, true, true).X), Width * .14f);
        DrawHeroEmblem(Right - NameW - 18.f * U, Top + 51.f * U, 10.f * U, MyHero.Crest, MyHero.Coat, MyHero.Metal, 0.96f);
        Label(MyHero.Name,18,Cream,Right,Top+39*U,Width*.155f,2);
    }
    DrawRect(A(Brass,.6f),Left,Top+84*U,Width,U);
    const FString Title = Modes ? TEXT("How do you want to play?") : Players ? TEXT("Who's playing?") : TEXT("Pick a game");
    Txt(Title,44,Cream,Left,Top+108*U,0,true,true,true);
    if (!Modes) Label(Mode.Card.Name,22,Gold,Right,Top+116*U,Width*.35f,2);

    MenuItems.Reset();
    auto Item = [&](const FString& Name, const TCHAR* Action, const FString& Tip) -> FMenuItem& {
        auto& It = MenuItems.AddDefaulted_GetRef();
        It.Label = Name;
        It.Action = Action;
        It.Why = Tip;
        return It;
    };
    const float Y = Top+182*U, Height = Modes ? 364*U : 390*U;
    if (Modes)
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
                FiligreeRule(Mid,Y+Height-132*U,DX*.22f,Selected ? Gold : BrassBright);
                Label(It.Label.ToUpper(),(Modes?25.f:23.f)+10*Slot.Focus,Selected?Gold:Cream,Mid,Y+Height-(100+8*Slot.Focus)*U,DX-14*U,1);
                const FString Tag = Card.Tag;
                Label(Tag,17,Parchment,Mid,Y+Height-52*U,DX-10*U,1);
            });
        // Show what expands inside the highlighted category right below the card rail.
        if (Catalog.IsValidIndex(HoverMode))
        {
            const auto& Expanded = Catalog[HoverMode];
            FString PreviewList;
            for (int32 PIdx = 0; PIdx < Expanded.Places.Num(); ++PIdx)
            {
                if (PIdx > 0) PreviewList += TEXT("   •   ");
                PreviewList += Expanded.Places[PIdx].Card.Name;
                if (Expanded.Places[PIdx].Card.Tag && Expanded.Places[PIdx].Card.Tag[0])
                    PreviewList += FString::Printf(TEXT(" (%s)"), Expanded.Places[PIdx].Card.Tag);
            }
            const float BarY = Y + Height + 14.f * U, BarH = 38.f * U;
            Plaque(Left, BarY, Width, BarH, Gold, 0.86f, false);
            const FString Head = FString::Printf(TEXT("%s  (%d):"), *FString(Expanded.Card.Name).ToUpper(), Expanded.Places.Num());
            Txt(Head, 13.5f, Gold, Left + 16.f * U, BarY + 10.f * U, 0, true, true, true);
            const float HeadW = Measure(Head, 13.5f, true, true).X + 28.f * U;
            Label(PreviewList, 13.5f, Cream, Left + HeadW, BarY + 10.f * U, Width - HeadW - 16.f * U, 0);
        }
    }
    else
    {
        // The actual play view stays wide. Keep the win condition and first move in sight when hosting.
        const auto& Focus = !Players && Mode.Places.IsValidIndex(S->SelectedItem) ? Mode.Places[S->SelectedItem] : Place;
        const auto& Card = Focus.Card;
        const float DX = Width*.55f, X = Left+DX+30*U;
        const float PhotoH = Height-64*U;
        PictureRail::Cover(*this,Image(Card.Art),Left,Y,DX,PhotoH,1.f);
        Frame(Left,Y,DX,PhotoH,Brass,U);
        const TCHAR* Group = Focus.Rules == 8 ? TEXT("2-4 PLAYERS   /   OR PRACTICE") : !Focus.Local[0] ? TEXT("2-4 PLAYERS   /   LAN") : Focus.Rules == 3 ? TEXT("2 PLAYERS   /   OR AI") :
            Focus.HasRivals() ? TEXT("2-4 PLAYERS   /   OR AI") : TEXT("SOLO   /   2-4 PLAYERS");
        Txt(Group,15,Parchment,Right,Top+147*U,2,true,true,true);
        const bool PartySetup = Players && Place.Rules == 7;
        const FFBParty Preview = [&] {
            FFBParty Run;
            Run.Format = S->PartyFormat;
            Run.CustomOrder = S->PartyOrder;
            return Run;
        }();
        if (PartySetup && S->PartyFormat != FBParty::Quick)
        {
            const int32 First = Preview.RoundKey(1);
            Label(FString::Printf(TEXT("%d %s    /    First up: %s"),Preview.Length(),Preview.Length()==1 ? TEXT("game") : TEXT("games"),FBParty::Name(First)),23,Cream,Left,Y+PhotoH+10*U,DX);
            Label(Preview.Tournament() ? TEXT("Win points together. The last game is worth double!") : FBParty::Rule(First),18,Parchment,Left,Y+PhotoH+42*U,DX);
        }
        else
        {
            Label(Card.Tip,23,Cream,Left,Y+PhotoH+10*U,DX);
            Label(Card.Move,18,Parchment,Left,Y+PhotoH+42*U,DX);
        }
        const bool AI = Players && Place.HasRivals();
        if (!Players)
        {
            for (const auto& Option : Mode.Places)
                Item(Option.Card.Name,TEXT("pick_place"),Option.Card.Tip).Value = Option.Card.Tag;
        }
        else if (Place.Local[0] && Place.Rules != 8) Item(AI ? TEXT("Play against AI") : TEXT("Play solo"),TEXT("pick_local"),Place.Card.Tip);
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
        if (Players)
        {
            Label(Card.Name,31,Gold,X,Y+6*U,Right-X);
            Item(TEXT("Host for friends"),TEXT("pick_host"),TEXT("One player hosts and names the room. Everyone else joins that room."));
            Item(TEXT("Join a friend"),TEXT("multiplayer"),TEXT("Choose your friend's room or enter their private code."));
            if (Place.Rules == 8)
            {
                Item(TEXT("Practice with a bot"),TEXT("pick_local"),TEXT("Race one computer runner to two flags. You can practice on your own."));
                auto& BotSkill = Item(TEXT("Bot skill"),TEXT("town_ai"),TEXT("Choose how fast the runner moves and reacts."));
                BotSkill.Value = S->AISkillName(S->TownAISkill);
                BotSkill.bAdjust = true;
            }
            if (PartySetup)
            {
                auto& Format = Item(TEXT("Playlist"),TEXT("party_format"),TEXT("Choose a cup, pick three games or practice any game. Then choose Host for friends."));
                Format.bAdjust = true;
                Format.Value = FBParty::FormatName(S->PartyFormat);
                if (S->PartyFormat == FBParty::Custom)
                {
                    const TCHAR* const Actions[] = {TEXT("party_first"),TEXT("party_second"),TEXT("party_third")};
                    const TCHAR* const Titles[] = {TEXT("First"),TEXT("Second"),TEXT("Third")};
                    for (int32 I=0; I<3; ++I)
                    {
                        auto& Row = Item(Titles[I],Actions[I],FBParty::Rule(Preview.RoundKey(I+1)));
                        Row.Value = FBParty::Name(Preview.RoundKey(I+1));
                        Row.bAdjust = true;
                    }
                }
            }
        }
        const float ListY = Y + (Players ? 64*U : 0);
        const float HRow = FMath::Min(92*U,(Height-(ListY-Y)+12*U)/MenuItems.Num()-12*U);
        for (int I=0; I<MenuItems.Num(); ++I)
        {
            auto& It = MenuItems[I];
            const float Row = ListY+I*(HRow+12*U), CY = Row+HRow*.5f;
            It.Min = {X,Row};
            It.Max = {Right,Row+HRow};
            const bool Active = I==S->SelectedItem;
            DrawRect(Active?PlateSel:IronTop,X,Row,Right-X,HRow);
            Frame(X,Row,Right-X,HRow,Active?Gold:BrassDark,Active?2*U:U);
            if (Active) Diamond(X+17*U,CY,5*U,Gold);
            Label(It.Label,Players ? 25 : 22,Active ? Gold : Cream,X+22*U,CY-14*U,(Right-X)*(It.Value.IsEmpty() ? .85f : .60f));
            if (It.bAdjust)
            {
                It.LessMin={Right-255*U,Row}; It.LessMax={Right-199*U,Row+HRow};
                It.MoreMin={Right-56*U,Row}; It.MoreMax=It.Max;
                Txt(TEXT("<"),23,Gold,Right-227*U,CY-14*U,1);
                Txt(TEXT(">"),23,Gold,Right-28*U,CY-14*U,1);
                Label(It.Value,16,Parchment,Right-49*U,CY-10*U,177*U,2);
            }
            else if (!It.Value.IsEmpty()) Label(It.Value,16,Parchment,Right-22*U,CY-10*U,(Right-X)*.31f,2);
        }
    }
    auto& Back = Item(TEXT("Back"),TEXT("back"),TEXT("Return to the previous screen."));
    Back.Min = {Right-132*U,Top+655*U};
    Back.Max = {Right,Top+709*U};
    S->SelectedItem = FMath::Clamp(S->SelectedItem,0,MenuItems.Num()-1);
    const FString Help = !Modes && !Players && Mode.Places.IsValidIndex(S->SelectedItem)
        ? TEXT("One PC each on the same network. Choose a game to host or join.") : MenuItems[S->SelectedItem].Why;
    Label(Help,18,Parchment,Left,Top+606*U,Width);
    DrawRect(A(Brass,.65f),Left,Top+647*U,Width,U);
    const float FY = Top+667*U;
    TGuardValue<float> LargerHints(Sc,U*1.18f);
    const bool Pad = S->bUsingPad;
    float HX = KeyHint(Pad?TEXT("D-pad"):Modes?TEXT("A D"):TEXT("W S"),TEXT("Move"),Left,FY,1);
    HX = KeyHint(Pad?TEXT("A"):TEXT("Enter"),TEXT("Select"),HX,FY,1);
    if (Players && MenuItems[S->SelectedItem].bAdjust)
        KeyHint(Pad?TEXT("Left / Right"):TEXT("A D"),MenuItems[S->SelectedItem].Action == "rivet" ? TEXT("Change club") : TEXT("Change skill"),HX,FY,1);
    if (S->SelectedItem == MenuItems.Num()-1) Frame(Back.Min.X,Back.Min.Y,132*U,54*U,Gold,2*U);
    KeyHint(Pad?TEXT("B"):TEXT("Esc"),TEXT("Back"),Right-120*U,FY,1);
}
