#include "FirebirdLanProbe.h"
#include "FirebirdArcadeLan.h"
#include "Firebird.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"

namespace
{
    struct FProbeState
    {
        bool bActive = false;
        FString Role, Log, Control, Want;
        FString Game = TEXT("firebird-coop"), Build = TEXT("probe"), Name = TEXT("UEProbe");
        int64 Order = 0;
        int32 Port = 27700, Max = 4, Players = 1, ControlLines = 0;
        double Started = 0.0, Seconds = 60.0, ExitAt = -1.0;
        bool bForceExit = false, bConfigured = false, bJoining = false, bDone = false, bErrLogged = false;
        FString Room;
        FDelegateHandle Handles[4];
    };
    FProbeState ProbeState;

    FString Q(const FString& V)
    {
        FString O = TEXT("\"");
        for (TCHAR C : V) { if (C == '"' || C == '\\') O.AppendChar('\\'); if (C >= 32) O.AppendChar(C); }
        return O + TEXT("\"");
    }
    void Line(const FString& Name, const FString& Json)
    {
        const FString Text = Name + TEXT(" ") + Json + LINE_TERMINATOR;
        FFileHelper::SaveStringToFile(Text, *ProbeState.Log, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
        UE_LOG(LogFirebird, Display, TEXT("FB_LANPROBE %s %s"), *Name, *Json);
    }
    void ExitSoon(double After, bool bForce)
    {
        ProbeState.ExitAt = FPlatformTime::Seconds() + After;
        ProbeState.bForceExit = bForce;
    }
    FString RoomsJson(const TArray<FFirebirdLanRoom>& Rooms)
    {
        TArray<FString> Items;
        for (const FFirebirdLanRoom& R : Rooms)
            Items.Add(FString::Printf(TEXT("{\"room\":%s,\"game\":%s,\"host\":%s,\"players\":%d,\"max_players\":%d,\"level\":%s,\"address\":%s,\"port\":%d,\"ctl\":%d,\"build\":%s,\"same_build\":%s,\"build_message\":%s}"),
                *Q(R.Room), *Q(R.Game), *Q(R.Host), R.Players, R.MaxPlayers, *Q(R.Level), *Q(R.Address), R.Port, R.Ctl, *Q(R.Build), R.bSameBuild ? TEXT("true") : TEXT("false"), *Q(R.BuildMessage)));
        return TEXT("[") + FString::Join(Items, TEXT(",")) + TEXT("]");
    }
}

void FFirebirdLanProbe::StartIfAsked(UFirebirdArcadeLan* Lan)
{
    const TCHAR* Cmd = FCommandLine::Get();
    if (!FParse::Value(Cmd, TEXT("FBLanProbe="), ProbeState.Role)) return;
    ProbeState.bActive = true;
    FParse::Value(Cmd, TEXT("FBLanLog="), ProbeState.Log);
    FParse::Value(Cmd, TEXT("FBLanControl="), ProbeState.Control);
    FParse::Value(Cmd, TEXT("FBLanRoom="), ProbeState.Want);
    FParse::Value(Cmd, TEXT("FBLanGame="), ProbeState.Game);
    FParse::Value(Cmd, TEXT("FBLanBuild="), ProbeState.Build);
    FParse::Value(Cmd, TEXT("FBLanName="), ProbeState.Name);
    FParse::Value(Cmd, TEXT("FBLanOrder="), ProbeState.Order);
    FParse::Value(Cmd, TEXT("FBLanPort="), ProbeState.Port);
    FParse::Value(Cmd, TEXT("FBLanMax="), ProbeState.Max);
    FParse::Value(Cmd, TEXT("FBLanSeconds="), ProbeState.Seconds);
    if (ProbeState.Log.IsEmpty()) ProbeState.Log = FPaths::ProjectSavedDir() / TEXT("fb-lan-probe.log");
    ProbeState.Started = FPlatformTime::Seconds();
}

void FFirebirdLanProbe::Stop()
{
    ProbeState.bActive = false;
}

void FFirebirdLanProbe::Tick(UFirebirdArcadeLan* Lan)
{
    if (!ProbeState.bActive || !Lan) return;
    const double Now = FPlatformTime::Seconds();
    if (ProbeState.ExitAt >= 0.0)
    {
        if (Now >= ProbeState.ExitAt)
        {
            Line(TEXT("PROBE_END"), FString::Printf(TEXT("{\"force\":%s}"), ProbeState.bForceExit ? TEXT("true") : TEXT("false")));
            ProbeState.bActive = false;
            if (ProbeState.bForceExit) FPlatformMisc::RequestExit(true, TEXT("FBLanProbe kill"));   // no polite close: listeners must time the room out
            else FPlatformMisc::RequestExit(false, TEXT("FBLanProbe"));
        }
        return;
    }
    if (!ProbeState.bConfigured)
    {
        ProbeState.bConfigured = true;
        Lan->Configure(ProbeState.Game, ProbeState.Build, ProbeState.Order, ProbeState.Name);
        Line(TEXT("PROBE_START"), FString::Printf(TEXT("{\"role\":%s,\"beacon_port\":%d,\"game\":%s,\"build\":%s,\"order\":%lld,\"relay\":%s}"),
            *Q(ProbeState.Role), Lan->BeaconPort, *Q(ProbeState.Game), *Q(ProbeState.Build), ProbeState.Order, *Q(Lan->RelayUrl)));
        Lan->OnGuestJoined.AddLambda([Lan](const FString& Room, const FString& Who)
        {
            ProbeState.Players++;
            Lan->UpdatePlayers(Room, ProbeState.Players);
            Line(TEXT("HOST_GUEST_JOINED"), FString::Printf(TEXT("{\"room\":%s,\"who\":%s,\"players\":%d}"), *Q(Room), *Q(Who), ProbeState.Players));
        });
        Lan->OnJoined.AddLambda([](const FString& Room, const FString& Address, int32 Port)
        {
            Line(TEXT("JOINED"), FString::Printf(TEXT("{\"room\":%s,\"address\":%s,\"port\":%d}"), *Q(Room), *Q(Address), Port));
        });
        Lan->OnJoinRefused.AddLambda([](const FString& Room, const FString& Message)
        {
            Line(TEXT("REFUSED"), FString::Printf(TEXT("{\"room\":%s,\"message\":%s}"), *Q(Room), *Q(Message)));
            if (ProbeState.Role == TEXT("join")) ExitSoon(0.3, false);
        });
        Lan->OnRoomClosed.AddLambda([](const FString& Room, const FString& Message)
        {
            Line(TEXT("ROOM_CLOSED"), FString::Printf(TEXT("{\"room\":%s,\"message\":%s,\"at\":%lld}"), *Q(Room), *Q(Message), FDateTime::UtcNow().ToUnixTimestamp() * 1000 + FDateTime::UtcNow().GetMillisecond()));
            if (ProbeState.Role == TEXT("join") && Room == ProbeState.Room) ExitSoon(0.3, false);
        });
        if (ProbeState.Role == TEXT("buildid"))
        {
            int64 Order = 0;
            const FString Id = UFirebirdArcadeLan::ComputeBuildId(&Order);
            Line(TEXT("BUILD_ID"), FString::Printf(TEXT("{\"build\":%s,\"order\":%lld}"), *Q(Id), Order));
            ExitSoon(0.1, false);
            return;
        }
        if (ProbeState.Role == TEXT("host"))
        {
            ProbeState.Room = Lan->AnnounceRoom(ProbeState.Port, ProbeState.Players, ProbeState.Max);
            const TArray<FFirebirdLanRoom> None;
            Line(TEXT("HOST_READY"), FString::Printf(TEXT("{\"room\":%s,\"error\":%s,\"port\":%d}"), *Q(ProbeState.Room), *Q(Lan->LastError), ProbeState.Port));
        }
        return;
    }
    if (Now - ProbeState.Started > ProbeState.Seconds)
    {
        Line(TEXT("PROBE_TIMEOUT"), TEXT("{}"));
        ExitSoon(0.1, false);
        return;
    }
    if (ProbeState.Role == TEXT("host"))
    {
        // the test appends commands to the control file
        TArray<FString> Lines;
        if (!ProbeState.Control.IsEmpty() && FFileHelper::LoadFileToStringArray(Lines, *ProbeState.Control))
        {
            for (int32 i = ProbeState.ControlLines; i < Lines.Num(); ++i)
            {
                const FString C = Lines[i].TrimStartAndEnd();
                if (C == TEXT("quit")) { Lan->CloseRoom(ProbeState.Room); Line(TEXT("HOST_CLOSED"), FString::Printf(TEXT("{\"room\":%s}"), *Q(ProbeState.Room))); ExitSoon(0.5, false); }
                else if (C == TEXT("kill")) { Line(TEXT("HOST_KILLED"), FString::Printf(TEXT("{\"room\":%s}"), *Q(ProbeState.Room))); ExitSoon(0.0, true); }
            }
            ProbeState.ControlLines = Lines.Num();
        }
    }
    else if (ProbeState.Role == TEXT("join"))
    {
        const TArray<FFirebirdLanRoom> Rooms = Lan->ListRooms(ProbeState.Game);
        if (!ProbeState.bErrLogged && !Lan->IsListening() && !Lan->LastError.IsEmpty())
        {
            // e.g. the Family Arcade already owns the beacon port and this game was not started through it
            ProbeState.bErrLogged = true;
            Line(TEXT("LISTEN_ERROR"), FString::Printf(TEXT("{\"error\":%s}"), *Q(Lan->LastError)));
        }
        if (!ProbeState.bJoining)
        {
            for (const FFirebirdLanRoom& R : Rooms)
            {
                if (!ProbeState.Want.IsEmpty() && R.Room != ProbeState.Want) continue;
                ProbeState.Room = R.Room;
                ProbeState.bJoining = true;
                Line(TEXT("JOIN_LIST"), FString::Printf(TEXT("{\"rooms\":%s,\"listening\":%s,\"error\":%s}"), *RoomsJson(Rooms), Lan->IsListening() ? TEXT("true") : TEXT("false"), *Q(Lan->LastError)));
                Lan->JoinRoom(R.Room);
                break;
            }
        }
    }
}
