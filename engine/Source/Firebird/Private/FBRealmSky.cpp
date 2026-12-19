#include "FBRealmSky.h"
#include "Firebird.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/DateTime.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include <cmath>

namespace
{
    constexpr double FB_PI = 3.14159265358979323846;
    constexpr double FB_D2R = FB_PI / 180.0;
    constexpr double FB_R2D = 180.0 / FB_PI;
    constexpr double FB_UNIX_J2000 = 946728000.0;

    TSharedPtr<FJsonObject> ReadJsonFile(const FString& Path)
    {
        FString Raw;
        if (!FFileHelper::LoadFileToString(Raw, *Path))
        {
            UE_LOG(LogFirebird, Error, TEXT("RealmSky: cannot open %s"), *Path);
            return nullptr;
        }
        TSharedPtr<FJsonObject> Obj;
        const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
        if (!FJsonSerializer::Deserialize(Reader, Obj) || !Obj.IsValid())
        {
            UE_LOG(LogFirebird, Error, TEXT("RealmSky: failed to parse %s"), *Path);
            return nullptr;
        }
        return Obj;
    }

    int64 PosMod64(int64 A, int64 B)
    {
        const int64 R = A % B;
        return R < 0 ? R + B : R;
    }

    bool NearDouble(double A, double B, double Tol)
    {
        return std::fabs(A - B) <= Tol;
    }

    bool NearAngle(double A, double B, double Tol)
    {
        return std::fabs(FFBRealmSky::Wrap180(A - B)) <= Tol;
    }
}

FString FFBRealmSky::DefaultDataDir()
{
    return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Firebird/Data/Realm"));
}

double FFBRealmSky::Wrap360(double X)
{
    double R = std::fmod(X, 360.0);
    if (R < 0.0) R += 360.0;
    return R;
}

double FFBRealmSky::Wrap180(double X)
{
    return Wrap360(X + 180.0) - 180.0;
}

double FFBRealmSky::AcoshSafe(double X)
{
    return std::log(X + std::sqrt(FMath::Max(0.0, X * X - 1.0)));
}

bool FFBRealmSky::LoadWorld(const FString& InDataDir)
{
    const FString Dir = InDataDir.IsEmpty() ? DefaultDataDir() : InDataDir;
    const FString CorePath = FPaths::Combine(Dir, TEXT("realm-core.json"));
    const FString LawsPath = FPaths::Combine(Dir, TEXT("world_laws.json"));
    const FString FirmPath = FPaths::Combine(Dir, TEXT("firmament.json"));

    const TSharedPtr<FJsonObject> Core = ReadJsonFile(CorePath);
    const TSharedPtr<FJsonObject> Laws = ReadJsonFile(LawsPath);
    const TSharedPtr<FJsonObject> Firm = ReadJsonFile(FirmPath);
    if (!Core.IsValid() || !Laws.IsValid() || !Firm.IsValid()) return false;

    if (Core->GetStringField(TEXT("schema")) != TEXT("true-earth/realm-core/v1") ||
        Laws->GetStringField(TEXT("schema")) != TEXT("gamesos/world-laws/v1") ||
        Firm->GetStringField(TEXT("schema")) != TEXT("gamesos/firmament/v1"))
    {
        UE_LOG(LogFirebird, Error, TEXT("RealmSky: schema mismatch in %s"), *Dir);
        return false;
    }

    const TSharedPtr<FJsonObject>* ParamsObj = nullptr;
    const TSharedPtr<FJsonObject>* PrecObj = nullptr;
    if (!Core->TryGetObjectField(TEXT("params"), ParamsObj) || !Core->TryGetObjectField(TEXT("precession"), PrecObj))
        return false;

    M = (*ParamsObj)->GetNumberField(TEXT("M"));
    SunH = (*ParamsObj)->GetNumberField(TEXT("sunH"));
    MoonH = (*ParamsObj)->GetNumberField(TEXT("moonH"));
    StarH = (*ParamsObj)->GetNumberField(TEXT("starH"));
    DomeShape = (*ParamsObj)->GetStringField(TEXT("dome"));
    LightLaw = (*ParamsObj)->GetStringField(TEXT("light"));
    GravityBend = (*ParamsObj)->GetNumberField(TEXT("g"));
    AirTop = (*ParamsObj)->GetNumberField(TEXT("airTop"));
    VanishD = (*ParamsObj)->GetNumberField(TEXT("vanishD"));
    EyeH = (*ParamsObj)->GetNumberField(TEXT("eye"));
    AimMode = (*ParamsObj)->GetStringField(TEXT("aim"));
    AimA = (*ParamsObj)->GetNumberField(TEXT("aimA"));
    AimB = (*ParamsObj)->GetNumberField(TEXT("aimB"));

    Eps = (*PrecObj)->GetNumberField(TEXT("eps"));
    RateDegPerYear = (*PrecObj)->GetNumberField(TEXT("rate_deg_per_year"));
    EclipticStepDeg = Core->GetNumberField(TEXT("ecliptic_step_deg"));

    Ecliptic.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Core->TryGetArrayField(TEXT("ecliptic"), Arr))
    {
        Ecliptic.Reserve(Arr->Num());
        for (const auto& V : *Arr)
        {
            FString S;
            if (V.IsValid() && V->TryGetString(S)) Ecliptic.Add(S);
            else Ecliptic.Add(FString());
        }
    }

    PoleStars.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Core->TryGetArrayField(TEXT("pole_stars"), Arr))
    {
        PoleStars.Reserve(Arr->Num());
        for (const auto& V : *Arr)
        {
            if (const TSharedPtr<FJsonObject>* SObj = nullptr; V.IsValid() && V->TryGetObject(SObj))
            {
                FPoleStarEntry E;
                E.Name = (*SObj)->GetStringField(TEXT("name"));
                E.Ra = (*SObj)->GetNumberField(TEXT("ra"));
                E.Dec = (*SObj)->GetNumberField(TEXT("dec"));
                E.Mag = (*SObj)->GetNumberField(TEXT("mag"));
                PoleStars.Add(MoveTemp(E));
            }
        }
    }

    // world_laws.json
    const TSharedPtr<FJsonObject>* HoursObj = nullptr;
    if (!Laws->TryGetObjectField(TEXT("hours"), HoursObj)) return false;

    HourOrder.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; (*HoursObj)->TryGetArrayField(TEXT("order"), Arr))
        for (const auto& V : *Arr) HourOrder.Add(V->AsString());

    HourNatures.Reset();
    if (const TSharedPtr<FJsonObject>* NatObj = nullptr; (*HoursObj)->TryGetObjectField(TEXT("natures"), NatObj))
    {
        for (const FString& Body : HourOrder)
        {
            FString Nat;
            if ((*NatObj)->TryGetStringField(Body, Nat)) HourNatures.Add(Body, Nat);
        }
    }

    AnchorHour = static_cast<int64>(std::llround((*HoursObj)->GetNumberField(TEXT("anchor_hour"))));
    AnchorGovernor = (*HoursObj)->GetStringField(TEXT("anchor_governor"));
    if (const TSharedPtr<FJsonObject>* ResObj = nullptr; (*HoursObj)->TryGetObjectField(TEXT("resonance"), ResObj))
        ResonanceGovernor = (*ResObj)->GetStringField(TEXT("governor"));

    Domes.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Laws->TryGetArrayField(TEXT("domes"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const TSharedPtr<FJsonObject>* DObj = nullptr;
            if (!V.IsValid() || !V->TryGetObject(DObj)) continue;
            FFBRealmDome D;
            D.Id = FName(*(*DObj)->GetStringField(TEXT("id")));
            D.Name = (*DObj)->GetStringField(TEXT("name"));
            (*DObj)->TryGetStringField(TEXT("climate"), D.Climate);
            if (const TSharedPtr<FJsonObject>* SunObj = nullptr; (*DObj)->TryGetObjectField(TEXT("sun"), SunObj))
            {
                D.SunMode = (*SunObj)->GetStringField(TEXT("mode"));
                D.bHasH = (*SunObj)->TryGetNumberField(TEXT("H"), D.H);
                (*SunObj)->TryGetNumberField(TEXT("lat"), D.Lat);
                (*SunObj)->TryGetNumberField(TEXT("lon"), D.Lon);
                if (!(*SunObj)->TryGetNumberField(TEXT("day_hours"), D.DayHours)) D.DayHours = 24.0;
            }
            Domes.Add(D.Id, MoveTemp(D));
        }
    }
    if (!Domes.Contains(FName(TEXT("realm")))) return false;
    DomeId = FName(TEXT("realm"));

    // firmament.json
    CatalogStars.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Firm->TryGetArrayField(TEXT("stars"), Arr))
    {
        CatalogStars.Reserve(Arr->Num());
        for (const auto& V : *Arr)
        {
            const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
            if (V.IsValid() && V->TryGetArray(Row) && Row->Num() >= 3)
            {
                FFBRealmCatalogStar S;
                S.Ra = (*Row)[0]->AsNumber();
                S.Dec = (*Row)[1]->AsNumber();
                S.Mag = (*Row)[2]->AsNumber();
                CatalogStars.Add(S);
            }
        }
    }

    WandererBodies.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Firm->TryGetArrayField(TEXT("bodies"), Arr))
        for (const auto& V : *Arr) WandererBodies.Add(V->AsString());

    WandererHeights.Reset();
    if (const TSharedPtr<FJsonObject>* HObj = nullptr; Firm->TryGetObjectField(TEXT("heights"), HObj))
    {
        for (const FString& Body : WandererBodies)
        {
            double H = 0.0;
            if ((*HObj)->TryGetNumberField(Body, H))
                WandererHeights.Add(Body, H);
            else
                WandererHeights.Add(Body, TOptional<double>());
        }
    }

    EphemStart = Firm->GetNumberField(TEXT("start"));
    EphemStep = Firm->GetNumberField(TEXT("step"));
    EphemRows.Reset();
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; Firm->TryGetArrayField(TEXT("rows"), Arr))
    {
        EphemRows.Reserve(Arr->Num());
        for (const auto& V : *Arr)
        {
            const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
            if (V.IsValid() && V->TryGetArray(Row) && Row->Num() >= 10)
            {
                TArray<double> Nums;
                Nums.Reserve(Row->Num());
                for (const auto& N : *Row) Nums.Add(N->AsNumber());
                EphemRows.Add(MoveTemp(Nums));
            }
        }
    }

    CorePathLoaded = CorePath;
    bLoaded = true;
    return true;
}

FVector2D FFBRealmSky::PlaneXY(double Lat, double Lon) const
{
    const double R = (90.0 - Lat) * M;
    const double A = Lon * FB_D2R;
    return FVector2D(R * std::sin(A), -R * std::cos(A));
}

void FFBRealmSky::PlaneFrame(double Lat, double Lon, FVector2D& OutNorth, FVector2D& OutEast) const
{
    constexpr double E = 0.01;
    const FVector2D A = PlaneXY(Lat, Lon);
    const FVector2D B = PlaneXY(FMath::Min(Lat + E, 90.0 - 1e-6), Lon);
    const FVector2D C = PlaneXY(Lat, Lon + E);
    double Nx = B.X - A.X;
    double Ny = B.Y - A.Y;
    if (Lat + E >= 90.0)
    {
        const FVector2D Q = PlaneXY(Lat - E, Lon);
        Nx = A.X - Q.X;
        Ny = A.Y - Q.Y;
    }
    const double Ex = C.X - A.X;
    const double Ey = C.Y - A.Y;
    double Ln = std::sqrt(Nx * Nx + Ny * Ny);
    double Le = std::sqrt(Ex * Ex + Ey * Ey);
    if (Ln == 0.0) Ln = 1.0;
    if (Le == 0.0) Le = 1.0;
    OutNorth = FVector2D(Nx / Ln, Ny / Ln);
    OutEast = FVector2D(Ex / Le, Ey / Le);
}

double FFBRealmSky::Rim() const
{
    return 180.0 * M;
}

double FFBRealmSky::StarHeight(double Lat) const
{
    if (DomeShape == TEXT("flat")) return StarH;
    const double R = (90.0 - Lat) * M;
    const double Q = FMath::Min(R / (Rim() * 1.04), 1.0);
    return StarH * std::sqrt(FMath::Max(0.0, 1.0 - Q * Q));
}

double FFBRealmSky::CurveDistance(double Alpha, double Y, double G)
{
    const double C = std::cos(Alpha);
    if (Y <= 0.0 || Alpha >= FB_PI / 2.0 - 1e-9) return 0.0;
    return (C / G) * (AcoshSafe((1.0 + G * Y) / C) - AcoshSafe(1.0 / C));
}

double FFBRealmSky::BendHorizon(double H, double GOverride) const
{
    const double G = GOverride < 0.0 ? GravityBend : GOverride;
    return AcoshSafe(1.0 + G * H) / G;
}

double FFBRealmSky::RayDistance(double Alpha, double H, const FString& Law) const
{
    if (Law == TEXT("bend")) return CurveDistance(Alpha, H, GravityBend);
    const double A = FMath::Min(AirTop, H);
    return A / std::tan(Alpha) + CurveDistance(Alpha, H - A, GravityBend);
}

TOptional<double> FFBRealmSky::Elevation(double D, double H, TOptional<double> RangeMi, const FString& LightOverride) const
{
    FString Law = LightOverride.IsEmpty() ? LightLaw : LightOverride;
    if (Law == TEXT("realm")) Law = TEXT("straight");
    if (Law == TEXT("vanish")) return (std::atan2(H, D) - std::atan2(H, VanishD)) * FB_R2D;
    if (Law == TEXT("straight") || (Law == TEXT("lens") && H <= AirTop))
    {
        if (RangeMi.IsSet() && D > RangeMi.GetValue()) return {};
        return std::atan2(H, D) * FB_R2D;
    }
    if (Law == TEXT("bend") && D > BendHorizon(H)) return {};
    if (Law == TEXT("lens") && RangeMi.IsSet() && D > RangeMi.GetValue()) return {};

    double Lo = 1e-7;
    double Hi = FB_PI / 2.0 - 1e-9;
    for (int32 i = 0; i < 50; ++i)
    {
        const double Mid = (Lo + Hi) * 0.5;
        if (RayDistance(Mid, H, Law) > D) Lo = Mid;
        else Hi = Mid;
    }
    return (Lo + Hi) * 0.5 * FB_R2D;
}

double FFBRealmSky::AimTurn(double Ox, double Oy, double Az) const
{
    if (AimMode != TEXT("lean")) return Az;
    return Wrap360(Az + (AimA + AimB * std::sqrt(Ox * Ox + Oy * Oy) / 10000.0) * std::sin(Az * FB_D2R));
}

FFBRealmSight FFBRealmSky::PlaneSees(double ObsLat, double ObsLon, double GroundLat, double GroundLon, double H, TOptional<double> RangeMi) const
{
    const FVector2D O = PlaneXY(ObsLat, ObsLon);
    const FVector2D G = PlaneXY(GroundLat, GroundLon);
    const double Vx = G.X - O.X;
    const double Vy = G.Y - O.Y;
    const double D = std::sqrt(Vx * Vx + Vy * Vy);
    FVector2D Fn, Fe;
    PlaneFrame(ObsLat, ObsLon, Fn, Fe);
    const double RawAz = Wrap360(std::atan2(Vx * Fe.X + Vy * Fe.Y, Vx * Fn.X + Vy * Fn.Y) * FB_R2D);
    const double Az = AimTurn(O.X, O.Y, RawAz);
    const TOptional<double> Alt = Elevation(D, H - EyeH, RangeMi);

    FFBRealmSight Out;
    Out.bVisible = Alt.IsSet();
    Out.Alt = Alt.Get(0.0);
    Out.Az = Az;
    Out.Dist = D;
    return Out;
}

double FFBRealmSky::DaysSinceJ2000(double Unix)
{
    return (Unix - FB_UNIX_J2000) / 86400.0;
}

double FFBRealmSky::GMST(double N)
{
    return Wrap360(280.46061837 + 360.98564736629 * N);
}

FFBRealmGeo FFBRealmSky::GroundFromEcliptic(double LamDeg, double BetaDeg, double N)
{
    const double E = (23.439 - 0.0000004 * N) * FB_D2R;
    const double L = LamDeg * FB_D2R;
    const double B = BetaDeg * FB_D2R;
    const double Dec = std::asin(std::sin(B) * std::cos(E) + std::cos(B) * std::sin(E) * std::sin(L));
    const double Ra = std::atan2(std::sin(L) * std::cos(E) - std::tan(B) * std::sin(E), std::cos(L));
    return { Dec * FB_R2D, Wrap180(Ra * FB_R2D - GMST(N)), true };
}

FFBRealmGeo FFBRealmSky::SunGround(double Unix) const
{
    const double N = DaysSinceJ2000(Unix);
    const double G = Wrap360(357.528 + 0.9856003 * N) * FB_D2R;
    const double Lam = 280.460 + 0.9856474 * N + 1.915 * std::sin(G) + 0.020 * std::sin(2.0 * G);
    return GroundFromEcliptic(Wrap360(Lam), 0.0, N);
}

FFBRealmGeo FFBRealmSky::MoonGround(double Unix) const
{
    const double N = DaysSinceJ2000(Unix);
    const double Mp = Wrap360(134.963 + 13.064993 * N) * FB_D2R;
    const double Ms = Wrap360(357.529 + 0.98560028 * N) * FB_D2R;
    const double Dd = Wrap360(297.850 + 12.190749 * N) * FB_D2R;
    const double F = Wrap360(93.272 + 13.229350 * N) * FB_D2R;
    const double Lam = 218.316 + 13.176396 * N + 6.289 * std::sin(Mp) + 1.274 * std::sin(2.0 * Dd - Mp)
        + 0.658 * std::sin(2.0 * Dd) - 0.186 * std::sin(Ms) - 0.114 * std::sin(2.0 * F);
    const double Beta = 5.128 * std::sin(F);
    return GroundFromEcliptic(Wrap360(Lam), Beta, N);
}

FVector2D FFBRealmSky::Ecl2Eq(double LamDeg, double BetDeg) const
{
    const double Se = std::sin(Eps * FB_D2R);
    const double Ce = std::cos(Eps * FB_D2R);
    const double L = LamDeg * FB_D2R;
    const double B = BetDeg * FB_D2R;
    const double D = std::asin(FMath::Clamp(std::sin(B) * Ce + std::cos(B) * Se * std::sin(L), -1.0, 1.0));
    const double A = std::atan2(std::sin(L) * Ce - std::tan(B) * Se, std::cos(L));
    return FVector2D(Wrap360(A * FB_R2D), D * FB_R2D);
}

double FFBRealmSky::SepDeg(double A1, double D1, double A2, double D2)
{
    const double C = std::sin(D1 * FB_D2R) * std::sin(D2 * FB_D2R)
        + std::cos(D1 * FB_D2R) * std::cos(D2 * FB_D2R) * std::cos((A1 - A2) * FB_D2R);
    return std::acos(FMath::Clamp(C, -1.0, 1.0)) * FB_R2D;
}

double FFBRealmSky::ShiftDeg(double Year) const
{
    return RateDegPerYear * (Year - 2000.0);
}

FFBRealmPoleStar FFBRealmSky::PoleStar(double Year) const
{
    const FVector2D Pole = Ecl2Eq(90.0 - ShiftDeg(Year), 90.0 - Eps);
    FFBRealmPoleStar Best;
    for (const FPoleStarEntry& S : PoleStars)
    {
        if (S.Mag > 3.8) continue;
        const double D = SepDeg(S.Ra, S.Dec, Pole.X, Pole.Y);
        if (D < 5.0 && (!Best.bValid || D + S.Mag * 0.4 < Best.Sep + Best.Mag * 0.4))
        {
            Best.bValid = true;
            Best.Name = S.Name;
            Best.Sep = D;
            Best.Mag = S.Mag;
        }
    }
    return Best;
}

FString FFBRealmSky::Age(double Year) const
{
    if (Ecliptic.IsEmpty()) return FString();
    const int64 Idx = static_cast<int64>(std::llround(Wrap360(-ShiftDeg(Year)) / EclipticStepDeg)) % Ecliptic.Num();
    return Ecliptic[static_cast<int32>(Idx < 0 ? Idx + Ecliptic.Num() : Idx)];
}

TArray<FName> FFBRealmSky::GetDomeIds() const
{
    TArray<FName> Ids;
    Domes.GetKeys(Ids);
    return Ids;
}

const FFBRealmDome* FFBRealmSky::GetDome() const
{
    return Domes.Find(DomeId);
}

bool FFBRealmSky::UseDome(FName InDomeId)
{
    if (!Domes.Contains(InDomeId))
    {
        UE_LOG(LogFirebird, Warning, TEXT("RealmSky: unknown dome '%s'"), *InDomeId.ToString());
        return false;
    }
    DomeId = InDomeId;
    return true;
}

FFBRealmGeo FFBRealmSky::DomeSunGround(double Unix) const
{
    const FFBRealmDome* D = GetDome();
    const FString Mode = D ? D->SunMode : TEXT("clock");
    if (Mode == TEXT("none")) return {};
    if (Mode == TEXT("fixed")) return { D->Lat, D->Lon, true };
    if (Mode == TEXT("ring"))
    {
        const double DaySec = D->DayHours * 3600.0;
        double Rem = std::fmod(Unix, DaySec);
        if (Rem < 0.0) Rem += DaySec;
        return { D->Lat, Wrap180(-360.0 * Rem / DaySec + 180.0), true };
    }
    return SunGround(Unix);
}

double FFBRealmSky::DomeSunHeight() const
{
    const FFBRealmDome* D = GetDome();
    return (D && D->bHasH) ? D->H : SunH;
}

FFBRealmSight FFBRealmSky::SunSeen(double ObsLat, double ObsLon, double Unix, bool* OutHasSun) const
{
    if (!bLoaded || !FMath::IsFinite(Unix))
    {
        if (OutHasSun) *OutHasSun = false;
        return {};
    }
    const FFBRealmGeo G = DomeSunGround(Unix);
    if (!G.bValid)
    {
        if (OutHasSun) *OutHasSun = false;
        return {};
    }
    if (OutHasSun) *OutHasSun = true;
    return PlaneSees(ObsLat, ObsLon, G.Lat, G.Lon, DomeSunHeight());
}

FFBRealmSight FFBRealmSky::MoonSeen(double ObsLat, double ObsLon, double Unix) const
{
    if (!bLoaded || !FMath::IsFinite(Unix)) return {};
    const FFBRealmGeo G = MoonGround(Unix);
    return PlaneSees(ObsLat, ObsLon, G.Lat, G.Lon, MoonH);
}

FFBRealmHour FFBRealmSky::HourAt(double Lon, double Unix) const
{
    FFBRealmHour Out;
    if (!bLoaded || HourOrder.IsEmpty() || !FMath::IsFinite(Unix) || !FMath::IsFinite(Lon) || std::fabs(Lon) > 180.0)
        return Out;
    const double Local = Unix + Lon * 240.0;
    const int64 Slot = static_cast<int64>(std::floor(Local / 3600.0));
    const int32 AnchorIdx = HourOrder.IndexOfByKey(AnchorGovernor);
    const int32 Idx = static_cast<int32>(PosMod64(Slot - AnchorHour + AnchorIdx, HourOrder.Num()));
    Out.bValid = true;
    Out.Governor = HourOrder[Idx];
    Out.bResonant = Out.Governor == ResonanceGovernor;
    Out.Nature = HourNatures.FindRef(Out.Governor);
    Out.Slot = Slot;
    Out.Hour = static_cast<int32>(PosMod64(Slot, 24));
    Out.Until = static_cast<double>(Slot + 1) * 3600.0 - Lon * 240.0;
    return Out;
}

FFBRealmConditions FFBRealmSky::Conditions(double Lat, double Lon, double Unix, TOptional<double> SlowYear) const
{
    FFBRealmConditions C;
    if (!bLoaded || !FMath::IsFinite(Lat) || std::fabs(Lat) > 90.0) return C;
    const FFBRealmHour H = HourAt(Lon, Unix);
    if (!H.bValid) return C;
    const double Year = SlowYear.IsSet()
        ? SlowYear.GetValue()
        : static_cast<double>(FDateTime::FromUnixTimestamp(static_cast<int64>(std::floor(Unix))).GetYear());
    C.bValid = true;
    C.DomeId = DomeId;
    C.Lat = Lat;
    C.Lon = Lon;
    C.Unix = Unix;
    C.Year = Year;
    C.Age = Age(Year);
    C.Pole = PoleStar(Year);
    C.Hour = H;
    C.Sun = SunSeen(Lat, Lon, Unix, &C.bHasSun);
    C.Moon = MoonSeen(Lat, Lon, Unix);
    return C;
}

FFBRealmGeo FFBRealmSky::WandererGround(const FString& Body, double Unix) const
{
    if (!bLoaded || EphemRows.Num() < 2 || !FMath::IsFinite(Unix)) return {};
    const int32 BodyIdx = WandererBodies.IndexOfByKey(Body);
    if (BodyIdx < 0) return {};
    const int32 Col = BodyIdx * 2;
    const double Step = (Unix - EphemStart) / EphemStep;
    const int32 Last = EphemRows.Num() - 1;
    if (Step < 0.0 || Step > Last) return {};
    const int32 I = FMath::Min(static_cast<int32>(std::floor(Step)), Last - 1);
    const double T = Step - static_cast<double>(I);
    const TArray<double>& A = EphemRows[I];
    const TArray<double>& B = EphemRows[I + 1];
    const double Ra = A[Col] + Wrap180(B[Col] - A[Col]) * T;
    const double Lat = A[Col + 1] + (B[Col + 1] - A[Col + 1]) * T;
    return { Lat, Wrap180(Ra - GMST(DaysSinceJ2000(Unix))), true };
}

FFBRealmSight FFBRealmSky::WandererSeen(const FString& Body, double Lat, double Lon, double Unix) const
{
    const FFBRealmGeo G = WandererGround(Body, Unix);
    if (!G.bValid) return {};
    const TOptional<double>* FoundH = WandererHeights.Find(Body);
    const double H = (FoundH && FoundH->IsSet()) ? FoundH->GetValue() : StarHeight(G.Lat);
    return PlaneSees(Lat, Lon, G.Lat, G.Lon, H);
}

FFBRealmSight FFBRealmSky::StarSeen(double Lat, double Lon, double Unix, double Ra, double Dec, double Year) const
{
    if (!bLoaded || !FMath::IsFinite(Unix) || !FMath::IsFinite(Year)) return {};
    const double A = Ra * FB_D2R;
    const double D = Dec * FB_D2R;
    const double Se = std::sin(Eps * FB_D2R);
    const double Ce = std::cos(Eps * FB_D2R);
    const double L = std::atan2(std::sin(A) * Ce + std::tan(D) * Se, std::cos(A)) * FB_R2D;
    const double B = std::asin(FMath::Clamp(std::sin(D) * Ce - std::cos(D) * Se * std::sin(A), -1.0, 1.0)) * FB_R2D;
    const FVector2D Eq = Ecl2Eq(L + ShiftDeg(Year), B);
    return PlaneSees(Lat, Lon, Eq.Y, Wrap180(Eq.X - GMST(DaysSinceJ2000(Unix))), StarHeight(Eq.Y));
}

bool FFBRealmSky::VerifyGoldenVectors(FString& OutSummary, int32& OutChecks, int32& OutFails)
{
    OutChecks = 0;
    OutFails = 0;
    TArray<FString> FailLines;

    auto Check = [&](bool bOk, const FString& What)
    {
        ++OutChecks;
        if (!bOk)
        {
            ++OutFails;
            if (FailLines.Num() < 20) FailLines.Add(FString::Printf(TEXT("FAIL %s"), *What));
        }
    };

    const bool bLoadOk = bLoaded || LoadWorld();
    Check(bLoadOk, TEXT("realm-core.json and world_laws.json load"));
    if (!bLoadOk)
    {
        OutSummary = TEXT("RealmSky failed to load data files");
        return false;
    }

    const TSharedPtr<FJsonObject> Core = ReadJsonFile(CorePathLoaded);
    const TSharedPtr<FJsonObject>* GoldenPtr = nullptr;
    if (!Core.IsValid() || !Core->TryGetObjectField(TEXT("golden"), GoldenPtr))
    {
        Check(false, TEXT("golden section present in realm-core.json"));
        OutSummary = TEXT("Missing golden section");
        return false;
    }
    const TSharedPtr<FJsonObject>& G = *GoldenPtr;

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("plane_xy"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const FVector2D Got = PlaneXY(O->GetNumberField(TEXT("lat")), O->GetNumberField(TEXT("lon")));
            Check(NearDouble(Got.X, O->GetNumberField(TEXT("x")), 1e-6) && NearDouble(Got.Y, O->GetNumberField(TEXT("y")), 1e-6),
                FString::Printf(TEXT("plane_xy %s"), *O->GetStringField(TEXT("name"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("elevation"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const TOptional<double> Got = Elevation(O->GetNumberField(TEXT("d")), O->GetNumberField(TEXT("H")), {}, O->GetStringField(TEXT("light")));
            const TSharedPtr<FJsonValue> WantVal = O->TryGetField(TEXT("alt"));
            const bool bWantNull = !WantVal.IsValid() || WantVal->IsNull();
            const bool bOk = bWantNull ? !Got.IsSet() : (Got.IsSet() && NearDouble(Got.GetValue(), WantVal->AsNumber(), 1e-6));
            Check(bOk, FString::Printf(TEXT("elevation %s d=%.1f H=%.1f"), *O->GetStringField(TEXT("light")), O->GetNumberField(TEXT("d")), O->GetNumberField(TEXT("H"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("aim_turn"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const double Got = AimTurn(O->GetNumberField(TEXT("ox")), O->GetNumberField(TEXT("oy")), O->GetNumberField(TEXT("az")));
            Check(NearAngle(Got, O->GetNumberField(TEXT("out")), 1e-6),
                FString::Printf(TEXT("aim_turn %.1f,%.1f az %.1f"), O->GetNumberField(TEXT("ox")), O->GetNumberField(TEXT("oy")), O->GetNumberField(TEXT("az"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("star_height"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const double Got = StarHeight(O->GetNumberField(TEXT("lat")));
            Check(NearDouble(Got, O->GetNumberField(TEXT("H")), 1e-6),
                FString::Printf(TEXT("star_height %.1f"), O->GetNumberField(TEXT("lat"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("plane_sees"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const auto& Obs = O->GetArrayField(TEXT("obs"));
            const auto& Grd = O->GetArrayField(TEXT("ground"));
            const FFBRealmSight Got = PlaneSees(Obs[0]->AsNumber(), Obs[1]->AsNumber(), Grd[0]->AsNumber(), Grd[1]->AsNumber(), O->GetNumberField(TEXT("H")));
            const TSharedPtr<FJsonValue> WantAlt = O->TryGetField(TEXT("alt"));
            const bool bWantNull = !WantAlt.IsValid() || WantAlt->IsNull();
            const bool bAltOk = bWantNull ? !Got.bVisible : (Got.bVisible && NearDouble(Got.Alt, WantAlt->AsNumber(), 1e-6));
            const bool bOk = bAltOk && NearAngle(Got.Az, O->GetNumberField(TEXT("az")), 1e-6) && NearDouble(Got.Dist, O->GetNumberField(TEXT("d")), 1e-6);
            Check(bOk, FString::Printf(TEXT("plane_sees H=%.0f"), O->GetNumberField(TEXT("H"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("pole_star"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const FFBRealmPoleStar Got = PoleStar(O->GetNumberField(TEXT("year")));
            const TSharedPtr<FJsonValue> WantName = O->TryGetField(TEXT("name"));
            const TSharedPtr<FJsonValue> WantSep = O->TryGetField(TEXT("sep"));
            const bool bWantNull = !WantName.IsValid() || WantName->IsNull();
            const bool bNameOk = bWantNull ? !Got.bValid : (Got.bValid && Got.Name == WantName->AsString());
            const bool bSepOk = !WantSep.IsValid() || WantSep->IsNull() || (Got.bValid && NearDouble(Got.Sep, WantSep->AsNumber(), 1e-6));
            Check(bNameOk && bSepOk, FString::Printf(TEXT("pole_star %.0f"), O->GetNumberField(TEXT("year"))));
        }
    }

    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("age"), Arr))
    {
        int32 AgeMiss = 0;
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            const TSharedPtr<FJsonValue> WantId = O->TryGetField(TEXT("id"));
            const FString Want = (!WantId.IsValid() || WantId->IsNull()) ? FString() : WantId->AsString();
            if (Age(O->GetNumberField(TEXT("year"))) != Want) ++AgeMiss;
        }
        Check(AgeMiss == 0, FString::Printf(TEXT("age: %d of %d differ"), AgeMiss, Arr->Num()));
    }

    double WorstSun = 0.0, WorstMoon = 0.0;
    if (const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr; G->TryGetArrayField(TEXT("ground"), Arr))
    {
        for (const auto& V : *Arr)
        {
            const auto& O = V->AsObject();
            FDateTime Dt;
            FDateTime::ParseIso8601(*O->GetStringField(TEXT("iso")), Dt);
            const double Unix = static_cast<double>(Dt.ToUnixTimestamp());
            const FString Body = O->GetStringField(TEXT("body"));
            const FFBRealmGeo Got = (Body == TEXT("Sun")) ? SunGround(Unix) : MoonGround(Unix);
            const double Off = FMath::Max(std::fabs(Got.Lat - O->GetNumberField(TEXT("lat"))),
                std::fabs(Wrap180(Got.Lon - O->GetNumberField(TEXT("lon")))));
            if (Body == TEXT("Sun")) WorstSun = FMath::Max(WorstSun, Off);
            else WorstMoon = FMath::Max(WorstMoon, Off);
        }
    }
    Check(WorstSun < 0.1, FString::Printf(TEXT("sun ground worst %.4f deg"), WorstSun));
    Check(WorstMoon < 1.5, FString::Printf(TEXT("moon ground worst %.3f deg"), WorstMoon));

    // Domes verification (matches test_realm_sky.gd)
    const FName SavedDome = DomeId;
    Check(Domes.Num() >= 12, TEXT("twelve domes load"));
    FDateTime NoonDt;
    FDateTime::ParseIso8601(TEXT("2026-06-21T18:00:00Z"), NoonDt);
    const double NoonIsh = static_cast<double>(NoonDt.ToUnixTimestamp());

    UseDome(FName(TEXT("cimmerian")));
    bool bHasSun = true;
    SunSeen(40.0, -105.0, NoonIsh, &bHasSun);
    Check(!bHasSun, TEXT("cimmerian dome has no sun"));

    UseDome(FName(TEXT("muspell")));
    int32 Up = 0;
    for (int32 H = 0; H < 24; ++H)
    {
        const FFBRealmSight S = SunSeen(10.0, 30.0, NoonIsh + H * 3600.0);
        if (S.bVisible && S.Alt > 0.0) ++Up;
    }
    Check(Up == 24, FString::Printf(TEXT("muspell sun never leaves (%d/24)"), Up));

    UseDome(FName(TEXT("ogygia")));
    Up = 0;
    for (int32 H = 0; H < 24; ++H)
    {
        const FFBRealmSight S = SunSeen(60.0, 0.0, NoonIsh + H * 3600.0);
        if (S.bVisible && S.Alt > 0.0) ++Up;
    }
    Check(Up >= 23, FString::Printf(TEXT("ogygia sun hidden < 1h (%d/24)"), Up));

    UseDome(FName(TEXT("realm")));
    FDateTime FcDt;
    FDateTime::ParseIso8601(TEXT("2026-06-21T19:00:00Z"), FcDt);
    const FFBRealmSight Fc = SunSeen(40.585, -105.084, static_cast<double>(FcDt.ToUnixTimestamp()));
    Check(Fc.bVisible && Fc.Alt > 40.0, FString::Printf(TEXT("Fort Collins summer midday sun (%.2f deg)"), Fc.Alt));
    UseDome(SavedDome);

    OutSummary = FString::Printf(TEXT("%d checks, %d failed (sun worst %.4f deg, moon worst %.3f deg)"),
        OutChecks, OutFails, WorstSun, WorstMoon);
    if (!FailLines.IsEmpty())
    {
        OutSummary += TEXT("\n") + FString::Join(FailLines, TEXT("\n"));
    }
    return OutFails == 0;
}
