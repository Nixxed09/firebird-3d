#include "FirebirdCharacter.h"
#include "FBPlayStyles.h"
#include "FBBotArmor.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBPlayerAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "FBFx.h"
#include "FBMoment.h"
#include "FBHall.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "FBDuelRules.h"
#include "FBRivet.h"
#include "FBAshgateWorld.h"
#include "FBUnderworldDirector.h"
#include "FBLaunchVent.h"
#include "FBWeaponPickup.h"
#include "EmberProjectile.h"
#include "Hollow.h"
#include "FBAudio.h"
#include "FirebirdHUD.h"
#include "FirebirdSession.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/PointLight.h"
#include "Engine/DirectionalLight.h"
#include "Components/DirectionalLightComponent.h"
#include "FBRange.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"

AFirebirdCharacter::AFirebirdCharacter()
{
    PrimaryActorTick.bCanEverTick = true;
    Held[0].Kind = uint8(EFBWeapon::Sixgun);
    GetCapsuleComponent()->InitCapsuleSize(34.f, 92.f);
    // Crouch and network smoothing read the class-default mesh transform.
    // Set the feet-to-capsule offset before those systems cache it.
    GetMesh()->SetRelativeLocation(FVector(0, 0, -92));
    GetMesh()->SetRelativeRotation(FRotator(0, -90, 0));
    bUseControllerRotationYaw = true;
    SetNetUpdateFrequency(60.f);

    UCharacterMovementComponent* M = GetCharacterMovement();
    // Read this frame's controller state before movement consumes the input vector.
    M->bTickBeforeOwner = false;
    M->GetNavAgentPropertiesRef().bCanCrouch = true;
    M->SetCrouchedHalfHeight(46.f);
    M->bCanWalkOffLedgesWhenCrouching = true;
    M->MaxWalkSpeed = RunSpeed;
    M->MaxWalkSpeedCrouched = 360.f;
    M->MaxAcceleration = RunAcceleration;
    M->BrakingDecelerationWalking = RunBraking;
    M->GroundFriction = 9.f;
    M->AirControl = 0.55f * 7000.f / RunAcceleration; // preserve airborne steering
    M->GravityScale = Gravity;
    M->JumpZVelocity = JumpSpeed;
    M->MaxStepHeight = 45.f;
    M->SetWalkableFloorAngle(50.f);
    // home LAN co-op: the owning computer's movement is the truth (dash, slide and
    // coyote stay instant), and the host takes its word for the position
    M->bIgnoreClientMovementErrorChecksAndCorrection = true;
    M->bServerAcceptClientAuthoritativePosition = true;

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0.f, 0.f, CamZ));
    Camera->bUsePawnControlRotation = true;
    Camera->SetFieldOfView(Fov);
    // Keep sights and enemy silhouettes readable through rapid pans. Let
    // the level own its exposure and time-of-day colour grade.
    FPostProcessSettings& Lens = Camera->PostProcessSettings;
    Lens.bOverride_MotionBlurAmount = true;
    Lens.MotionBlurAmount = .12f;
    Lens.bOverride_MotionBlurMax = true;
    Lens.MotionBlurMax = 1.25f;
    Lens.bOverride_LensFlareIntensity = true;
    Lens.LensFlareIntensity = .025f;
    Lens.bOverride_BloomThreshold = true;
    Lens.BloomThreshold = 1.4f;

    ViewRig = CreateDefaultSubobject<USceneComponent>(TEXT("ViewRig"));
    ViewRig->SetupAttachment(Camera);

    MuzzleLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("MuzzleLight"));
    MuzzleLight->SetupAttachment(ViewRig);
    MuzzleLight->SetRelativeLocation(FVector(60.f, 13.f, -12.f));
    MuzzleLight->SetIntensityUnits(ELightUnits::Candelas);
    MuzzleLight->SetIntensity(0.f);
    MuzzleLight->SetAttenuationRadius(900.f);
    MuzzleLight->SetSourceRadius(4.f);
    MuzzleLight->SetVolumetricScatteringIntensity(.25f);
    MuzzleLight->SetLightColor(FLinearColor(1.f, 0.62f, 0.28f));   // powder flash
    MuzzleLight->SetCastShadows(false);

    FistLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FistLight"));
    FistLight->SetupAttachment(ViewRig);
    FistLight->SetRelativeLocation(FVector(60.f, -14.f, -16.f));
    FistLight->SetIntensityUnits(ELightUnits::Candelas);
    FistLight->SetIntensity(0.f);
    FistLight->SetAttenuationRadius(600.f);
    FistLight->SetLightColor(FB::Orange);
    FistLight->SetCastShadows(false);

    Body = CreateDefaultSubobject<USceneComponent>(TEXT("Body"));
    Body->SetupAttachment(GetCapsuleComponent());
}

void AFirebirdCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFirebirdCharacter, Health);
    DOREPLIFETIME(AFirebirdCharacter, bDead);
    DOREPLIFETIME(AFirebirdCharacter, PlayerIndex);
    DOREPLIFETIME(AFirebirdCharacter, HeroIndex);
    DOREPLIFETIME(AFirebirdCharacter, StyleRun);
    DOREPLIFETIME(AFirebirdCharacter, StyleDash);
    DOREPLIFETIME(AFirebirdCharacter, StyleId);
    DOREPLIFETIME_CONDITION(AFirebirdCharacter, Sparks, COND_OwnerOnly);
    DOREPLIFETIME(AFirebirdCharacter, HallScore);
    DOREPLIFETIME(AFirebirdCharacter, Blessings);
    DOREPLIFETIME(AFirebirdCharacter, BellReadyAt);
    DOREPLIFETIME(AFirebirdCharacter, BellHits);
    DOREPLIFETIME(AFirebirdCharacter, Held);
    DOREPLIFETIME_CONDITION(AFirebirdCharacter, Slot, COND_SkipOwner);
    DOREPLIFETIME(AFirebirdCharacter, VaultTakenT);
    DOREPLIFETIME(AFirebirdCharacter, VaultRescueRemaining);
}

FLinearColor AFirebirdCharacter::PlayerColor(int32 Index)
{
    // dyed cloth, not lights: ochre, slate blue, moss and plum. Easy to tell apart.
    static const FLinearColor C[4] = { FLinearColor(.80f, .42f, .10f), FLinearColor(.16f, .34f, .62f), FLinearColor(.24f, .46f, .16f), FLinearColor(.42f, .18f, .42f) };
    return C[FMath::Abs(Index) % 4];
}

void AFirebirdCharacter::BeginPlay()
{
    Super::BeginPlay();
    GetCharacterMovement()->AddTickPrerequisiteActor(this);
    Checkpoint = GetActorLocation();
    CheckpointYaw = GetActorRotation().Yaw;
    if (HasAuthority())   // the host's play style is everyone's in this match
        if (const UFirebirdSession* Host = UFirebirdSession::Get(this)) SetPlayStyle(Host->PlayStyle);
    if (IsLocallyControlled())
    {
        if (const UFirebirdSession* S = UFirebirdSession::Get(this))
        {
            const uint8 Wanted = uint8(FBHeroes::ClampIndex(S->HeroIndex));
            HeroIndex = Wanted;
            bHeroSynced = true;
            ApplyHeroTraits(true);
            if (!HasAuthority()) Server_SetHero(Wanted);
        }
    }
    else
    {
        ApplyHeroTraits(false);
    }
}

void AFirebirdCharacter::ApplyHeroTraits(bool bRestoreHealth)
{
    const FFBHeroDef& H = FBHeroes::Get(HeroIndex);
    MaxHealth = FMath::Max(70.f, 100.f + H.BonusHp);
    if (bRestoreHealth && HasAuthority())
    {
        Health = MaxHealth;
        if (H.BonusSparks > 0 && Sparks < 50 + H.BonusSparks) Sparks = 50 + H.BonusSparks;
    }
    else if (HasAuthority())
    {
        Health = FMath::Min(Health, MaxHealth);
    }
    if (UCharacterMovementComponent* Move = GetCharacterMovement())
        Move->MaxWalkSpeed = RunSpeed * H.SpeedMult;
    DashRecharge = 1.1f / FMath::Max(0.5f, H.DashMult);
    RefreshGunFinish();
    UE_LOG(LogTemp, Display, TEXT("FB_HERO %d run=%.0f dash_recharge=%.2f"), int32(HeroIndex), GetCharacterMovement() ? GetCharacterMovement()->MaxWalkSpeed : 0.f, DashRecharge);
    if (GetMesh() && GetMesh()->GetSkeletalMeshAsset())
        FBHeroes::Dress(this, GetMesh(), HeroIndex, HeroProps);
    TintViewHands();
}

void AFirebirdCharacter::TintViewHands()
{
    if (GetNetMode() == NM_DedicatedServer) return;
    if (ViewGloves.IsEmpty() && ViewSleeves.IsEmpty() && ViewCuffs.IsEmpty()) return;
    const FFBHeroDef& H = FBHeroes::Get(HeroIndex);
    // If the sculpted 2K stitched leather hand is imported, keep its baked PBR textures and tint slot 1 (coat sleeve) per hero.
    UMaterialInterface* GloveMat = FB::MakeSurface(this, FMath::Lerp(H.Coat * 0.14f, FLinearColor(0.032f, 0.022f, 0.016f), 0.72f), 0.f, 0.72f, 0.05f);
    UMaterialInterface* SleeveMat = FB::MakeSurface(this, H.Coat * 0.28f, 0.f, 0.90f, 0.0f);
    UMaterialInterface* CuffMat = FB::MakeSurface(this, H.Metal * 0.68f, 0.f, 0.34f, 0.88f);
    for (UStaticMeshComponent* G : ViewGloves)
    {
        if (!IsValid(G)) continue;
        if (G->GetStaticMesh() && G->GetStaticMesh()->GetName().Contains(TEXT("LeatherHand")))
        {
            if (G->GetNumMaterials() > 1)
            {
                if (UMaterialInstanceDynamic* SlMid = G->CreateAndSetMaterialInstanceDynamic(1))
                    SlMid->SetVectorParameterValue(TEXT("Tint"), FMath::Lerp(H.Coat, FLinearColor::White, 0.28f));
            }
            continue;
        }
        for (int32 i = 0; i < G->GetNumMaterials(); ++i) G->SetMaterial(i, GloveMat);
    }
    for (UStaticMeshComponent* Sl : ViewSleeves)
        if (IsValid(Sl)) Sl->SetMaterial(0, SleeveMat);
    for (UStaticMeshComponent* Cf : ViewCuffs)
        if (IsValid(Cf)) Cf->SetMaterial(0, CuffMat);
}

void AFirebirdCharacter::OnRep_HeroIndex()
{
    ApplyHeroTraits(false);
}

// A play style scales the locked run and dash speeds; NIX is 1.0 and leaves them exactly as locked.
void AFirebirdCharacter::ApplyPlayStyle()
{
    const AFirebirdCharacter* Locked = GetDefault<AFirebirdCharacter>(GetClass());
    RunSpeed = Locked->RunSpeed * StyleRun;
    DashSpeed = Locked->DashSpeed * StyleDash;
    ApplyHeroTraits(false);
}

void AFirebirdCharacter::OnRep_PlayStyle()
{
    ApplyPlayStyle();
}

void AFirebirdCharacter::SetPlayStyle(int32 Id)
{
    if (!HasAuthority()) return;
    const FFBPlayStyle& S = FBPlayStyles::Get(Id);
    StyleId = uint8(FMath::Clamp(Id, 0, FBPlayStyles::Num() - 1));
    StyleRun = S.Run;
    StyleDash = S.Dash;
    ApplyPlayStyle();
    ForceNetUpdate();
}

void AFirebirdCharacter::Server_SetHero_Implementation(uint8 Index)
{
    const uint8 Clean = uint8(FBHeroes::ClampIndex(Index));
    const bool bChanged = HeroIndex != Clean;
    HeroIndex = Clean;
    ApplyHeroTraits(bChanged && Health >= MaxHealth - 1.f);
    ForceNetUpdate();
}

// the Firebird as teammates see it: a figure in the player's colour, with ember wings
void AFirebirdCharacter::BuildBody()
{
    const FLinearColor C = PlayerColor(PlayerIndex);
    USkeletalMeshComponent* Visual = GetMesh();
    const bool bDressed = AHollow::PeopleMade();   // the oxblood coat, feather mantle and brass hawk mask
    USkeletalMesh* Armor = LoadObject<USkeletalMesh>(nullptr, bDressed ? TEXT("/Game/FirebirdMen/SK_FB_Firebird.SK_FB_Firebird")
        : TEXT("/Game/Firebird/ArtKitV01/Meshes/SK_FB_Firebird.SK_FB_Firebird"));
    if (!Armor) UE_LOG(LogFirebird, Error, TEXT("FB_ART_MISSING articulated Firebird"));
    Visual->SetSkeletalMesh(Armor);
    Visual->SetRelativeLocation(FVector(0, 0, -92));
    Visual->SetRelativeRotation(FRotator(0, -90, 0));
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Visual->SetCanEverAffectNavigation(false);
    Visual->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
    Visual->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Visual->SetAnimInstanceClass(UFBPlayerAnimInstance::StaticClass());
    if (bDressed)
    {
        Visual->SetBoundsScale(1.5f);
        const int32 Coat = Visual->GetMaterialIndex(TEXT("M_BG_Man"));
        UMaterialInstanceDynamic* Cloth = Coat == INDEX_NONE || !Armor ? nullptr : UMaterialInstanceDynamic::Create(Armor->GetMaterials()[Coat].MaterialInterface, this);
        if (Cloth)
        {
            Visual->SetMaterial(Coat, Cloth);
            Cloth->SetVectorParameterValue(TEXT("Dye"), C);
            Cloth->SetScalarParameterValue(TEXT("Dyed"), PlayerIndex ? .85f : 0.f);   // the first Firebird is red; the others dye their feathers
        }
        BuildBodyGun();
        return;
    }
    const int32 SuitSlot = Visual->GetMaterialIndex(TEXT("M_FB_Bronze"));
    if (SuitSlot != INDEX_NONE) Visual->SetMaterial(SuitSlot,
        FBArt::Surface(this, TEXT("M_FB_Bronze"), C * .65f + FLinearColor(.2f, .2f, .2f)));
    const int32 GlowSlot = Visual->GetMaterialIndex(TEXT("M_FB_Amber"));
    if (GlowSlot != INDEX_NONE) Visual->SetMaterial(GlowSlot, FB::MakeSurface(this, C, 0.f, .7f, 0.f));
    if (GetController() && !GetController()->IsPlayerController())
        FBEquipBotArmor(Visual, FB::MakeSurface(this, C, 0.f, .7f, 0.f));
    else
        FBHeroes::Dress(this, Visual, HeroIndex, HeroProps);
    BuildBodyGun();
}

float AFirebirdCharacter::HorizontalSpeed() const
{
    return GetVelocity().Size2D();
}

// ---- input --------------------------------------------------------------------------------

void AFirebirdCharacter::ReadInput()
{
    APlayerController* PC = Cast<APlayerController>(GetController());
    if (!PC) return;
    // a menu (the title menu, or the pause menu in play) has the keyboard, mouse and controller
    UFirebirdSession* S = UFirebirdSession::Get(this);
    const bool bMenu = S && S->MenuOpen();
    const bool bModeChanged = InputOwner.Get() != PC || bMenuInput != bMenu;
    if (bModeChanged)
    {
        InputOwner = PC;
        bMenuInput = bMenu;
        PC->bShowMouseCursor = bMenu;
        PadTurnBoost = 0.f;
        LastMenuMouse = FVector2D(-1, -1);
        if (bMenu)
        {
            PC->SetInputMode(FInputModeGameAndUI()
                .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock)
                .SetHideCursorDuringCapture(false));
        }
        else
        {
            // Reacquire relative mouse input even when Resume was clicked at the window edge.
            PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
            bWaitForMenuRelease = PC->IsInputKeyDown(EKeys::LeftMouseButton);
        }
    }
    if (bMenu)
    {
        Input = FFirebirdInput();
        NotePadUse(PC, S);
        AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD());
        const int32 N = Hud ? Hud->MenuItems.Num() : 0;
        if (S->Mode == EFirebirdSessionMode::Joining) return;
        auto Pressed = [PC](std::initializer_list<FKey> Keys) { for (const FKey& K : Keys) if (PC->WasInputKeyJustPressed(K)) return true; return false; };
        auto Holding = [PC](std::initializer_list<FKey> Keys) { for (const FKey& K : Keys) if (PC->IsInputKeyDown(K)) return true; return false; };
        // START closes the pause menu from any of its screens; Esc and B go up one screen
        if (S->bPaused && Pressed({ EKeys::Gamepad_Special_Right })) { S->ClosePause(); FB::Sound2D(this, TEXT("ui_tick")); return; }
        if (Pressed({ EKeys::Escape, EKeys::Gamepad_FaceButton_Right }) || (!S->IsRoomForm() && Pressed({ EKeys::BackSpace }))) { S->Back(); FB::Sound2D(this, TEXT("ui_tick")); return; }
        if (S->IsRoomForm() && Pressed({ EKeys::Gamepad_FaceButton_Left })) { S->SelectedItem = 0; S->TypeRoomChar(8); return; }
        if (N == 0) return;
        const bool Form = S->IsRoomForm();
        if (Pressed({ EKeys::Down, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_LeftStick_Down }) || (!Form && Pressed({ EKeys::S }))) { S->SelectedItem = (S->SelectedItem + 1) % N; Hud->bMenuLookAhead = true; FB::Sound2D(this, TEXT("ui_tick")); }
        if (Pressed({ EKeys::Up, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_LeftStick_Up }) || (!Form && Pressed({ EKeys::W }))) { S->SelectedItem = (S->SelectedItem + N - 1) % N; Hud->bMenuLookAhead = true; FB::Sound2D(this, TEXT("ui_tick")); }
        S->SelectedItem = FMath::Clamp(S->SelectedItem, 0, N - 1);
        // the wheel moves a long list; the chosen row stays where it is unless it would leave the screen
        const bool bListScreen = !S->PickingCards() && S->Screen != EFirebirdScreen::PickPlayers;
        const int32 Wheel = int32(Pressed({ EKeys::MouseScrollDown })) - int32(Pressed({ EKeys::MouseScrollUp }));
        if (Wheel && bListScreen) Hud->ScrollMenu(Wheel, S->SelectedItem);
        // the mouse: pointing at a row chooses it (only when the mouse moves, so it never fights the keys)
        int32 Pick = -1, Dir = 0;
        float Mx = 0.f, My = 0.f;
        // a test run has no pointer of its own: it points and clicks through MenuTestMouse
        const bool bAuto = FParse::Param(FCommandLine::Get(), TEXT("FBAuto"));
        const bool bMouse = bAuto ? MenuTestMouse.X >= 0 : PC->GetMousePosition(Mx, My);
        if (bAuto && bMouse) { Mx = MenuTestMouse.X; My = MenuTestMouse.Y; }
        const bool bClick = bMouse && (bAuto ? bMenuTestClick : PC->WasInputKeyJustPressed(EKeys::LeftMouseButton));
        bMenuTestClick = false;
        const bool bMoved = bMouse && LastMenuMouse.X >= 0 && FVector2D::Distance(FVector2D(Mx, My), LastMenuMouse) > 1.f;
        if (bMouse) LastMenuMouse = FVector2D(Mx, My);
        auto In = [Mx, My](const FVector2D& Min, const FVector2D& Max) { return Mx >= Min.X && Mx <= Max.X && My >= Min.Y && My <= Max.Y; };
        if ((bMoved && !Form) || bClick)
            for (int32 i = 0; i < N; ++i)
            {
                const AFirebirdHUD::FMenuItem& It = Hud->MenuItems[i];
                if (!In(It.Min, It.Max)) continue;
                if (S->SelectedItem != i) { S->SelectedItem = i; FB::Sound2D(this, TEXT("ui_tick"), 0.6f); }
                if (!bClick) break;
                if (It.bAdjust && In(It.LessMin, It.LessMax)) Dir = -1;
                else if (It.bAdjust && In(It.MoreMin, It.MoreMax)) Dir = 1;
                else Pick = i;
                break;
            }
        // left and right change a setting; held, they repeat
        auto Horizontal = [Form](auto Key) {
            return int32(Key({ EKeys::Right, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_LeftStick_Right }) || (!Form && Key({ EKeys::D })))
                 - int32(Key({ EKeys::Left, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_LeftStick_Left }) || (!Form && Key({ EKeys::A })));
        };
        const int32 Side = Horizontal(Holding), Tapped = Horizontal(Pressed);
        if (Tapped != 0) { Dir = Tapped; MenuRepeatT = 0.f; }   // a tap always counts, however short
        else if (Side == 0) MenuRepeatT = 0.f;
        else
        {
            const float Before = MenuRepeatT;
            MenuRepeatT += FApp::GetDeltaTime();
            if (MenuRepeatT > 0.4f && FMath::FloorToInt(MenuRepeatT / 0.07f) != FMath::FloorToInt(Before / 0.07f)) Dir = Side;
        }
        if (S->PickingCards() && Dir && !bClick)
        {
            // The final hit target is Back. Left/right wrap through pictures only.
            const int32 Count = N - 1;
            if (Count > 0)
            {
                S->SelectedItem = (S->SelectedItem + Count + Dir) % Count;
                FB::Sound2D(this, TEXT("ui_tick"));
            }
            return;
        }
        if (Pressed({ EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom }) || (!Form && Pressed({ EKeys::SpaceBar }))) Pick = S->SelectedItem;
        if (bClick && Form && Pick == 0 && !Dir) return; // focus the text field
        const AFirebirdHUD::FMenuItem It = Hud->MenuItems[Pick >= 0 ? Pick : S->SelectedItem];   // a copy: the action may change the screen
        if (Dir != 0 && (It.bAdjust || (S->EditingRoom() && S->bUsingPad))) { S->Activate(It.Action, It.Room, Dir); FB::Sound2D(this, TEXT("ui_tick")); }
        else if (Pick >= 0)
        {
            FB::Sound2D(this, TEXT("ui_tick"));
            if (!It.bEnabled) S->Status = It.Why;
            else S->Activate(It.Action, It.Room, 0);
        }
        return;
    }
    FFirebirdInput I;
    NotePadUse(PC, S);
    I.Move.Y = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::S) ? 1.f : 0.f);
    I.Move.X = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
    // a controller: left stick moves (with a dead zone), right stick looks (curved for fine aim)
    const FVector2D LStick = PadStick(PC, EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY);
    if (!LStick.IsNearlyZero()) { I.Move.X = FMath::Clamp(I.Move.X + LStick.X, -1.f, 1.f); I.Move.Y = FMath::Clamp(I.Move.Y + LStick.Y, -1.f, 1.f); }
    // Raw mouse counts: the engine's mouse value is scaled by a 0.07 axis setting and by the
    // current field of view, which made the look slow and change speed on every dash and zoom.
    float Mx = 0.f, My = 0.f;
    // The capture transition can contain the desktop cursor's last absolute movement.
    if (!bModeChanged && PC->PlayerInput) { Mx = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX); My = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY); }
    // [ and ] change the mouse sensitivity during play (saved; also on the start menu)
    const auto* Hall = AFBHall::Get(GetWorld());
    if (Hall && Hall->Together.Versus() &&
        ((Hall->Winner >= 0 && Hall->Together.Room == EFBGame::Party) ||
         Hall->Together.Game == EFBGame::Festival || Hall->Together.Game == EFBGame::Hide))
    {
        const int32 Button = PC->WasInputKeyJustPressed(EKeys::One) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left) ? 1 :
            PC->WasInputKeyJustPressed(EKeys::Two) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down) ? 2 :
            PC->WasInputKeyJustPressed(EKeys::Three) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right) ? 3 : 0;
        if (Button) Server_PartyPress(Hall->Party.Serial,Button,Hall->Party.Beat());
    }
    else if (Hall && Hall->OffersBlessing())
    {
        const int32 Pick = PC->WasInputKeyJustPressed(EKeys::One) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left) ? 1 :
            PC->WasInputKeyJustPressed(EKeys::Two) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down) ? 2 :
            PC->WasInputKeyJustPressed(EKeys::Three) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right) ? 3 : 0;
        if (Pick && !Choice(Hall->Wave)) Server_Blessing(Hall->Wave,Pick);
    }
    else if (S)
    {
        const int32 Steps = (PC->WasInputKeyJustPressed(EKeys::RightBracket) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right) ? 1 : 0)
                          - (PC->WasInputKeyJustPressed(EKeys::LeftBracket) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left) ? 1 : 0);
        if (Steps != 0)
        {
            S->AdjustSensitivity(Steps);
            if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                Hud->Say(S->bUsingPad
                    ? FString::Printf(TEXT("LOOK SENSITIVITY %s   ( D-PAD LEFT slower   RIGHT faster )"), *S->SensitivityText())
                    : FString::Printf(TEXT("MOUSE: SENSITIVITY %s   ( [ slower   ] faster )"), *S->SensitivityText()), 2.5f, FLinearColor(1.f, 0.78f, 0.35f));
        }
    }
    // Your own play style sets how fast your view turns, and how much slower down the sights, so a small
    // hand movement is a small correction (asked for 2026-12-20: "too fast, impossible to aim"). NIX is 1 and 1.
    const FFBPlayStyle& Mine = FBPlayStyles::Get(S ? S->PlayStyle : 0);
    const float AimLook = Mine.Look * (1.f - (1.f - Mine.AimLook) * AimBlend);
    const float Sens = MouseDegPerCount * (S ? S->MouseSensitivity : 1.f) * AimLook;
    I.Look = FVector2D(Mx * Sens, My * Sens);
    const FVector2D RStick = PadStick(PC, EKeys::Gamepad_RightX, EKeys::Gamepad_RightY, 0.12f);
    const float Dt = GetWorld()->GetDeltaSeconds();
    if (!RStick.IsNearlyZero())
    {
        // degrees per second at full tilt (x the same sensitivity setting); squared so small tilts aim finely.
        // Held at the rim, the turn speeds up over a third of a second so a full turn-around is quick.
        const float K = (S ? S->MouseSensitivity : 1.f) * AimLook;
        const FVector2D Curved(RStick.X * FMath::Abs(RStick.X), RStick.Y * FMath::Abs(RStick.Y));
        PadTurnBoost = FMath::Abs(RStick.X) > 0.92f ? FMath::Min(1.f, PadTurnBoost + Dt / 0.35f) : 0.f;
        // FSceneViewport negates Gamepad_RightY before PlayerInput receives it.
        // Undo that viewport convention: stick up must increase our direct pitch.
        I.Look += FVector2D(Curved.X * PadYawSpeed * (1.f + 0.8f * PadTurnBoost), -Curved.Y * PadPitchSpeed) * K * Dt;
    }
    else PadTurnBoost = 0.f;
    if (S && S->bUsingPad) I.Look = AimAssist(RStick, I.Look, Dt);
    auto Down = [PC](std::initializer_list<FKey> Keys) { for (const FKey& K : Keys) if (PC->IsInputKeyDown(K)) return true; return false; };
    auto Pressed = [PC](std::initializer_list<FKey> Keys) { for (const FKey& K : Keys) if (PC->WasInputKeyJustPressed(K)) return true; return false; };
    // Keyboard: RIGHT MOUSE aims, F / E / V / a side mouse button punch, R reloads.
    // Pad: LT aims, RB dashes, A jumps, B/R3 crouch, RT shoots, LB punches, X takes or reloads, Y switches weapon, START opens the menu.
    const bool bRtHeld = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) > 0.35f;
    I.bAimHeld = Down({ EKeys::RightMouseButton, EKeys::Gamepad_LeftTrigger }) || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) > 0.35f;
    I.bJump = Pressed({ EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom });
    I.bDash = Pressed({ EKeys::LeftShift, EKeys::Gamepad_RightShoulder });
    I.bCrouchHeld = Down({ EKeys::LeftControl, EKeys::C, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_RightThumbstick });
    I.bCrouchPressed = Pressed({ EKeys::LeftControl, EKeys::C, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_RightThumbstick });
    if (PC->WasInputKeyJustReleased(EKeys::LeftMouseButton) || !PC->IsInputKeyDown(EKeys::LeftMouseButton))
        bWaitForMenuRelease = false;
    I.bFireHeld = (!bWaitForMenuRelease && PC->IsInputKeyDown(EKeys::LeftMouseButton)) || Down({ EKeys::Gamepad_RightTrigger }) || bRtHeld;
    I.bFirePressed = (!bModeChanged && PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)) || Pressed({ EKeys::Gamepad_RightTrigger }) || (bRtHeld && !bFireWasHeld);
    bFireWasHeld = I.bFireHeld;
    I.bReload = Pressed({ EKeys::R });
    I.bBell = Hall && !Hall->Competitive() && Pressed({ EKeys::Q, EKeys::Gamepad_DPad_Up });
    I.bPing = Pressed({ EKeys::G, EKeys::MiddleMouseButton, EKeys::Gamepad_LeftThumbstick });
    I.bSalute = Pressed({ EKeys::T, EKeys::B });
    I.bThrow = Pressed({ EKeys::X, EKeys::Four, EKeys::Gamepad_DPad_Right });
    I.bFist = Pressed({ EKeys::F, EKeys::V, EKeys::ThumbMouseButton, EKeys::ThumbMouseButton2, EKeys::Gamepad_LeftShoulder });
    // E and X take the weapon in front of you. With none there, E still punches and X reloads.
    // A cracked Hollow within reach always comes first: a rescue is never lost to a pickup.
    const bool bUseKey = Pressed({ EKeys::E }), bUsePad = Pressed({ EKeys::Gamepad_FaceButton_Left });
    if (bUseKey || bUsePad)
    {
        if (NearPickup() && !ReleaseTarget()) I.bUse = true;
        else if (bUseKey) I.bFist = true;
        else I.bReload = true;
    }
    // 1 to 3, the wheel and Y change weapons (1 to 3 answer a blessing first, while one is offered)
    if (!Hall || !Hall->OffersBlessing() || Choice(Hall->Wave))
        I.Slot = Pressed({ EKeys::One }) ? 1 : Pressed({ EKeys::Two }) ? 2 : Pressed({ EKeys::Three }) ? 3 : 0;
    I.Cycle = (Pressed({ EKeys::MouseScrollDown, EKeys::Gamepad_FaceButton_Top }) ? 1 : 0) - (Pressed({ EKeys::MouseScrollUp }) ? 1 : 0);
    // down the sights the view is narrower, so the look slows by the same amount and aim stays steady
    I.Look *= FMath::Lerp(1.f, AimZoom, AimBlend);
    if (S && S->bInvertLook) I.Look.Y = -I.Look.Y;
    Input = I;
    // Post-round 1-key Instant Rematch (R) & Day/Night Flip (N)
    if (Hall && !Hall->bDeckDuel && Hall->Winner >= 0 && Hall->Together.Room == EFBGame::None && (GetNetMode() == NM_Standalone || HasAuthority()))
    {
        if (PC->WasInputKeyJustPressed(EKeys::R) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom))
        {
            FB::Sound2D(this, TEXT("ui_tick"), 0.8f, 1.3f);
            if (GetNetMode() == NM_Standalone) PC->RestartLevel();
            else if (AFBHall* MutHall = AFBHall::Get(GetWorld())) MutHall->Countdown = 0;
            return;
        }
        // V / d-pad right: flip the duel rule set for the next match (blind letters, docs/SHOOTER_RESEARCH.md)
        if (Hall->bDuel && !Hall->bArena && (PC->WasInputKeyJustPressed(EKeys::V) || PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right)))
        {
            if (FFBDuelRules::Flip())
            {
                FB::Sound2D(this, TEXT("ui_tick"), 0.8f, 1.7f);
                if (AFBHall* RulesHall = AFBHall::Get(GetWorld())) RulesHall->DuelTagGoal = FFBDuelRules::Get().Tags;
            }
        }
        if (const TCHAR* PairMap = Hall->IsRivet() ? nullptr : DayNightPairMap(GetWorld()))
        {
            if (PC->WasInputKeyJustPressed(EKeys::N) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top))
            {
                FB::Sound2D(this, TEXT("ui_tick"), 0.8f, 1.5f);
                UGameplayStatics::OpenLevel(GetWorld(), PairMap, true, GetNetMode() == NM_ListenServer ? TEXT("listen") : TEXT(""));
                return;
            }
        }
    }
    // H: live in-place True-Earth Sky-Clock hour cycle (Dawn -> Day -> Dusk -> Night) on Ashgate maps (zero reload!)
    if (PC->WasInputKeyJustPressed(EKeys::H) && (GetNetMode() == NM_Standalone || HasAuthority()))
    {
        if (AFBAshgateWorld* W = AFBAshgateWorld::Get(GetWorld())) W->CycleHour(true);
    }
    // U / View: toggle the clean in-match Underworld Ledger overlay without pausing combat
    if (PC->WasInputKeyJustPressed(EKeys::U) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Left))
    {
        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
        {
            Hud->bShowUnderworldPanel = !Hud->bShowUnderworldPanel;
            FB::Sound2D(this, TEXT("ui_tick"), 0.65f, Hud->bShowUnderworldPanel ? 1.15f : 0.92f);
        }
    }
    // Y / N: answer a timed live Syndicate Offer mid-battle (never conflicts with post-round N Day/Night flip)
    if (!bDead && (!Hall || Hall->Winner < 0))
    {
        if (const AFBUnderworldDirector* Dir = AFBUnderworldDirector::Get(GetWorld()); Dir && Dir->IsOfferActive())
        {
            const bool bAllowPad = !Hall || !Hall->OffersBlessing();
            const bool bAccept = PC->WasInputKeyJustPressed(EKeys::Y) || (bAllowPad && PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down));
            const bool bDecline = PC->WasInputKeyJustPressed(EKeys::N) || (bAllowPad && PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left));
            if (bAccept || bDecline)
            {
                Server_RespondOffer(bAccept);
                FB::Sound2D(this, TEXT("ui_tick"), 0.85f, bAccept ? 1.35f : 0.82f);
            }
        }
    }
    // F5: run the course again (playing alone); Esc: leave
    if (PC->WasInputKeyJustPressed(EKeys::F5) && GetNetMode() == NM_Standalone) PC->RestartLevel();
    // Esc: back to the start menu (leaving a hosted or joined game); Esc there quits
    if ((PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right)) && S)
    {
        // the pause menu (resume, settings, controls, leave the game)
        Input = FFirebirdInput();
        S->OpenPause();
        FB::Sound2D(this, TEXT("ui_tick"));
    }
}

bool AFirebirdCharacter::IsAiming() const
{
    const UFirebirdSession* Session = UFirebirdSession::Get(this);
    return !bDead && Input.bAimHeld && !(Session && Session->MenuOpen()) && !IsReloading() && DashT <= 0.f && EquipT <= .12f;
}

// a stick's two axes with one radial dead zone, rescaled so just past the dead zone is a small value.
// Reads the raw stick: the engine's own per-axis dead zone (0.25) stacked on ours made aim snap to the axes.
FVector2D AFirebirdCharacter::PadStick(APlayerController* PC, const FKey& X, const FKey& Y, float Dead)
{
    FVector2D V = PC->PlayerInput ? FVector2D(PC->PlayerInput->GetRawKeyValue(X), PC->PlayerInput->GetRawKeyValue(Y))
                                  : FVector2D(PC->GetInputAnalogKeyState(X), PC->GetInputAnalogKeyState(Y));
    const float Len = V.Size();
    if (Len < Dead) return FVector2D::ZeroVector;
    return V / Len * FMath::Min(1.f, (Len - Dead) / (1.f - Dead));
}

// which device the player is using now: a controller once any of its sticks, triggers or buttons is used;
// back to keyboard and mouse once the mouse moves or a key is pressed. The HUD shows that device's buttons.
void AFirebirdCharacter::NotePadUse(APlayerController* PC, UFirebirdSession* S)
{
    if (!S) return;
    static const FKey PadButtons[] = { EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_FaceButton_Left,
        EKeys::Gamepad_FaceButton_Top, EKeys::Gamepad_LeftShoulder, EKeys::Gamepad_RightShoulder, EKeys::Gamepad_LeftTrigger,
        EKeys::Gamepad_RightTrigger, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_DPad_Right,
        EKeys::Gamepad_Special_Right, EKeys::Gamepad_Special_Left, EKeys::Gamepad_LeftThumbstick, EKeys::Gamepad_RightThumbstick };
    bool bPad = !PadStick(PC, EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY).IsNearlyZero() || !PadStick(PC, EKeys::Gamepad_RightX, EKeys::Gamepad_RightY).IsNearlyZero();
    for (const FKey& K : PadButtons) bPad = bPad || PC->WasInputKeyJustPressed(K);
    const float Mx = PC->PlayerInput ? PC->PlayerInput->GetRawKeyValue(EKeys::MouseX) : 0.f;
    const float My = PC->PlayerInput ? PC->PlayerInput->GetRawKeyValue(EKeys::MouseY) : 0.f;
    static const FKey KeyboardMouse[] = { EKeys::W, EKeys::A, EKeys::S, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift, EKeys::LeftMouseButton,
        EKeys::RightMouseButton, EKeys::Enter, EKeys::Up, EKeys::Down, EKeys::Escape,
        EKeys::Q, EKeys::One, EKeys::Two, EKeys::Three };
    bool bKeys = FMath::Abs(Mx) + FMath::Abs(My) > 2.f;
    for (const FKey& K : KeyboardMouse) bKeys = bKeys || PC->WasInputKeyJustPressed(K);
    if (bPad) S->bUsingPad = true;
    else if (bKeys) S->bUsingPad = false;
}

// ---- the frame ------------------------------------------------------------------------------

// Winner and HallScore are replicated. Record only the local human seat, on
// both listen server and guest, once per completed round including rematches.
void AFirebirdCharacter::SavePlayResult()
{
    static const FString Folder = FPlatformMisc::GetEnvironmentVariable(TEXT("TENEO_FIREBIRD_RESULTS"));
    if (Folder.IsEmpty() || GetNetMode() == NM_Standalone || !IsLocallyControlled() ||
        !Cast<APlayerController>(GetController())) return;
    const AFBHall* Hall = AFBHall::Get(GetWorld());
    if (!Hall || Hall->Winner < 0) { bSavedPlayResult = false; return; }
    if (bSavedPlayResult) return;
    bSavedPlayResult = true;
    const TCHAR* Mode = Hall->bArena ? TEXT("Arena") : Hall->bDuel ? TEXT("Duel") :
        Hall->bRush ? TEXT("Spark Rush") : Hall->bHorde ? TEXT("Swarms") :
        Hall->bMission ? TEXT("Furnace") : Hall->bContract ? TEXT("Contract") : TEXT("Siege");
    const bool bWon = Hall->Winner == 0 || Hall->Winner == PlayerIndex + 1;
    const FDateTime Now = FDateTime::UtcNow();
    const FString Record = FString::Printf(
        TEXT("{\"v\":1,\"utc\":%lld,\"mode\":\"%s\",\"won\":%s,\"score\":%d,\"wave\":%d,\"seat\":%d}"),
        Now.ToUnixTimestamp(), Mode, bWon ? TEXT("true") : TEXT("false"), HallScore, Hall->Wave, PlayerIndex + 1);
    const FString File = Folder / (FGuid::NewGuid().ToString(EGuidFormats::Digits) + TEXT(".json"));
    const FString Temp = File + TEXT(".tmp");
    if (!IFileManager::Get().MakeDirectory(*Folder, true) ||
        !FFileHelper::SaveStringToFile(Record, *Temp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) ||
        !IFileManager::Get().Move(*File, *Temp, false))
        UE_LOG(LogFirebird, Warning, TEXT("Could not save the round in Teneo Play."));
}

void AFirebirdCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    SavePlayResult();
    // the figure and the weapon are built once we know who we are (PlayerIndex arrives by replication)
    // (replicated properties arrive before BeginPlay, but whether this one is ours can take a frame)
    if (!bBuilt) { bBuilt = true; BuildBody(); }
    if (!GunBody && IsLocallyControlled() && Cast<APlayerController>(GetController()))
    {
        BuildViewModel();
        // A short world-space trace grounds boots, cobbles and railings
        // without darkening distant facades. Preserve authored contact shadows.
        auto Ground = [](UDirectionalLightComponent* Sun)
        {
            if (!Sun || !Sun->CastShadows || Sun->ContactShadowLength > 0.f) return;
            Sun->ContactShadowLengthInWS = true;
            Sun->ContactShadowLength = 9.f;
            Sun->ContactShadowCastingIntensity = .72f;
            Sun->MarkRenderStateDirty();
            UE_LOG(LogFirebird, Display, TEXT("FB_LIGHT contact_cm=9 sun=%s"), *Sun->GetPathName());
        };
        for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
            Ground(Cast<UDirectionalLightComponent>(It->GetLightComponent()));
        if (AFBRange* Range = AFBRange::Get(GetWorld()))
            Ground(Range->FindComponentByClass<UDirectionalLightComponent>());
    }
    UpdateBody(DeltaSeconds);

    HitMarker = FMath::Max(0.f, HitMarker - DeltaSeconds);
    KillMarker = FMath::Max(0.f, KillMarker - DeltaSeconds);
    ReleaseFlash = FMath::Max(0.f, ReleaseFlash - DeltaSeconds);
    DamageFlash = FMath::Max(0.f, DamageFlash - DeltaSeconds);
    HurtDirT = FMath::Max(0.f, HurtDirT - DeltaSeconds);

    // everything below is the player's own computer: input, movement, weapons, the view
    if (!IsLocallyControlled()) return;
    FBMoment::Tick(this, DeltaSeconds);
    UCharacterMovementComponent* M = GetCharacterMovement();

    // hitstop runs on real time, since it is what slows the world down
    if (HitstopReal > 0.f)
    {
        HitstopReal -= FApp::GetDeltaTime();
        if (HitstopReal <= 0.f)
        {
            const UFirebirdSession* Session = UFirebirdSession::Get(this);
            UGameplayStatics::SetGlobalTimeDilation(this, Session ? Session->WorldSpeed() : 1.f);   // stays stopped if the pause menu is up
        }
    }

    if (!M->IsMovingOnGround() && !bDead) AirTime += DeltaSeconds;
    // Dawnheart Lantern Ward (Rank 3 >= 1): standing in a lit streetlamp's warm pool heals +4.5 HP/s
    if (HasAuthority() && !bDead && Rank(3) > 0 && Health < MaxHealth)
    {
        LanternHealAccum += DeltaSeconds;
        if (LanternHealAccum >= 0.5f)
        {
            LanternHealAccum = 0.f;
            static const FName LanternTag(TEXT("FBLantern"));
            for (TActorIterator<APointLight> LIt(GetWorld()); LIt; ++LIt)
            {
                if (!LIt->ActorHasTag(LanternTag) || !LIt->GetLightComponent() || !LIt->GetLightComponent()->IsVisible()) continue;
                if (FVector::Dist(LIt->GetActorLocation(), GetActorLocation()) <= 440.f)
                {
                    Health = FMath::Min(MaxHealth, Health + 2.25f * Rank(3));
                    break;
                }
            }
        }
    }

    if (!bAutoDriven) ReadInput();
    if (const auto* Match = UFirebirdSession::Get(this); Match && Match->RivetOpponent >= 0)
        FBRivet::Drive(this, DeltaSeconds);
    FFirebirdInput I = Input;
    if (const auto* Match = AFBHall::Get(GetWorld()); Match && Match->Together.Versus() && Match->Together.Game != EFBGame::Flags)
    {
        const auto& Round = Match->Together;
        const bool Found = Round.Game == EFBGame::Hide && !Round.Seeking(PlayerIndex) &&
            (Round.Caught & Round.Bit(PlayerIndex));
        if (Round.Blind(PlayerIndex) || Found || Match->Winner >= 0 ||
            (Round.Game == EFBGame::Festival && FBParty::Buttons(Match->Party.Key))) I = FFirebirdInput();
        I.Slot = I.Cycle = 0;
        if (Round.Game == EFBGame::Hide) I.bPing = false;
        I.bFireHeld = I.bFirePressed = I.bThrow = I.bFist = I.bBell = I.bReload = false;
        Input.bAimHeld = I.bAimHeld = false;
    }
    // one-shot presses are consumed this frame
    Input.bJump = Input.bDash = Input.bFist = Input.bCrouchPressed = Input.bFirePressed = Input.bReload = Input.bBell = Input.bUse = Input.bPing = Input.bSalute = Input.bThrow = false;
    Input.Slot = Input.Cycle = 0;
    Input.Look = FVector2D::ZeroVector;
    PingCooldown = FMath::Max(0.f, PingCooldown - DeltaSeconds);
    SaluteCooldown = FMath::Max(0.f, SaluteCooldown - DeltaSeconds);
    TinderCooldown = FMath::Max(0.f, TinderCooldown - DeltaSeconds);
    if (!bDead)
    {
        if (I.bPing && PingCooldown <= 0.f) DoPing();
        if (I.bSalute && SaluteCooldown <= 0.f) DoSalute();
        if (I.bThrow && TinderCooldown <= 0.f) ThrowTinder();
    }

    if (bDead)
    {
        DeadT += DeltaSeconds;
        CamZ = FMath::FInterpTo(CamZ, -60.f, DeltaSeconds, 3.f);
        Camera->SetRelativeLocation(FVector(0, 0, CamZ));
        const auto* Hall = AFBHall::Get(GetWorld());
        if (DeadT > 1.6f && !bRespawnSent && !(Hall && Hall->Holding(PlayerIndex)))     // held: a friend can still lift us (FBRespawn.cpp)
        {
            // retry close and fast (contract F1): this computer moves us, the host restores us
            bRespawnSent = true;
            if (Hall && Hall->bMarch) { Checkpoint = Hall->BackFor(PlayerIndex); CheckpointYaw = 0.f; }
            TeleportOwned(Checkpoint, CheckpointYaw);
            CamZ = 68.f;
            for (int32 k = 0; k < FBWeapons::Slots; ++k) LoadedFor[k] = FFBHeld();   // every gun comes back loaded
            InHandSlot = -1;
            RecoilOwed = RecoilPending = FVector2D::ZeroVector;
            FB::Sound2D(this, TEXT("respawn"));
            Server_Respawned();
        }
        return;
    }
    DeadT = 0.f;
    bRespawnSent = false;

    // fell into the pit: back to the checkpoint (allow deep Stratum -1 subway & Stratum -2 Sunken Vault down to Z = -2040)
    const bool bDeepStratum = GetWorld() && (GetWorld()->GetMapName().Contains(TEXT("Subway")) || GetWorld()->GetMapName().Contains(TEXT("Ashgate")));
    if (GetActorLocation().Z < (bDeepStratum ? -3000.f : -700.f))
    {
        // where it happened, for the play record (tools/play-record.py): the pit spot and the checkpoint left behind
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT fell at (%.0f, %.0f) from (%.0f, %.0f)"),
            GetActorLocation().X, GetActorLocation().Y, Checkpoint.X, Checkpoint.Y);
        TeleportOwned(Checkpoint, GetControlRotation().Yaw);
        Server_Fell();
        return;
    }

    // Stratum -2 Sunken Vault Taken grip: suppress voluntary movement and tilt camera during drag across wet marble
    if (VaultTakenT > 0.02f)
    {
        I.Move = FVector2D::ZeroVector;
        I.bJump = false;
        I.bDash = false;
        I.bCrouchHeld = false;
        I.bCrouchPressed = false;
        const float DragRoll = FMath::Sin(VaultTakenT * 18.f) * 14.f * VaultTakenT;
        Camera->SetRelativeRotation(FRotator(-6.f * VaultTakenT, 0.f, DragRoll));
    }
    else if (Camera)
    {
        const FRotator CurCamR = Camera->GetRelativeRotation();
        if (!CurCamR.IsNearlyZero(0.05f))
            Camera->SetRelativeRotation(FMath::RInterpTo(CurCamR, FRotator::ZeroRotator, DeltaSeconds, 12.f));
    }

    // look
    if (AController* C = GetController())
    {
        FRotator R = C->GetControlRotation();
        R.Yaw = FRotator::NormalizeAxis(R.Yaw + I.Look.X);
        R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + I.Look.Y, -89.0, 89.0);
        C->SetControlRotation(R);
    }
    const FRotator Yaw(0.f, GetControlRotation().Yaw, 0.f);
    const FVector Fwd = Yaw.Vector(), Right = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y);
    FVector Wish = Fwd * I.Move.Y + Right * I.Move.X;
    if (Wish.SizeSquared() > 1.f) Wish.Normalize();

    // ground and coyote clock
    const bool bGround = M->IsMovingOnGround();
    TimeSinceGrounded = bGround ? 0.f : TimeSinceGrounded + DeltaSeconds;
    JumpBuffer = FMath::Max(0.f, JumpBuffer - DeltaSeconds);

    // dash charges come back one at a time
    DashCharge = FMath::Min((float)DashCharges, DashCharge + DeltaSeconds / DashRecharge);

    if (I.bJump)
    {
        if (bGround || bSliding || (!bJumpConsumed && TimeSinceGrounded <= CoyoteTime))
        {
            if (!bGround && !bSliding) { CoyoteJumps++; UE_LOG(LogFirebird, Display, TEXT("FB_EVENT coyote_jump late=%.3f"), TimeSinceGrounded); }
            DoJump();
        }
        else JumpBuffer = JumpBufferTime;   // pressed a moment early: jump the instant we land
    }
    if (I.bDash && DashT <= 0.f && DashCharge >= 1.f)
    {
        DashDir = Wish.IsNearlyZero() ? Fwd : Wish.GetSafeNormal();
        StartDash();
    }

    if (DashT > 0.f)
    {
        DashT -= DeltaSeconds;
        M->Velocity = DashDir * DashSpeed;   // a straight, flat burst: in the air it hangs, like Doom Eternal
        // Budget trail actors per second. Never spawn a backlog after a slow frame.
        TrailParticles += DeltaSeconds * 54.f;
        if (TrailParticles >= 1.f)
        {
            TrailParticles = FMath::Frac(TrailParticles);
            AFBFx::Spawn(GetWorld(), GetActorLocation() + FMath::VRand() * 25.f - FVector(0, 0, 30), FRotator::ZeroRotator, FVector(7.f), FB::Limestone, .05f, 0.35f, 0.f, 0.f, FVector(0, 0, 40), 0.f, true);
        }
        if (DashT <= 0.f) EndDash();
    }
    else if (bSliding)
    {
        SlideT += DeltaSeconds;
        if (!I.bCrouchHeld || SlideT > SlideMaxTime || HorizontalSpeed() < 450.f || !M->IsMovingOnGround()) EndSlide();
        else
        {
            AddMovementInput(Wish, 0.35f);   // a little steering
            TrailParticles += DeltaSeconds * 30.f;
            if (TrailParticles >= 1.f)
            {
                TrailParticles = FMath::Frac(TrailParticles);
                AFBFx::Spawn(GetWorld(), GetActorLocation() - FVector(0, 0, 40) + FMath::VRand() * 15.f, FRotator::ZeroRotator, FVector(8.f), FB::Limestone, .05f, 0.4f, 0.f, 0.f, -GetVelocity() * 0.2f + FVector(0, 0, 60), 0.f);
            }
        }
    }
    else
    {
        AddMovementInput(Wish);
        if (I.bCrouchPressed && bGround && HorizontalSpeed() > SlideMinSpeed) StartSlide();
        else if (I.bCrouchHeld && !bIsCrouched) Crouch();
        else if (!I.bCrouchHeld && bIsCrouched) UnCrouch();
    }

    TickWeapon(DeltaSeconds, I);

    // Keep this frame's turn for the view springs after consuming the input.
    LookForView = I.Look;
    UpdateView(DeltaSeconds);
}

void AFirebirdCharacter::TeleportOwned(const FVector& To, float InYaw)
{
    SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
    GetCharacterMovement()->Velocity = FVector::ZeroVector;
    if (AController* C = GetController()) C->SetControlRotation(FRotator(0.f, InYaw, 0.f));
}

// ---- movement -------------------------------------------------------------------------------

void AFirebirdCharacter::DoJump()
{
    if (bSliding) EndSlide();
    if (bIsCrouched) UnCrouch();
    LaunchCharacter(FVector(0.f, 0.f, JumpSpeed), false, true);
    FB::Sound(this, TEXT("jump"), GetActorLocation());
    bJumpConsumed = true;
    JumpBuffer = 0.f;
}

void AFirebirdCharacter::Landed(const FHitResult& Hit)
{
    Super::Landed(Hit);
    bJumpConsumed = false;
    if (!IsLocallyControlled()) return;
    Shake += FMath::Clamp(-GetVelocity().Z / 2500.f, 0.f, 0.5f);
    FB::Sound(this, TEXT("land"), GetActorLocation(), FMath::Clamp(-GetVelocity().Z / 1200.f, 0.25f, 1.f));
    if (JumpBuffer > 0.f)
    {
        BufferedJumps++;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT buffered_jump"));
        DoJump();
    }
}

void AFirebirdCharacter::StartDash()
{
    UCharacterMovementComponent* M = GetCharacterMovement();
    if (bSliding) EndSlide();
    DashCharge -= 1.f;
    DashT = DashTime;
    Dashes++;
    M->GravityScale = 0.f;
    M->GroundFriction = 0.f;
    M->BrakingDecelerationWalking = 0.f;
    M->Velocity = DashDir * DashSpeed;
    if (M->IsMovingOnGround()) M->SetMovementMode(MOVE_Falling);   // lift off the floor so friction can't eat it
    FovKick += 10.f;
    FB::Sound(this, TEXT("dash"), GetActorLocation());
    // Pneumatic Shockwave Dash: concussive air-burst shoves back nearby Hollows and deflects incoming fireballs
    Server_DashPulse(GetActorLocation(), DashDir);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT dash charges_left=%.2f"), DashCharge);
}

void AFirebirdCharacter::Server_DashPulse_Implementation(FVector_NetQuantize At, FVector_NetQuantizeNormal Dir)
{
    if (bDead || !GetWorld()) return;
    const float Radius = 320.f + 120.f * Rank(2);   // Echo widens the pneumatic dash shockwave
    bool bDeflected = false;
    TArray<AEmberProjectile*> Bolts;
    for (TActorIterator<AEmberProjectile> It(GetWorld()); It; ++It)
        if (FVector::Dist(It->GetActorLocation(), FVector(At)) <= Radius) Bolts.Add(*It);
    for (AEmberProjectile* B : Bolts)
    {
        AFBFx::Burst(GetWorld(), B->GetActorLocation(), 6, FB::Amber, 420.f, 0.25f, 3.f, 600.f, 12.f);
        B->Destroy();
        bDeflected = true;
    }
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        if (!It->IsAlive()) continue;
        const FVector Diff = It->GetActorLocation() - FVector(At);
        const float D = Diff.Size();
        if (D > Radius || D < 1.f) continue;
        const FVector Push = (Diff.GetSafeNormal2D() * 0.7f + FVector(Dir).GetSafeNormal2D() * 0.3f).GetSafeNormal();
        It->LaunchCharacter(Push * 620.f + FVector(0.f, 0.f, 180.f), true, true);
        if (!It->IsCracked())
            It->TakeHit(FMath::Min(8.f, FMath::Max(0.f, It->Hp - 1.f)), Push, false, this);
        bDeflected = true;
    }
    if (bDeflected) Multi_DashPulse(At);
}

void AFirebirdCharacter::Multi_DashPulse_Implementation(FVector_NetQuantize At)
{
    AFBFx::Burst(GetWorld(), At, 10, FB::Limestone, 520.f, 0.24f, 3.2f, 200.f, 0.f);
    FB::Sound(this, TEXT("caster_open"), At, 0.7f, 1.45f);
}

void AFirebirdCharacter::DoPing()
{
    PingCooldown = 0.6f;
    if (!Camera || !GetWorld()) return;
    const FVector Eye = Camera->GetComponentLocation();
    const FVector End = Eye + GetControlRotation().Vector() * 6500.f;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(CoopPing), false, this);
    FHitResult Hit;
    FVector At = End;
    FString Label = TEXT("PUSH HERE");
    bool bDanger = false;
    if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, End, ECC_Visibility, Q))
    {
        At = Hit.ImpactPoint + Hit.ImpactNormal * 14.f;
        if (Cast<AHollow>(Hit.GetActor())) { Label = TEXT("FOE SPOTTED"); bDanger = true; }
        else if (Cast<AFirebirdCharacter>(Hit.GetActor())) { Label = TEXT("RIVAL HERE"); bDanger = true; }
        else if (Cast<AFBWeaponPickup>(Hit.GetActor())) { Label = TEXT("WEAPON HERE"); }
        else if (Cast<AFBLaunchVent>(Hit.GetActor())) { Label = TEXT("AIR VENT"); }
    }
    else
    {
        At = Eye + GetControlRotation().Vector() * 1400.f;
    }
    Server_Ping(At, Label, bDanger);
}

void AFirebirdCharacter::Server_Ping_Implementation(FVector_NetQuantize At, const FString& Label, bool bDanger)
{
    Multi_Ping(At, Label.Left(24), bDanger, PlayerIndex);
}

void AFirebirdCharacter::Multi_Ping_Implementation(FVector_NetQuantize At, const FString& Label, bool bDanger, int32 BySeat)
{
    const FLinearColor Col = bDanger ? FB::Crimson : FB::Amber;
    AFBFx::Burst(GetWorld(), At, 6, Col, 240.f, 0.35f, 3.f, 120.f, 12.f);
    FB::Sound2D(this, TEXT("ui_tick"), 0.75f, bDanger ? 1.55f : 1.25f);
    if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
            Hud->ShowPing(At, Label, bDanger, BySeat);
}

void AFirebirdCharacter::DoSalute()
{
    SaluteCooldown = 1.6f;
    Server_Salute();
}

void AFirebirdCharacter::Server_Salute_Implementation()
{
    static double LastAnySalute = -99.0;
    static int32 LastSaluteSeat = -1;
    static uint8 SaluteSerial = 0;
    const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
    const bool bHarmony = LastSaluteSeat >= 0 && LastSaluteSeat != PlayerIndex && (Now - LastAnySalute) <= 4.0;
    LastAnySalute = Now;
    LastSaluteSeat = PlayerIndex;
    Multi_Salute(PlayerIndex, SaluteSerial++, bHarmony);
}

void AFirebirdCharacter::Server_RespondOffer_Implementation(bool bAccept)
{
    if (bDead) return;
    if (AFBUnderworldDirector* Dir = AFBUnderworldDirector::Get(GetWorld()))
        Dir->ResolveOffer(this, bAccept);
}

void AFirebirdCharacter::Multi_Salute_Implementation(int32 BySeat, uint8 LineIndex, bool bHarmony)
{
    static const TCHAR* Lines[] = { TEXT("BURN BRIGHTER!"), TEXT("FOR ASHGATE!"), TEXT("RING THE BELLS!"), TEXT("LIGHT THE SQUARE!") };
    if (IsLocallyControlled()) { BellAnim = FMath::Max(BellAnim, 0.72f); ++SaluteCount; }
    const float Pitch = bHarmony ? 1.34f : 1.12f;
    FB::Sound(this, TEXT("release"), GetActorLocation(), 0.75f, Pitch);
    FB::Sound(this, TEXT("caster_close"), GetActorLocation(), 0.55f, Pitch * 1.48f);
    if (bHarmony && GetWorld())
    {
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            It->HarmonyUntil = GetWorld()->GetTimeSeconds() + 5.0f;
    }
    if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
    {
        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
        {
            const FString Msg = bHarmony
                ? FString::Printf(TEXT("P%d: BELL HARMONY!  (+12%% SPEED)"), BySeat + 1)
                : FString::Printf(TEXT("P%d: %s"), BySeat + 1, Lines[LineIndex % UE_ARRAY_COUNT(Lines)]);
            Hud->Say(Msg, 2.6f, bHarmony ? FBUI::Gold : FBUI::BrassBright);
        }
    }
}

void AFirebirdCharacter::IgniteNearestLantern(const FVector& Near)
{
    if (!GetWorld()) return;
    static const FName LanternTag(TEXT("FBLantern"));
    APointLight* Best = nullptr;
    float BestD = 1600.f;
    for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
    {
        if (!It->ActorHasTag(LanternTag) || !It->GetLightComponent() || It->GetLightComponent()->IsVisible()) continue;
        const float D = FVector::Dist(It->GetActorLocation(), Near);
        if (D < BestD) { Best = *It; BestD = D; }
    }
    if (Best && Best->GetLightComponent())
    {
        Best->GetLightComponent()->SetVisibility(true);
        if (AFBAshgateWorld* W = AFBAshgateWorld::Get(GetWorld()))
            W->RecordLitLantern(Best->GetFName());
        AFBFx::Burst(GetWorld(), Best->GetActorLocation(), 10, FB::Amber, 340.f, 0.4f, 3.2f, 180.f, 16.f);
        FB::Sound(this, TEXT("release"), Best->GetActorLocation(), 0.7f, 1.32f);
    }
}

const TCHAR* AFirebirdCharacter::DayNightPairMap(const UWorld* World)
{
    if (!World) return nullptr;
    const FString Name = World->GetMapName();
    if (Name.EndsWith(TEXT("L_TownTwinDay"))) return TEXT("/Game/Firebird/Maps/L_TownTwinNight");
    if (Name.EndsWith(TEXT("L_TownTwinNight"))) return TEXT("/Game/Firebird/Maps/L_TownTwinDay");
    if (Name.EndsWith(TEXT("L_TownSubwayDay"))) return TEXT("/Game/Firebird/Maps/L_TownSubwayNight");
    if (Name.EndsWith(TEXT("L_TownSubwayNight"))) return TEXT("/Game/Firebird/Maps/L_TownSubwayDay");
    if (Name.EndsWith(TEXT("L_TownCantonDay"))) return TEXT("/Game/Firebird/Maps/L_TownCantonNight");
    if (Name.EndsWith(TEXT("L_TownCantonNight"))) return TEXT("/Game/Firebird/Maps/L_TownCantonDay");
    if (Name.EndsWith(TEXT("L_TownHarborDay"))) return TEXT("/Game/Firebird/Maps/L_TownHarborNight");
    if (Name.EndsWith(TEXT("L_TownHarborNight"))) return TEXT("/Game/Firebird/Maps/L_TownHarborDay");
    if (Name.EndsWith(TEXT("L_Town"))) return TEXT("/Game/Firebird/Maps/L_TownFire");
    if (Name.EndsWith(TEXT("L_TownFire"))) return TEXT("/Game/Firebird/Maps/L_Town");
    return nullptr;
}

void AFirebirdCharacter::EndDash()
{
    UCharacterMovementComponent* M = GetCharacterMovement();
    DashT = 0.f;
    M->GravityScale = Gravity;
    M->GroundFriction = 9.f;
    M->BrakingDecelerationWalking = RunBraking;
    M->Velocity = DashDir * DashExitSpeed;
    // crouch held through a dash turns it into a slide the moment you touch down
    if (Input.bCrouchHeld && M->IsMovingOnGround()) StartSlide();
}

void AFirebirdCharacter::StartSlide()
{
    UCharacterMovementComponent* M = GetCharacterMovement();
    bSliding = true;
    SlideT = 0.f;
    Slides++;
    Crouch();
    M->MaxWalkSpeedCrouched = 2600.f;
    M->GroundFriction = 0.4f;
    M->BrakingDecelerationWalking = 450.f;
    M->MaxAcceleration = 500.f;
    const FVector V = GetVelocity();
    const float S = FMath::Max(V.Size2D(), SlideBoost);
    M->Velocity = V.GetSafeNormal2D() * S + FVector(0, 0, V.Z);
    FovKick += 5.f;
    FB::Sound(this, TEXT("slide"), GetActorLocation());
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT slide speed=%.0f"), S);
}

void AFirebirdCharacter::EndSlide()
{
    UCharacterMovementComponent* M = GetCharacterMovement();
    bSliding = false;
    M->MaxWalkSpeedCrouched = 360.f;
    M->GroundFriction = 9.f;
    M->BrakingDecelerationWalking = RunBraking;
    M->MaxAcceleration = RunAcceleration;
    if (!Input.bCrouchHeld) UnCrouch();   // stays down if you hold crouch or the ceiling is low
}

void AFirebirdCharacter::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
    Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
    CamZ += ScaledHalfHeightAdjust;   // the capsule dropped; keep the eye where it was, then ease down
    Camera->SetRelativeLocation(Camera->GetRelativeLocation() + FVector(0, 0, ScaledHalfHeightAdjust));
    if (Body) Body->SetRelativeLocation(FVector(0, 0, ScaledHalfHeightAdjust * 0.5f));
}

void AFirebirdCharacter::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
    Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
    CamZ -= ScaledHalfHeightAdjust;
    Camera->SetRelativeLocation(Camera->GetRelativeLocation() - FVector(0, 0, ScaledHalfHeightAdjust));
    if (Body) Body->SetRelativeLocation(FVector::ZeroVector);
}

// ---- combat ---------------------------------------------------------------------------------

void AFirebirdCharacter::Hitstop(float RealSeconds)
{
    // a hitstop slows the whole world, so it is a solo-only effect: in co-op it would freeze the others
    if (GetNetMode() != NM_Standalone || !IsPlayerControlled()) return;
    HitstopReal = FMath::Max(HitstopReal, RealSeconds);
    UGameplayStatics::SetGlobalTimeDilation(this, 0.05f);
}

void AFirebirdCharacter::Client_HitConfirm_Implementation(bool bBroke)
{
    ConfirmedHits++;
    HitMarker = 0.12f;
    if (bBroke) { KillMarker = 0.35f; Breaks++; }
}

AHollow* AFirebirdCharacter::ReleaseTarget() const
{
    return ReleaseTargetFrom(GetActorLocation(), GetControlRotation().Vector());
}

AHollow* AFirebirdCharacter::ReleaseTargetFrom(const FVector& From, const FVector& Look) const
{
    // generous on purpose (kids play this): a cracked Hollow close by and roughly in front
    AHollow* Best = nullptr;
    float BestD = 300.f;
    const FVector Look2D = Look.GetSafeNormal2D();
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
    {
        AHollow* H = *It;
        if (!H->IsCracked()) continue;
        const FVector To = H->GetActorLocation() - From;
        const float D = To.Size2D();
        if (D < BestD && FVector::DotProduct(To.GetSafeNormal2D(), Look2D) > 0.8f) { Best = H; BestD = D; }
    }
    return Best;
}

void AFirebirdCharacter::Punch()
{
    FistCooldown = FistInterval;
    FistAnim = 1.f;
    if (GunBody) FistLight->SetIntensity(300.f);
    FB::Sound(this, TEXT("fist_swing"), GetActorLocation());
    const FVector Fwd = GetControlRotation().Vector();
    if (AHollow* Target = ReleaseTarget())
    {
        // snap in: the release always connects once you've earned it
        const FVector To = Target->GetActorLocation() - GetActorLocation();
        GetCharacterMovement()->Velocity = To.GetSafeNormal2D() * FMath::Min(1400.f, To.Size2D() * 6.f);
        Shake += 1.0f;
    }
    Server_Punch(Camera->GetComponentLocation(), Fwd);
}

void AFirebirdCharacter::Server_Punch_Implementation(FVector_NetQuantize Eye, FVector_NetQuantizeNormal Look)
{
    if (bDead) return;
    Multi_Punch();
    AHollow* Target = ReleaseTargetFrom(GetActorLocation(), Look);
    if (!Target)
    {
        FHitResult Hit;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Fist), false, this);
        if (GetWorld()->SweepSingleByObjectType(Hit, Eye, FVector(Eye) + FVector(Look) * FistRange, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(45.f), Q))
        {
            if (DuelHit(Hit.GetActor(), 35.f)) return;
            Target = Cast<AHollow>(Hit.GetActor());
        }
    }
    if (!Target) return;
    const bool bRelease = Target->IsCracked();
    const bool bBroke = Target->TakeHit(FMath::FRandRange(8.f, 24.f), Look, true, this);
    if (bRelease)
    {
        const float Before = Health;
        Health = FMath::Min(MaxHealth, Health + RescueHealth());
        Sparks = FMath::Min(MaxSparks, Sparks + ReleaseSparks);
        Client_Released(Health - Before);
        if (const auto* Hall = AFBHall::Get(GetWorld()); Hall && !Hall->Competitive())
        {
            // The Ember Fist shares the released light with the team in Siege.
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (*It == this || It->bDead || It->Health >= It->MaxHealth) continue;
                const float Prev = It->Health;
                It->Health = FMath::Min(It->MaxHealth, Prev + RescueHealth() * .5f);
                It->Client_SharedLight(It->Health - Prev);
            }
        }
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT release by=P%d heal=%.0f health=%.0f"), PlayerIndex + 1, Health - Before, Health);
    }
    else Client_HitConfirm(bBroke);
}

void AFirebirdCharacter::Multi_Punch_Implementation()
{
    ++BodyPunchSerial;   // the native blend graph layers this over locomotion
    if (!IsLocallyControlled()) FB::Sound(this, TEXT("fist_swing"), GetActorLocation(), 0.7f);
}

void AFirebirdCharacter::Client_Released_Implementation(float Heal)
{
    LastReleaseHeal = Heal;
    ReleaseFlash = 0.8f;
    KillMarker = 0.35f;
    Releases++;
    FovKick += 8.f;
    Shake += 0.6f;
    Hitstop(0.09f);
    FB::Sound2D(this, TEXT("release"), 0.45f);   // the reward, close in your ears too
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT release_here heal=%.0f"), Heal);
}

void AFirebirdCharacter::Client_SharedLight_Implementation(float Heal)
{
    if (auto* PC = Cast<APlayerController>(GetController()))
        if (auto* HUD = Cast<AFirebirdHUD>(PC->GetHUD()))
            HUD->Say(FString::Printf(TEXT("SHARED LIGHT   +%.0f HEALTH"), Heal), 1.4f);
    FB::Sound2D(this, TEXT("release"), .35f);
}

void AFirebirdCharacter::Hurt(float Amount, const FVector& From, AActor* By)
{
    if (!HasAuthority() || bDead) return;
    if (GetWorld()->GetTimeSeconds() < ProtectedUntil) return;   // just back on your feet
    // Duel rule set "slower" etc.: scale player-on-player damage so a fight lasts long enough to move.
    if (Cast<AFirebirdCharacter>(By))
        if (const AFBHall* DuelHall = AFBHall::Get(GetWorld()); DuelHall && DuelHall->bDuel && !DuelHall->bArena)
            Amount *= FFBDuelRules::Get().Damage;
    Health -= Amount;
    const FVector At = GetActorLocation();
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT hurt P%d amount=%.0f health=%.0f at (%.0f, %.0f) from (%.0f, %.0f)"),
        PlayerIndex + 1, Amount, Health, At.X, At.Y, From.X, From.Y);
    if (Health <= 0.f)
    {
        Health = 0.f;
        bDead = true;
        UE_LOG(LogFirebird, Display, TEXT("FB_EVENT death P%d at (%.0f, %.0f) from (%.0f, %.0f)"),
            PlayerIndex + 1, At.X, At.Y, From.X, From.Y);
    }
    Client_Hurt(Amount, From, By);
}

void AFirebirdCharacter::Client_Hurt_Implementation(float Amount, FVector_NetQuantize From, AActor* By)
{
    DamageFlash = 0.45f;
    LastHurtFrom = From;
    LastHurtBy = By;
    HurtDirT = 1.f;
    Shake += 0.9f;
    FB::Sound2D(this, TEXT("ember_hit_player"), 0.8f);
    FB::Sound2D(this, TEXT("player_hurt"), 0.7f);
    if (bDead || Health <= 0.f)
    {
        FB::Sound2D(this, TEXT("player_death"));
        if (bSliding) EndSlide();
        if (DashT > 0.f) EndDash();
    }
}

void AFirebirdCharacter::Server_Fell_Implementation()
{
    Hurt(15.f, GetActorLocation() + FVector(0, 0, 100));
}

void AFirebirdCharacter::Client_SendTo_Implementation(FVector_NetQuantize To, float Yaw)
{
    TeleportOwned(To, Yaw);
}

void AFirebirdCharacter::Server_Respawned_Implementation()
{
    bDead = false;
    const auto* Hall = AFBHall::Get(GetWorld());
    const bool bLifted = Hall && Hall->Lifted(PlayerIndex);     // a friend picked you up: keep what you carry
    if (!bLifted) ResetWeapons();     // dying costs you everything you picked up: back to the plain sixgun
    Health = bLifted ? MaxHealth * .5f : MaxHealth;
    ProtectedUntil = GetWorld()->GetTimeSeconds() + 2.f;   // until you fire
    Sparks = FMath::Max(Sparks, 50);   // never retry below a fresh start (lesson 2026-09-24f)
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT respawn P%d"), PlayerIndex + 1);
}

// ---- the figure teammates see ------------------------------------------------------------------

void AFirebirdCharacter::UpdateBody(float DeltaSeconds)
{
    UpdateBodyGun();
}

// ---- the view -------------------------------------------------------------------------------

void AFirebirdCharacter::UpdateView(float DeltaSeconds)
{
    if (!GunBody) return;
    const UCharacterMovementComponent* M = GetCharacterMovement();
    // eye height eases toward standing (160 cm) or crouched (70 cm) over the floor
    const float ViewAlpha = 1.f - FMath::Exp(-14.f * DeltaSeconds);
    CamZ = FMath::Lerp(CamZ, bIsCrouched ? 24.f : 68.f, ViewAlpha);
    const float Speed = HorizontalSpeed();
    if (M->IsMovingOnGround() && !bSliding && Speed > 100.f)
    {
        // a footstep on every stride (each half bob cycle), rotating three
        const int32 Before = FMath::FloorToInt(BobPhase / PI);
        BobPhase += DeltaSeconds * Speed / 95.f;
        if (FMath::FloorToInt(BobPhase / PI) != Before)
        {
            static const TCHAR* Steps[3] = { TEXT("footstep_1"), TEXT("footstep_2"), TEXT("footstep_3") };
            FB::Sound(this, Steps[FMath::Abs(Before) % 3], GetActorLocation() - FVector(0, 0, 80), 0.5f);
        }
    }
    const float BobAmt = M->IsMovingOnGround() && !bSliding ? FMath::Clamp(Speed / RunSpeed, 0.f, 1.f) * FMath::Lerp(1.f, 0.2f, AimBlend) : 0.f;
    Shake *= FMath::Exp(-DeltaSeconds * 9.f);
    const FVector TargetShake = Shake > 0.005f ? FMath::VRand() * FMath::Min(Shake, 1.5f) * 1.4f : FVector::ZeroVector;
    ShakeOffset = FMath::Lerp(ShakeOffset, TargetShake, 1.f - FMath::Exp(-42.f * DeltaSeconds));
    Camera->SetRelativeLocation(FVector(0.f, 0.f, CamZ + FMath::Sin(BobPhase * 2.f) * 0.85f * BobAmt) + ShakeOffset);

    // Hold right mouse / LT for a closer, steadier view down the sights; letting go eases back.
    FovKick *= FMath::Exp(-DeltaSeconds * 7.f);
    const float TargetFov = Fov * FMath::Lerp(1.f, AimZoom, FMath::SmoothStep(0.f, 1.f, AimBlend)) + FMath::Min(FovKick, 7.f) + (DashT > 0.f ? 3.f : 0.f);
    Camera->SetFieldOfView(FMath::Lerp(Camera->FieldOfView, TargetFov, 1.f - FMath::Exp(-26.f * DeltaSeconds)));

    // a lean into slides; only a breath of lean on strafes, so the horizon stays put while aiming
    const float Strafe = FVector::DotProduct(GetVelocity(), FRotationMatrix(GetControlRotation()).GetScaledAxis(EAxis::Y)) / RunSpeed;
    CamRoll = FMath::Lerp(CamRoll, bSliding ? -2.f : Strafe * 0.3f * (1.f - AimBlend), 1.f - FMath::Exp(-8.f * DeltaSeconds));
    if (AController* C = GetController())
    {
        FRotator R = C->GetControlRotation();
        R.Roll = CamRoll;
        C->SetControlRotation(R);
    }

    // the weapon: walk bob, recoil kick; the fist punches in and the gun dips out of its way
    float Dip = 0.f;
    if (FistAnim > 0.f)
    {
        FistAnim = FMath::Max(0.f, FistAnim - DeltaSeconds / 0.22f);
        const float K = FMath::Sin((1.f - FistAnim) * PI);
        Fist->SetVisibility(FistAnim > 0.f);
        Fist->SetRelativeLocation(FVector(22.f + 48.f * K, -18.f + 10.f * K, -22.f + 8.f * K));
        FistLight->SetIntensity(300.f * K);
        Dip = 10.f * K;
    }
    else if (Fist->IsVisible()) Fist->SetVisibility(false);
    if (BellAnim > 0.f && HandBell)
    {
        BellAnim = FMath::Max(0.f,BellAnim-DeltaSeconds/.54f);
        const float Swing = FMath::Sin(BellAnim*PI);
        HandBell->SetVisibility(BellAnim>0.f);
        HandBell->SetRelativeLocation(FVector(35,-19,-33+24*Swing));
        HandBell->SetRelativeRotation(FRotator(24*Swing,0,35*FMath::Sin(2*PI*BellAnim)));
    }
    if (ShownBlessings != Blessings)
    {
        if (Blessings && ShownBlessings >= 0) FB::Sound2D(this,TEXT("ui_tick"),.85f,1.3f);
        ShownBlessings = Blessings;
    }
    ViewRig->SetRelativeLocation(FVector(0.f, FMath::Sin(BobPhase) * 1.4f * BobAmt, -FMath::Abs(FMath::Cos(BobPhase)) * 1.2f * BobAmt - (bSliding ? 3.f : 0.f) - Dip));
    ViewRig->SetRelativeRotation(FRotator(0.f, 0.f, bSliding ? -8.f : 0.f));
    MuzzleLight->SetIntensity(MuzzleLight->Intensity * FMath::Exp(-DeltaSeconds * 40.f));
    UpdateWeapon(DeltaSeconds);
}
