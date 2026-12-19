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
class UStaticMeshComponent;

// Drives Ashgate's live sky, directional sun/moon lighting, atmosphere, fog, lanterns,
// and overhead projected firmament stars/wanderers directly from True-Earth's FFBRealmSky.
// Replicates DomeId + UnixTime + TimeScale so host and LAN guests share one exact sky.
UCLASS()
class FIREBIRD_API AFBRealmSkyActor : public AActor
{
    GENERATED_BODY()
public:
    AFBRealmSkyActor();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    static AFBRealmSkyActor* Get(UWorld* World);

    UFUNCTION(BlueprintCallable, Category = "Firebird|RealmSky")
    static FString RunGoldenSelfTest();

    // Sets dome and local solar hour (0..24) on 2026-06-21 at ObsLat/ObsLon and applies immediately.
    void SetDomeAndLocalHour(FName InDomeId, double LocalHour);
    void SetClock(FName InDomeId, double InUnixTime, float InTimeScale = 0.f);
    void ApplySky();

    const FFBRealmConditions& GetLastConditions() const { return LastConditions; }
    bool IsNight() const { return !LastConditions.bHasSun || !LastConditions.Sun.bVisible || LastConditions.Sun.Alt < 6.0; }

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    FName DomeId = FName(TEXT("realm"));

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double ObsLat = 40.585;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double ObsLon = -105.084;

    // Default: 2026-06-21 ~13:00 local solar time at Ashgate (lon -105.084 -> +7h UTC = 20:00Z)
    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    double UnixTime = 1782072000.0;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Clock)
    float TimeScale = 0.f;

    UPROPERTY(EditAnywhere)
    float VaultRadiusCm = 36000.f;

private:
    UFUNCTION()
    void OnRep_Clock();

    void EnsureSceneLights();
    void BuildProjectionComponents();
    void UpdateProjectionVault(const FFBRealmConditions& Cond, float StarOpacity);
    void UpdateLanterns(bool bLit);
    static FVector AltAzToWorldDir(double AltDeg, double AzDeg);
    static FRotator AltAzToLightRotation(double AltDeg, double AzDeg);

    FFBRealmSky Sky;
    FFBRealmConditions LastConditions;
    float LiveAccum = 0.f;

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
