#include "FBMarketBell.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FBHound.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "GameFramework/PlayerController.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

namespace
{
    const FLinearColor Honey(1.f, .42f, .085f);
    const FLinearColor Chime(.08f, .85f, 1.f);
}

AFBMarketBell::AFBMarketBell()
{
    bReplicates = bAlwaysRelevant = true;
    SetNetUpdateFrequency(20.f);
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Hinge")));
    Target = CreateDefaultSubobject<USphereComponent>(TEXT("Bronze"));
    Target->SetupAttachment(RootComponent);
    Target->InitSphereRadius(48.f);
    Target->SetCollisionObjectType(ECC_WorldDynamic);
    Target->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Target->SetCollisionResponseToAllChannels(ECR_Ignore);
    Target->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
    Target->SetGenerateOverlapEvents(false);
    Target->SetCanEverAffectNavigation(false);
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Catchlight"));
    Light->SetupAttachment(Target);
    Light->SetRelativeLocation(FVector(-64,-38,-12));
    Light->SetCastShadows(false);
    Light->SetAttenuationRadius(310.f);
    Light->SetLightColor(Honey);
    Light->SetIntensity(550.f);
}

void AFBMarketBell::BeginPlay()
{
    Super::BeginPlay();
    Hall = AFBHall::Get(GetWorld());
    // Seat the crown against the underside of the gallery, independent of
    // the export pivot. The rim and the shot target swing about that crown.
    auto* Bronze = FBArt::Attach(this, RootComponent, TEXT("SM_FB_Bell"), FVector::ZeroVector);
    if (const UStaticMesh* Mesh = Bronze->GetStaticMesh())
    {
        const FBox B = Mesh->GetBoundingBox();
        const float Scale = 116.f / B.GetSize().GetMax();
        Bronze->SetRelativeScale3D(FVector(Scale));
        Bronze->SetRelativeLocation(-FVector(B.GetCenter().X,B.GetCenter().Y,B.Max.Z)*Scale);
        Target->SetRelativeLocation(FVector(0,0,-B.GetSize().Z*Scale*.60));
        Target->SetSphereRadius(B.GetExtent().X * Scale * .92f);
    }

    // An interrupted binding job on the balcony. Use the same books and
    // furniture as the stall below. Keep the east end free for the drop.
    auto Place = [&](const TCHAR* Name, FVector Base, FRotator Rotation, float Size, bool bSolid = false)
    {
        FString Path = FString::Printf(TEXT("/Game/Scene_Saloon/Assets/MS/3D/%s/SM_%s"), Name, Name);
        auto* Mesh = LoadObject<UStaticMesh>(nullptr, *Path);
        if (!Mesh) return Base.Z;
        auto* Part = NewObject<UStaticMeshComponent>(this);
        Part->SetStaticMesh(Mesh);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        const float Scale = Size / Mesh->GetBoundingBox().GetSize().GetMax();
        const FBox Bounds = Mesh->GetBoundingBox().TransformBy(FTransform(Rotation, FVector::ZeroVector, FVector(Scale)));
        Part->SetWorldTransform(FTransform(Rotation, Base - FVector(Bounds.GetCenter().X, Bounds.GetCenter().Y, Bounds.Min.Z), FVector(Scale)));
        Part->RegisterComponent();
        if (bSolid)
        {
            // Keep the desk in place as the bell swings. Dressing on the
            // floor stays clear of the player's capsule on the narrow ledge.
            const FVector Half = Mesh->GetBoundingBox().GetExtent()*Scale;
            auto* Block = NewObject<UBoxComponent>(this);
            Block->InitBoxExtent(Half);
            Block->SetWorldLocationAndRotation(Base + FVector(0,0,Half.Z), Rotation);
            Block->SetCollisionProfileName(TEXT("BlockAllDynamic"));
            Block->SetCanEverAffectNavigation(false);
            Block->RegisterComponent();
        }
        ++Dressing;
        return Base.Z + Bounds.GetSize().Z;
    };
    const double Desk = Place(TEXT("His_Wil_Furniture_Table_Wood_Worn_01"), {-10618,399,401}, {0,6,0}, 148, true);
    Place(TEXT("Res_Fur_Chair_Wood_Old_03"), {-10464,439,401}, {0,61,91}, 96);
    const TCHAR* Book = TEXT("Res_Book_Hardback_Paper_Brown_01");
    double Top = Desk;
    // Same upright source mesh as the stall. Lay each volume on its cover.
    for (int32 I=0; I<4; ++I)
        Top = Place(Book, {-10655.+I,398.,Top}, {90.,2.+I*7,0.}, 33-I);
    Place(Book, {-10588,387,Desk}, {90,-23,0}, 35);
    Place(Book, {-10411,365,401}, {90,39,0}, 34);
    Place(TEXT("Res_Sto_Flask_Ceramic_Worn_01"), {-10512,346,401}, {0,12,90}, 32);

    // The upstairs work lamp and the two thresholds answer in sequence.
    for (FVector At : {FVector(-10611,420,Desk), FVector(-10215,580,363), FVector(-10115,1355,263)})
    {
        auto* Lamp = FBArt::Attach(this, nullptr, TEXT("SM_FB_Lantern"), At);
        if (const UStaticMesh* Mesh = Lamp->GetStaticMesh())
        {
            const FBox B = Mesh->GetBoundingBox();
            const double S = 46. / B.GetSize().Z;
            Lamp->SetWorldScale3D(FVector(S));
            Lamp->SetWorldLocation(At - FVector(B.GetCenter().X,B.GetCenter().Y,Guides.IsEmpty()? B.Min.Z:B.Max.Z)*S);
            At.Z += Guides.IsEmpty() ? 23 : -23;
        }
        auto* Glow = NewObject<UPointLightComponent>(this);
        Glow->SetWorldLocation(At);
        Glow->SetLightColor(Honey);
        Glow->SetCastShadows(false);
        Glow->SetAttenuationRadius(360.f);
        Glow->SetIntensity(0);
        Glow->RegisterComponent();
        Guides.Add(Glow);
    }
}

void AFBMarketBell::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBMarketBell, bAnswered);
    DOREPLIFETIME(AFBMarketBell, bPrimed);
    DOREPLIFETIME(AFBMarketBell, bDelivered);
}

void AFBMarketBell::OnDelivery()
{
    if (GetNetMode() == NM_DedicatedServer || !bDelivered || Guides.IsEmpty()) return;
    const FVector At = Guides[0]->GetComponentLocation();
    AFBFx::Burst(GetWorld(), At, 25, Honey, 180.f, .62f, 3.f, 210.f);
    FB::Sound(this, TEXT("caster_chamber"), At, .84f, .91f);
    if (auto* PC = GetWorld()->GetFirstPlayerController())
        if (auto* HUD = Cast<AFirebirdHUD>(PC->GetHUD()))
            HUD->Say(TEXT("ODO: TWO DRUMS OF SPARKS FOR EACH OF YOU. FROM THE BOOKSELLER."), 3.5f, FBUI::Gold);
}

FVector AFBMarketBell::AimPoint() const { return Target->GetComponentLocation(); }

AFBHound* AFBMarketBell::Winding() const
{
    if (!Hall.IsValid() || Hall->Step != 1 || bAnswered) return nullptr;
    for (TActorIterator<AFBHound> It(GetWorld()); It; ++It)
        if (It->State == EHollowState::Windup && FVector::DistSquared(AimPoint(),It->GetActorLocation()) < FMath::Square(1550.f))
            return *It;
    return nullptr;
}

bool AFBMarketBell::Strike(AFirebirdCharacter* Shooter)
{
    if (!HasAuthority() || !Shooter || Swing > 1.45f) return false;
    ++RoundsHit;
    AFBHound* Hound = Winding();
    if (Hound && Hound->Hp > 1.f)
    {
        Hound->TakeHit(Hound->Hp - 1.f, (Hound->GetActorLocation()-AimPoint()).GetSafeNormal(), false, Shooter);
        bAnswered = Hound->IsCracked();
        ForceNetUpdate();
    }
    Multi_Toll(Hound && bAnswered);
    return Hound && bAnswered;
}

void AFBMarketBell::Multi_Toll_Implementation(bool bSuccess)
{
    Swing = 1.65f;
    if (GetNetMode() == NM_DedicatedServer) return;
    FB::Sound(this, TEXT("caster_close"), AimPoint(), .65f, .83f);
    FB::Sound(this, TEXT("release"), AimPoint(), bSuccess ? .95f : .45f, .58f);
    // A dry strike needs to be distinguishable from a successful rescue.
    if (bSuccess) FB::Sound(this, TEXT("release"), AimPoint(), .8f, 1.16f);
    else FB::Sound(this, TEXT("ui_tick"), AimPoint(), .85f, .5f);
    AFBFx::Resonance(GetWorld(), AimPoint(), bSuccess ? Chime : Honey, bSuccess ? 1150.f : 150.f, .48f);
}

void AFBMarketBell::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!Hall.IsValid()) Hall = AFBHall::Get(GetWorld());
    if (HasAuthority() && Hall.IsValid())
    {
        if (Hall->Step == 0) bAnswered = bDelivered = false;
        const bool bReady = Winding() != nullptr;
        if (bPrimed != bReady) { bPrimed = bReady; ForceNetUpdate(); }
        // Any teammate can reach the desk. Check the floor as well as
        // distance so walking under the balcony never spends the gift.
        if (bAnswered && Hall->Step == 2 && !bDelivered && !Guides.IsEmpty())
        {
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                const FVector Here = It->GetActorLocation();
                if (It->bDead || !It->IsPlayerControlled() || Here.Z < 460. || Here.Z > 570. ||
                    FVector::Dist2D(Here, Guides[0]->GetComponentLocation()) > 262.) continue;
                bDelivered = true;
                for (TActorIterator<AFirebirdCharacter> Friend(GetWorld()); Friend; ++Friend)
                    if (!Friend->bDead && Friend->IsPlayerControlled())
                        Friend->Sparks = FMath::Min(Friend->MaxSparks, Friend->Sparks + 12);
                OnDelivery();
                ForceNetUpdate();
                break;
            }
        }
    }
    if (Swing > 0.f)
    {
        Swing = FMath::Max(0.f, Swing-Dt);
        const float T = 1.65f-Swing;
        SetActorRotation(FRotator(31.f * FMath::Sin(9.52f*T) * FMath::Square(Swing/1.65f),0,0));
    }
    if (GetNetMode() == NM_DedicatedServer) return;
    if (bPrimed != bWasPrimed)
    {
        bWasPrimed = bPrimed;
        Light->SetLightColor(bPrimed ? Chime : Honey);
        Light->SetIntensity(bPrimed ? 4200.f : 550.f);
        if (bPrimed)
        {
            // Put the flash on the near rim so the bronze cannot hide it.
            const FVector Rim = AimPoint() - FVector(42,30,12);
            AFBFx::Resonance(GetWorld(), Rim, Chime, 210.f, .55f, FRotator(90,35,0));
            AFBFx::Burst(GetWorld(), Rim, 12, Chime, 165, .45f, 4, 325);
            FB::Sound(this, TEXT("ui_tick"), AimPoint(), .9f, .83f);
        }
    }
    if (!bAnswered)
    {
        if (Travel > 0.f) for (const auto& Lamp : Guides) Lamp->SetIntensity(0.f);
        Travel = 0.f;
        return;
    }
    if (Travel > .19f * Guides.Num()) return;
    Travel += Dt;
    for (int32 I=0; I<Guides.Num(); ++I)
        if (Travel > .19f*(I+1) && Travel-Dt <= .19f*(I+1))
        {
            Guides[I]->SetIntensity(1900.f);
            AFBFx::Burst(GetWorld(), Guides[I]->GetComponentLocation(), 9, Honey, 155, .45f, 2, 110);
            FB::Sound(this, TEXT("ui_tick"), Guides[I]->GetComponentLocation(), .55f, .67f+.17f*I);
        }
}
