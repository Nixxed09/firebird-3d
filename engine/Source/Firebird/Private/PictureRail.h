#pragma once

#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "GameFramework/HUD.h"
#include "ImageUtils.h"

// A focusable row of pictures for a UE Canvas HUD. All coordinates are device pixels.
// The caller owns labels, palette, actions, hit tests and GC-visible texture storage.
namespace PictureRail
{
    struct FSlot
    {
        FVector2D Min, Max;
        float Focus;
    };

    template<class Paint>
    void Layout(int32 Count, int32 Selected, TArray<float>& Weights, float Dt,
        float X, float Y, float Width, float Height, float Gap, float Expansion, Paint Draw)
    {
        if (Count <= 0) return;
        const bool Reset = Weights.Num() != Count || Dt <= 0.f;
        Weights.SetNumZeroed(Count);
        float Total = Count;
        for (int32 I = 0; I < Count; ++I)
        {
            const float Target = I == Selected ? 1.f : 0.f;
            Weights[I] = Reset ? Target : FMath::FInterpTo(Weights[I], Target, Dt, 14.f);
            Total += Expansion * Weights[I];
        }
        const float Unit = (Width - Gap * (Count - 1)) / Total;
        for (int32 I = 0; I < Count; ++I)
        {
            const float W = Unit * (1.f + Expansion * Weights[I]);
            Draw(I, FSlot{{X,Y}, {X+W,Y+Height}, Weights[I]});
            X += W + Gap;
        }
    }

    inline UTexture2D* Load(TMap<FString, TObjectPtr<UTexture2D>>& Cache, const FString& Path)
    {
        if (const auto* Found = Cache.Find(Path)) return Found->Get();
        UTexture2D* Art = FImageUtils::ImportFileAsTexture2D(Path);
        Cache.Add(Path, Art);
        return Art;
    }

    inline void Cover(AHUD& Hud, UTexture2D* Image, float X, float Y, float Width, float Height,
                      float Zoom = 1.f, float FocusX = .5f, float FocusY = .5f)
    {
        if (!Image || !Image->GetResource() || Width <= 0.f || Height <= 0.f) return;
        const float Ratio = (Width * Image->GetSizeY()) / (Height * Image->GetSizeX());
        const float U = FMath::Min(1.f, Ratio) / Zoom, V = FMath::Min(1.f, 1.f / Ratio) / Zoom;
        Hud.DrawTexture(Image, X,Y,Width,Height, (1.f-U)*FocusX,(1.f-V)*FocusY,U,V);
    }

    inline void CoverAlpha(UCanvas* Canvas, UTexture2D* Image, float X, float Y, float Width, float Height,
                           float Alpha, float Zoom = 1.f, float FocusX = .5f, float FocusY = .5f)
    {
        if (!Canvas || !Image || !Image->GetResource() || Width <= 0.f || Height <= 0.f || Alpha <= 0.005f) return;
        const float Ratio = (Width * Image->GetSizeY()) / (Height * Image->GetSizeX());
        const float U = FMath::Min(1.f, Ratio) / Zoom, V = FMath::Min(1.f, 1.f / Ratio) / Zoom;
        const float U0 = (1.f - U) * FocusX, V0 = (1.f - V) * FocusY;
        FCanvasTileItem Tile(FVector2D(X, Y), Image->GetResource(), FVector2D(Width, Height),
            FVector2D(U0, V0), FVector2D(U0 + U, V0 + V), FLinearColor(1.f, 1.f, 1.f, FMath::Clamp(Alpha, 0.f, 1.f)));
        Tile.BlendMode = SE_BLEND_Translucent;
        Canvas->DrawItem(Tile);
    }
}
