#include "FBBotArmor.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FBBellkeeper.h"
#include "FBHound.h"
#include "ForgeTitan.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

namespace
{
// A raised ridge and bevel around a convex outline. Points are in centimetres
// in the standing pose: forward, across, height above the feet.
struct FPlateBatch
{
    TArray<FVector> Vertices, Normals;
    TArray<int32> Indices;

    void Face(FVector A, FVector B, FVector C)
    {
        FVector Normal = FVector::CrossProduct(C-A, B-A).GetSafeNormal();
        if (Normal.X * A.X < 0) { Swap(B,C); Normal = -Normal; }
        const int32 I = Vertices.Num();
        Vertices.Append({A,B,C});
        Normals.Append({Normal,Normal,Normal});
        Indices.Append({I,I+1,I+2});
    }

    void Plate(double Side, double Rise, std::initializer_list<FVector> Points)
    {
        FVector Center = FVector::ZeroVector;
        for (const auto& P : Points) Center += P;
        Center /= double(Points.size());
        Center.Y *= Side;
        Rise *= FMath::Sign(Center.X);
        FVector A = *(Points.end()-1);
        A.Y *= Side;
        for (FVector B : Points)
        {
            B.Y *= Side;
            const FVector InnerA = FMath::Lerp(A,Center,.16) + FVector(Rise*.65,0,0);
            const FVector InnerB = FMath::Lerp(B,Center,.16) + FVector(Rise*.65,0,0);
            Face(A,B,InnerB);
            Face(A,InnerB,InnerA);
            Face(InnerA,InnerB,Center + FVector(Rise,0,0));
            A = B;
        }
    }
};

struct FRegalia
{
    FPlateBatch Enamel, Metal, Fire;

    void Fit(USkeletalMeshComponent* Body, FName Bone, UMaterialInterface* Coat,
             UMaterialInterface* Edge, UMaterialInterface* Light)
    {
        const int32 Index = Body->GetBoneIndex(Bone);
        if (!ensure(Index != INDEX_NONE)) return;
        const auto& Skeleton = Body->GetSkeletalMeshAsset()->GetRefSkeleton();
        FTransform Pose = FTransform::Identity;
        for (int32 I = Index; I != INDEX_NONE; I = Skeleton.GetParentIndex(I))
            Pose *= Skeleton.GetRefBonePose()[I];
        auto* Parts = NewObject<UProceduralMeshComponent>(Body->GetOwner());
        Parts->SetupAttachment(Body, Bone);
        // Pivot the plates at their bone, not at the soles. Otherwise a scaled
        // Hound rotates a scaled full-body offset when it bows its head.
        const FQuat ToMesh = FRotator(0,90,0).Quaternion();
        const FVector Pivot = ToMesh.UnrotateVector(Pose.GetTranslation());
        Parts->SetRelativeRotation(Pose.GetRotation().Inverse() * ToMesh);
        const FVector Scale = Body->GetRelativeScale3D();
        // Imported rigs may carry a metres-to-centimetres scale at the root.
        Parts->SetRelativeScale3D(FVector(Scale.Y / Scale.X, Scale.X / Scale.Y, 1) / Pose.GetScale3D());
        Parts->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Parts->SetGenerateOverlapEvents(false);
        Parts->SetCanEverAffectNavigation(false);
        Parts->SetCastShadow(false);
        Parts->PrimaryComponentTick.bCanEverTick = false;
        Parts->SetCullDistance(4500.f);
        auto Add = [Parts, Pivot](int32 Slot, FPlateBatch& Batch, UMaterialInterface* Material)
        {
            for (FVector& V : Batch.Vertices) V -= Pivot;
            Parts->CreateMeshSection(Slot, Batch.Vertices, Batch.Indices, Batch.Normals, {}, {}, {}, false);
            Parts->SetMaterial(Slot, Material);
        };
        Add(0, Enamel, Coat);
        Add(1, Metal, Edge);
        Add(2, Fire, Light);
        Parts->RegisterComponent();
    }
};
}

void FBEquipBotArmor(USkeletalMeshComponent* Body, UMaterialInterface* Light)
{
    const auto* Owner = Body->GetOwner();
    if (Owner->GetNetMode() == NM_DedicatedServer || !Light) return;
    const bool Rival = Owner->IsA<AFirebirdCharacter>();
    const bool Hound = Owner->IsA<AFBHound>();
    const bool Bell = Owner->IsA<AFBBellkeeper>();
    const bool Titan = Owner->IsA<AForgeTitan>();
    const FLinearColor Tint = Rival ? FLinearColor(.025f,.14f,.32f) :
        Hound ? FLinearColor(.32f,.044f,.012f) : Bell ? FLinearColor(.042f,.095f,.19f) :
        Titan ? FLinearColor(.11f,.033f,.016f) : FLinearColor(.095f,.035f,.065f);
    auto* Coat = FB::MakeSurface(Body, Tint, .13f, .32f, .48f);
    auto* Edge = FB::MakeSurface(Body, Bell ? FLinearColor(.62f,.78f,.92f) :
        FLinearColor(.95f,.47f,.105f), .18f, .27f, .64f);
    FRegalia Mask, Mantle;
    const double Eye = Rival ? 158 : 171;
    const double Front = Rival ? 18 : 25;
    const double Breast = Rival ? 115 : 130;
    for (double S : {-1., 1.})
    {
        // Cheek blades frame the existing slit. A forked brow sweeps out to the temples.
        Mask.Enamel.Plate(S, 2, {{Front,2,Eye-3},{Front-4,15,Eye-1},{Front-8,14,Eye-15},{Front-2,7,Eye-19}});
        Mask.Metal.Plate(S, 1, {{Front+1,2,Eye+1},{Front-2,10,Eye+8},{Front-12,19,Eye+11},{Front-4,12,Eye+3}});
        Mask.Fire.Plate(S, .8, {{Front+1,1,Eye},{Front-2,13,Eye+3},{Front-2,11,Eye},{Front,3,Eye-1.5}});
        for (int J=0; J<3; ++J)
        {
            const double Z = Eye-5-J*3;
            Mask.Metal.Plate(S, .6, {{Front,5,Z},{Front-2,12,Z+2},{Front-2,11,Z+.5},{Front,5,Z-1}});
        }
        // Each family has a different silhouette above the mask.
        const double Reach = Hound ? 34 : Bell ? 19 : Rival ? 27 : Titan ? 32 : 22;
        const double Height = Hound ? 20 : Bell ? 29 : Rival ? 19 : Titan ? 37 : 14;
        Mask.Enamel.Plate(S, 3, {{14,10,Eye+3},{5,Reach,Eye+Height},{2,19,Eye-4},{10,13,Eye-7}});
        Mask.Metal.Plate(S, 1, {{16,10,Eye+5},{5,Reach,Eye+Height},{12,17,Eye+8}});
        Mask.Fire.Plate(S, .7, {{15,14,Eye+2},{10,Reach-3,Eye+Height-5},{13,17,Eye+2}});
        // Overlapping flight feathers on the rival, scalloped pauldrons on the keepers.
        const int Count = Rival || Titan ? 4 : 3;
        for (int I=0; I<Count; ++I)
        {
            const double Z = Breast+14-I*6;
            const double Tip = (Rival ? 53 : Titan ? 57 : Hound ? 46 : 43)-I*2;
            const double Lift = (Rival ? 15 : Bell ? -6 : Titan ? 12 : 4)-I*2;
            const double X = 22-I;
            Mantle.Enamel.Plate(S, 3.5, {{X,12,Z},{X-5,26,Z+6},{8,Tip,Z+Lift},{X-6,31,Z-7},{X,19,Z-7}});
            Mantle.Metal.Plate(S, 1, {{X+1,12,Z},{X-4,26,Z+6.8},{9,Tip,Z+Lift},{X-2,26,Z+4}});
            Mantle.Fire.Plate(S, .5, {{X+1,22,Z-2},{X,29,Z+1},{X+1,25,Z-3}});
        }
        // A ribbed breastplate leaves an opening for the original glowing heart.
        for (int I=0; I<3; ++I)
        {
            const double Z = Breast+1-I*7;
            const double X = 25-I*1.5;
            Mantle.Enamel.Plate(S, 2, {{X,5,Z},{X-4,22-I*1.,Z+6},{X-5,19-I*1.,Z},{X,6,Z-5}});
            Mantle.Metal.Plate(S, .8, {{X+1,5,Z},{X-3,22-I*1.,Z+6},{X+1,6,Z-2}});
        }
        // A swept, split mantle across the back, with a luminous centre seam.
        for (int I=0; I<3; ++I)
        {
            const double Z = Breast+13-I*8;
            const double X = Rival ? -18 : -24;
            const double Wing = 37-4*I;
            Mantle.Enamel.Plate(S, 3, {{X,1,Z-5},{X+6,Wing,Z+6},{X+4,Wing-6,Z-5},{X,4,Z-13}});
            Mantle.Metal.Plate(S, 1, {{X-1,2,Z-5},{X+6,Wing,Z+6},{X-2,9,Z-5}});
            Mantle.Fire.Plate(S, .8, {{X-2,1,Z-5},{X-3,5,Z-6},{X-1,1,Z-12}});
        }
    }
    Mask.Metal.Plate(1, 2, {{Front,0,Eye+2},{Front-2,5,Eye+9},{Front-6,0,Eye+16},{Front-2,-5,Eye+9}});
    Mask.Fire.Plate(1, 1, {{Front+2,0,Eye+5},{Front+1,2,Eye+9},{Front,0,Eye+13},{Front+1,-2,Eye+9}});
    Mask.Fit(Body, TEXT("head"), Coat, Edge, Light);
    Mantle.Fit(Body, TEXT("chest"), Coat, Edge, Light);
}
