#include "FirebirdAutomation.h"
#include "FirebirdSession.h"
#include "FirebirdCharacter.h"
#include "FirebirdArcadeLan.h"
#include "FBHall.h"
#include "EngineUtils.h"
#include "Hollow.h"
#include "Misc/CommandLine.h"

// Two local processes, real menu actions, LAN discovery and replicated results.
// The host places the players for each test. These are fixtures, not human play.
void UFirebirdAutomation::TickFriends(AFirebirdCharacter* P)
{
    const bool Guest = FParse::Param(FCommandLine::Get(), TEXT("FBGuest"));
    const bool Practice = FParse::Param(FCommandLine::Get(), TEXT("FBFlagsBot"));
    const bool Defense = FParse::Param(FCommandLine::Get(), TEXT("FBBase"));
    const FString Key = Defense ? TEXT("defense") : TEXT("party");
    if (TotalT > 150.f) { Proof(TEXT("timeout"),false,FString::FromInt(Stage)); Finish(); return; }
    auto* Hall = AFBHall::Get(GetWorld());
    if (!Hall)
    {
        auto* S = UFirebirdSession::Get(P);
        if (!S || TotalT < 1.f || S->Mode != EFirebirdSessionMode::Menu) return;
        if (Stage == 0)
        {
            S->Activate("pick_game");
            S->SelectedItem = 0;
            S->Activate("pick_mode");
            S->SelectedItem = Practice ? 1 : Defense ? 4 : 0;
            Next(1);
        }
        else if (Stage == 1 && StageT > .8f) { Shot(TEXT("01-games")); Next(11); }
        else if (Stage == 11 && StageT > .15f) { S->Activate("pick_place"); Next(2); }
        else if (Stage == 2 && StageT > .7f) { Shot(TEXT("02-players")); Next(12); }
        else if (Stage == 12 && StageT > .15f)
        {
            if (Practice)
            {
                S->TownAISkill = FParse::Param(FCommandLine::Get(),TEXT("FBChampion")) ? 4 : 1;
                S->Activate("pick_local");
            }
            else S->Activate(Guest ? "multiplayer" : "pick_host");
            Next(3);
        }
        else if (Stage == 3 && StageT > .5f)
        {
            if (!Guest) { S->RoomName = TEXT("Sun Squad"); S->Activate("start_room"); Next(4); return; }
            for (const auto& Room : S->Rooms())
                if (Room.Activity == Key && Room.Host == TEXT("Sun Squad") && Room.bSameBuild)
                {
                    S->Activate("join",Room.Room);
                    Next(4);
                    return;
                }
        }
        return;
    }
    const auto& T = Hall->Together;
    if (Hall->bWaiting || !Hall->Wave) return;
    if (Practice)
    {
        if (Stage == 0)
        {
            Proof(TEXT("practice"),Hall->Rival && T.Room == EFBGame::Flags && T.Members==3 &&
                Hall->RivalSkill == (FParse::Param(FCommandLine::Get(),TEXT("FBChampion")) ? 4 : 1),
                UFirebirdSession::AISkillName(Hall->RivalSkill));
            Next(1);
        }
        if (Hall->Rival) AimAt(P,Hall->Rival->GetActorLocation());
        if (Stage == 1 && T.MoonRunner == 1)
        {
            Proof(TEXT("bot_pickup"),true,TEXT("P2 reached Sun on foot"));
            Shot(TEXT("03-runner"));
            Next(2);
        }
        if (Hall->Winner>=0 || T.MoonGoals>=2 || StageT > 60.f)
        {
            Proof(TEXT("bot_scores"),Stage==2 && T.MoonGoals==2 && Hall->Winner==2,
                FString::Printf(TEXT("Sun %d Moon %d, winner %d"),T.SunGoals,T.MoonGoals,Hall->Winner));
            Shot(TEXT("04-bot-finish"));
            Finish();
        }
        return;
    }
    if (Stage == 0)
    {
        Proof(TEXT("room"), T.Room == (Defense ? EFBGame::Defense : EFBGame::Party), FBTogether::Title(T.Room));
        Next(1);
    }
    if (Stage == 8)
    {
        if (Hall->Winner >= 0)
        {
            if (Hall->Party.Votes(3)==2 && !Shots.Contains(TEXT("09-ballot")))
            {
                Proof(TEXT("ballot"), Hall->Party.Votes(1)==0,TEXT("two players changed to the surprise round"));
                Shot(TEXT("09-ballot"));
            }
            return;
        }
        if (Hall->Countdown || T.Game != EFBGame::Festival || StageT < 13.f) return;
        Proof(TEXT("next_game"),Hall->Party.Key==FBParty::Lantern && T.Members==3 && P->HallScore==0,
            FBParty::Name(Hall->Party.Key));
        P->Server_PartyPress(Hall->Party.Serial,2,Hall->Party.Beat());
        Next(9);
        return;
    }
    if (Stage == 9)
    {
        if (StageT > .6f && !Shots.Contains(TEXT("10-lantern"))) Shot(TEXT("10-lantern"));
        if (Hall->Party.Points[0] && Hall->Party.Points[1])
        {
            Proof(TEXT("new_scores"), Hall->Party.Points[0]==1 && Hall->Party.Points[1]==1, TEXT("both banked one point"));
            Finish();
        }
        return;
    }
    if (Hall->Winner >= 0)
    {
        Proof(TEXT("result"), Defense ? Hall->Winner == 5 && T.Core == 0 :
            T.Round == 3 && T.Caught == 3 && Hall->Winner == 1, FString::FromInt(Hall->Winner));
        Shot(TEXT("08-result"));
        if (Defense) Finish();
        else
        {
            P->Server_PartyPress(Hall->Party.Serial,1,0);
            P->Server_PartyPress(Hall->Party.Serial,3,0);
            Next(8);
        }
        return;
    }
    if (Defense)
    {
        if (Stage == 1 && StageT > 2.f)
        {
            AimAt(P,FBTogether::Base());
            Shot(TEXT("03-defense"));
            Next(2);
        }
        if (T.Core < 100 && Stage == 2) { Proof(TEXT("breach"),true,FString::FromInt(T.Core)); Next(3); }
        return; // An unattended base must eventually fall.
    }
    if (T.Game == EFBGame::Flags && Hall->Countdown == 0)
    {
        if (!Guest && Stage == 1 && StageT > .25f)
        {
            P->SetActorLocation(FBTogether::Flag(false) + FVector(645,10,0));
            AimAt(P,FBTogether::Flag(false) + FVector(0,0,30));
        }
        if (Stage == 1 && StageT > 1.5f)
        {
            Shot(TEXT("03-flags"));
            Next(2);
        }
        if (!Guest && Stage == 2 && StageT > .6f) P->SetActorLocation(FBTogether::Flag(false) + FVector(145,0,0));
        if (Stage == 2 && T.SunRunner == 0) { Proof(TEXT("pickup"),true,TEXT("Sun stole Moon")); Next(3); }
        if (!Guest && Stage == 3)
        {
            AimAt(P, FBTogether::Flag(true) + FVector(0,0,50));
            if (StageT > .45f && !Shots.Contains(TEXT("03-home"))) Shot(TEXT("03-home"));
            if (StageT > 1.2f) P->SetActorLocation(FBTogether::Flag(true));
        }
        return;
    }
    if (T.Game == EFBGame::Hide)
    {
        if (Stage == 3 && T.HeadStart > 0)
        {
            Proof(TEXT("flag_point"),P->HallScore == (Guest ? 0 : 1),FString::FromInt(P->HallScore));
            Shot(TEXT("04-head-start")); Next(4);
        }
        if (Stage == 4 && T.HeadStart == 0)
        {
            if (!Guest)
            {
                P->SetActorLocation(FBTogether::Flag(false) + FVector(750,-40,0));
                AimAt(P,FBTogether::Flag(false) + FVector(0,-245,40));
            }
            Next(5);
        }
        if (!Guest && Stage == 5 && StageT < .4f) AimAt(P,FBTogether::Flag(false) + FVector(0,-245,40));
        if (Stage == 5 && StageT > .4f && !Shots.Contains(TEXT("05-hide"))) Shot(TEXT("05-hide"));
        if (!Guest && Stage == 5 && StageT > 1.f && Hall->Countdown == 0)
        {
            P->SetActorLocation(FBTogether::Flag(false) + FVector(445,-140,0));
            AimAt(P, FBTogether::Flag(false) + FVector(0,-245,40));
        }
    }
    if (T.Game == EFBGame::Infection)
    {
        if (Stage == 5 && T.HeadStart > 0)
        {
            Proof(TEXT("seeker_point"),P->HallScore == (Guest ? 0 : 2),FString::FromInt(P->HallScore));
            Next(6);
        }
        if (Stage == 6 && !T.HeadStart)
        {
            if (!Guest) P->SetActorLocation(FBTogether::Flag(false) + FVector(315,-410,0));
            Next(7);
        }
        if (!Guest && Stage == 7 && StageT < .4f) AimAt(P,FBTogether::Flag(false) + FVector(0,-245,40));
        if (Stage == 7 && StageT > .5f && !Shots.Contains(TEXT("06-infection"))) Shot(TEXT("06-infection"));
        if (!Guest && Stage == 7 && StageT > 1.f) P->SetActorLocation(FBTogether::Flag(false) + FVector(120,-235,0));
    }
}
