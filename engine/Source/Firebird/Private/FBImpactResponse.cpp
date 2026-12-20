#include "FBImpactResponse.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

FBImpact::FResponse FBImpact::Resolve(EBody Body, FName Part, bool bMelee)
{
    const float Scale = bMelee ? 1.35f : 1.f;
    if (Part == TEXT("ember"))
        return {EFBImpactSurface::Fire, TEXT("crack"), 1.3f, 1.f};
    if (Body == EBody::Clockwork)
        return {EFBImpactSurface::Brass, TEXT("caster_chamber"), .84f, Scale};
    if (Body == EBody::Shell)
        return {EFBImpactSurface::Stone, TEXT("spark_hit_wall"), .82f, Scale};
    if (Part == TEXT("head"))
        return {EFBImpactSurface::Brass, TEXT("caster_close"), 1.65f, Scale};
    return {EFBImpactSurface::Cloth, TEXT("spark_hit_hollow"), 1.f, Scale};
}

bool FBImpact::Record(FMarks& Marks, const USkeletalMeshComponent& Mesh, const FHitResult& Hit)
{
    const USkeletalMesh* Art = Mesh.GetSkeletalMeshAsset();
    if (!Art || Hit.BoneName.IsNone() || Hit.BoneName == TEXT("ember")) return false;
    const FReferenceSkeleton& Skeleton = Art->GetRefSkeleton();
    if (!Skeleton.GetRefBonePose().IsValidIndex(Hit.Item)) return false;

    // Approximate inverse skinning by the bone that owns the struck capsule.
    // Bias just inside that capsule so a loose coat still catches the mark.
    const FVector At = Hit.ImpactPoint - Hit.ImpactNormal * (5.f * Mesh.GetComponentScale().GetAbsMax());
    const FVector Local = Mesh.GetBoneTransform(Hit.Item).InverseTransformPosition(At);
    FTransform Rest = FTransform::Identity;
    for (int32 I = Hit.Item; I != INDEX_NONE; I = Skeleton.GetParentIndex(I))
        Rest *= Skeleton.GetRefBonePose()[I];
    const FVector Center = Rest.TransformPosition(Local);
    if (Center.ContainsNaN()) return false;

    // A second round in the same spot must not evict an unrelated scar.
    const int32 Near = Marks.IndexOfByPredicate([&](const FVector& P) { return FVector::DistSquared(P, Center) < 36.; });
    if (Near != INDEX_NONE) Marks.RemoveAt(Near, 1, EAllowShrinking::No);
    if (Marks.Num() >= Capacity) Marks.Pop(EAllowShrinking::No);
    Marks.Insert(FVector_NetQuantize10(Center), 0);
    return true;
}

void FBImpact::Apply(const FMarks& Marks, UMaterialInstanceDynamic& Material)
{
    static const FName Names[] = { TEXT("ImpactA"), TEXT("ImpactB") };
    static_assert(UE_ARRAY_COUNT(Names) == Capacity);
    for (int32 I = 0; I < Capacity; ++I)
    {
        const FVector P = Marks.IsValidIndex(I) ? FVector(Marks[I]) : FVector(10000.);
        Material.SetVectorParameterValue(Names[I], FLinearColor(P.X, P.Y, P.Z, 1.f));
    }
}
