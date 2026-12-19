#pragma once
#include "CoreMinimal.h"

struct FFBRealmGeo
{
    double Lat = 0.0;
    double Lon = 0.0;
    bool bValid = false;
};

struct FFBRealmSight
{
    bool bVisible = false;
    double Alt = 0.0;   // degrees above horizon
    double Az = 0.0;    // degrees clockwise from north (0 = N, 90 = E, 180 = S, 270 = W)
    double Dist = 0.0;  // miles along the plane
};

struct FFBRealmPoleStar
{
    bool bValid = false;
    FString Name;
    double Sep = 0.0;
    double Mag = 0.0;
};

struct FFBRealmHour
{
    bool bValid = false;
    FString Governor;
    bool bResonant = false;
    FString Nature;
    int64 Slot = 0;
    int32 Hour = 0;
    double Until = 0.0;
};

struct FFBRealmCatalogStar
{
    double Ra = 0.0;
    double Dec = 0.0;
    double Mag = 0.0;
};

struct FFBRealmDome
{
    FName Id;
    FString Name;
    FString Climate;
    FString SunMode = TEXT("clock"); // clock, fixed, ring, none
    bool bHasH = false;
    double H = 6000.0;
    double Lat = 0.0;
    double Lon = 0.0;
    double DayHours = 24.0;
};

struct FFBRealmConditions
{
    bool bValid = false;
    FName DomeId = NAME_None;
    double Lat = 0.0;
    double Lon = 0.0;
    double Unix = 0.0;
    double Year = 2026.0;
    FString Age;
    FFBRealmPoleStar Pole;
    FFBRealmHour Hour;
    FFBRealmSight Sun;
    bool bHasSun = false;
    FFBRealmSight Moon;
};

// Deterministic C++ port of True-Earth's RealmSky (realm_sky.gd / model.js / terrarium.js).
// Reads realm-core.json, world_laws.json, and firmament.json from Content/Firebird/Data/Realm/.
// Held to the 440 golden verification vectors in realm-core.json.
class FIREBIRD_API FFBRealmSky
{
public:
    static FString DefaultDataDir();
    bool LoadWorld(const FString& DataDir = FString());
    bool IsLoaded() const { return bLoaded; }

    static double Wrap360(double X);
    static double Wrap180(double X);

    FVector2D PlaneXY(double Lat, double Lon) const;
    void PlaneFrame(double Lat, double Lon, FVector2D& OutNorth, FVector2D& OutEast) const;
    double Rim() const;
    double StarHeight(double Lat) const;
    double BendHorizon(double H, double GOverride = -1.0) const;
    TOptional<double> Elevation(double D, double H, TOptional<double> RangeMi = {}, const FString& LightOverride = FString()) const;
    double AimTurn(double Ox, double Oy, double Az) const;
    FFBRealmSight PlaneSees(double ObsLat, double ObsLon, double GroundLat, double GroundLon, double H, TOptional<double> RangeMi = {}) const;

    FFBRealmGeo SunGround(double Unix) const;
    FFBRealmGeo MoonGround(double Unix) const;

    FFBRealmPoleStar PoleStar(double Year) const;
    FString Age(double Year) const;

    TArray<FName> GetDomeIds() const;
    const FFBRealmDome* GetDome() const;
    FName GetDomeId() const { return DomeId; }
    bool UseDome(FName InDomeId);

    FFBRealmGeo DomeSunGround(double Unix) const;
    double DomeSunHeight() const;
    FFBRealmSight SunSeen(double ObsLat, double ObsLon, double Unix, bool* OutHasSun = nullptr) const;
    FFBRealmSight MoonSeen(double ObsLat, double ObsLon, double Unix) const;

    FFBRealmHour HourAt(double Lon, double Unix) const;
    FFBRealmConditions Conditions(double Lat, double Lon, double Unix, TOptional<double> SlowYear = {}) const;

    FFBRealmGeo WandererGround(const FString& Body, double Unix) const;
    FFBRealmSight WandererSeen(const FString& Body, double Lat, double Lon, double Unix) const;
    FFBRealmSight StarSeen(double Lat, double Lon, double Unix, double Ra, double Dec, double Year) const;

    const TArray<FFBRealmCatalogStar>& GetCatalogStars() const { return CatalogStars; }
    const TArray<FString>& GetWandererNames() const { return WandererBodies; }

    // Runs all 440 golden checks from realm-core.json + world_laws.json domes.
    bool VerifyGoldenVectors(FString& OutSummary, int32& OutChecks, int32& OutFails);

private:
    struct FPoleStarEntry
    {
        FString Name;
        double Ra = 0.0;
        double Dec = 0.0;
        double Mag = 0.0;
    };

    static double AcoshSafe(double X);
    static double CurveDistance(double Alpha, double Y, double G);
    double RayDistance(double Alpha, double H, const FString& LightLaw) const;
    static double DaysSinceJ2000(double Unix);
    static double GMST(double N);
    static FFBRealmGeo GroundFromEcliptic(double LamDeg, double BetaDeg, double N);
    FVector2D Ecl2Eq(double LamDeg, double BetDeg) const;
    static double SepDeg(double A1, double D1, double A2, double D2);
    double ShiftDeg(double Year) const;

    bool bLoaded = false;
    FString CorePathLoaded;

    // realm-core params
    double M = 69.1;
    double SunH = 6000.0;
    double MoonH = 5556.0;
    double StarH = 5400.0;
    FString DomeShape = TEXT("vault");
    FString LightLaw = TEXT("bend");
    double GravityBend = 0.000145;
    double AirTop = 5.0;
    double VanishD = 6532.0;
    double EyeH = 0.001;
    FString AimMode = TEXT("lean");
    double AimA = 5.72;
    double AimB = 45.43;

    // precession & constellations
    double Eps = 23.4393;
    double RateDegPerYear = 50.290966 / 3600.0;
    double EclipticStepDeg = 0.1;
    TArray<FString> Ecliptic;
    TArray<FPoleStarEntry> PoleStars;

    // world laws
    TArray<FString> HourOrder;
    TMap<FString, FString> HourNatures;
    int64 AnchorHour = 6;
    FString AnchorGovernor = TEXT("Jupiter");
    FString ResonanceGovernor = TEXT("Moon");
    TMap<FName, FFBRealmDome> Domes;
    FName DomeId = FName(TEXT("realm"));

    // firmament catalogue & wanderers
    TArray<FFBRealmCatalogStar> CatalogStars;
    TArray<FString> WandererBodies;
    TMap<FString, TOptional<double>> WandererHeights;
    double EphemStart = 0.0;
    double EphemStep = 172800.0;
    TArray<TArray<double>> EphemRows;
};
