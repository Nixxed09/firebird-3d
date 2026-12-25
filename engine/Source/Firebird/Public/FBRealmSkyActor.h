#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBRealmSky.h"
#include "FBRealmSkyActor.generated.h"

class ADirectionalLight;
class ASkyLight;
class ASkyAtmosphere;
class AExponentialHeightFog;
class APostProcessVolume;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;

// Single-source lighting keyframe loaded from Content/Firebird/Data/Realm/sky-lighting.v1.json
// (shared 1:1 across Unreal 5.8, Godot 4.7, and Three.js / Web via GamesOS lila-foundation).
struct FFBSkyLightingStop
{
    FString Id;
    float SunAltDeg = 0.f;
    float SunIntensityNorm = 0.f;
    FLinearColor SunColor = FLinearColor::White;
    float SunVolumetric = 1.f;
    float SkyIntensity = 0.5f;
    FLinearColor SkyLuminance = FLinearColor::White;
    FLinearColor Zenith = FLinearColor(0.2f, 0.3f, 0.5f);
    FLinearColor Horizon = FLinearColor(0.6f, 0.7f, 0.8f);
    float FogDensity = 0.008f;
    FLinearColor FogColor = FLinearColor(0.2f, 0.2f, 0.2f);
    float VolumetricExtinction = 1.0f;
    float ExposureBias = 0.35f;
    FLinearColor GradeGain = FLinearColor::White;
    float StarOpacity = 0.f;
};

struct FFBSkyDomeMod
{
    float SunScale = 1.f;
    float SkyScale = 1.f;
    float FogScale = 1.f;
    FLinearColor SunTint = FLinearColor::White;
};

struct FFBSkyLightingEval
{
    bool bSunActive = false;
    bool bMoonActive = false;
    bool bLampsLit = false;
    float SunAltDeg = -12.f;
    FRotator PrimaryRot = FRotator(-45.f, 0.f, 0.f);
    FLinearColor PrimaryColor = FLinearColor::White;
    float PrimaryIntensity = 1.f;
    float PrimaryVolumetric = 1.f;
    float SkyIntensity = 0.5f;
    FLinearColor SkyLuminance = FLinearColor::White;
    float FogDensity = 0.006f;
    FLinearColor FogColor = FLinearColor(0.2f, 0.2f, 0.2f);
    float VolumetricExtinction = 1.0f;
    float ExposureBias = 0.30f;
    FLinearColor GradeGain = FLinearColor::White;
    float StarOpacity = 0.f;
    float SkyBounceIntensity = 0.f;
    FLinearColor SkyBounceColor = FLinearColor::White;
};

// Drives Ashgate's live sky, directional sun/moon lighting, atmosphere, fog, lanterns,
// skylight aperture bounce, post-process film grade, and overhead projected firmament
// stars/wanderers directly from True-Earth's FFBRealmSky + sky-lighting.v1.json.
// Replicates DomeId + UnixTime + TimeScale so host and LAN guests share one exact sky.
UCLASS()
class FIREBIRD_API AFBRealmSkyActor : public AActor
{
    GENERATED_BODY()
public:
    AFBRealmSkyActor();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    static AFBRealmSkyActor* Get(UWorld* World);
    static double CanonicalHourToLocalSolar(FName HourName);

    UFUNCTION(BlueprintCallable, Category = "Firebird|RealmSky")
    static FString RunGoldenSelfTest();

    // Sets dome and local solar hour (0..24) on canonical anchor date at ObsLat/ObsLon and applies immediately.
    void SetDomeAndLocalHour(FName InDomeId, double LocalHour);
    void SetClock(FName InDomeId, double InUnixTime, float InTimeScale = 0.f);
    void ApplySky();

    const FFBRealmConditions& GetLastConditions() const { return LastConditions; }
    const FFBSkyLightingEval& GetLastLighting() const { return LastEval; }
    bool IsNight() const { return !LastEval.bSunActive; }
    bool AreLampsLit() const { return LastEval.bLampsLit; }

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    FName DomeId = FName(TEXT("realm"));

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double ObsLat = 40.585;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double ObsLon = -105.084;

    // Default: Autumn Equinox 2026-09-22 ~13:00 local solar time at Ashgate (lon -105.084 -> +7h UTC)
    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double UnixTime = 1790107220.0;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    float TimeScale = 0.f;

    UPROPERTY(EditAnywhere)
    float VaultRadiusCm = 36000.f;

private:
    UFUNCTION()
    void OnRep_Clock();

    void LoadLightingTable();
    FFBSkyLightingEval EvaluateLighting(const FFBRealmConditions& Cond) const;
    void EnsureSceneLights();
    void BuildProjectionComponents();
    void UpdateProjectionVault(const FFBRealmConditions& Cond, float StarOpacity);
    void UpdateLanterns(bool bLit);
    void TickCandleFlicker(float DeltaSeconds);
    void UpdateSkyBounceLights(const FFBSkyLightingEval& Eval);
    static FVector AltAzToWorldDir(double AltDeg, double AzDeg);
    static FRotator AltAzToLightRotation(double AltDeg, double AzDeg);

    FFBRealmSky Sky;
    FFBRealmConditions LastConditions;
    FFBSkyLightingEval LastEval;
    float LiveAccum = 0.f;
    float FlickerTime = 0.f;
    TMap<TWeakObjectPtr<UPointLightComponent>, float> LanternBaseIntensity;

    // Loaded from Content/Firebird/Data/Realm/sky-lighting.v1.json
    bool bLightingTableLoaded = false;
    double AnchorUtc = 1790035200.0; // 2026-09-22T00:00:00Z
    float LampsOnBelowSunAltDeg = 11.5f;
    float SunVisibleMinAltDeg = 0.4f;
    float SunShadowMinAltDeg = 6.5f;
    FLinearColor MoonColor = FLinearColor(0.76f, 0.84f, 0.96f);
    float MoonIntensityNorm = 0.105f;
    float MoonMinAltDeg = 18.0f;
    float MoonVolumetric = 2.1f;
    FLinearColor StarlightColor = FLinearColor(0.46f, 0.56f, 0.78f);
    float StarlightIntensityNorm = 0.032f;
    float StarlightPitchDeg = -48.f;
    float StarlightYawDeg = 35.f;
    float StarlightVolumetric = 1.1f;
    FLinearColor CandleColor = FLinearColor(1.0f, 0.42f, 0.12f);
    float CandleMaxIntensity = 18.0f;
    float CandleSourceRadiusCm = 24.0f;
    float FilmSaturation = 0.42f;
    float FilmContrast = 1.12f;
    float FilmBloom = 0.28f;
    float FilmVignette = 0.36f;
    float FilmLocalShadow = 0.72f;
    float FilmLocalHighlight = 0.86f;
    float UeDirectionalMaxLux = 8.8f;
    float UeSkyLightScale = 1.0f;
    float UeFogDensityScale = 1.0f;
    float UeExposureOffset = 0.0f;
    float UeSkyBounceMaxIntensity = 95.0f;
    TArray<FFBSkyLightingStop> Stops;
    TMap<FName, FFBSkyDomeMod> DomeMods;

    UPROPERTY() ADirectionalLight* SunLight = nullptr;
    UPROPERTY() ASkyLight* SkyLight = nullptr;
    UPROPERTY() ASkyAtmosphere* SkyAtmo = nullptr;
    UPROPERTY() AExponentialHeightFog* HeightFog = nullptr;
    UPROPERTY() APostProcessVolume* PostProcess = nullptr;

    UPROPERTY() UInstancedStaticMeshComponent* StarMesh = nullptr;
    UPROPERTY() UInstancedStaticMeshComponent* WandererMesh = nullptr;
    UPROPERTY() UStaticMeshComponent* MoonDisc = nullptr;
    UPROPERTY() UStaticMeshComponent* SunDisc = nullptr;
};
