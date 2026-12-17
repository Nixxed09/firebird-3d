#pragma once

#include "CoreMinimal.h"

// the palette: soot plates, brass labels, ember rim, gold numbers (STYLE_GUIDE, the cover)
namespace FBUI
{
    // picked as sRGB (what the eye sees), stored linear (what the canvas wants)
    const FLinearColor Soot = FLinearColor::FromSRGBColor(FColor(20, 11, 7));
    const FLinearColor Ember = FLinearColor::FromSRGBColor(FColor(255, 122, 23));
    const FLinearColor Gold = FLinearColor::FromSRGBColor(FColor(255, 201, 74));
    const FLinearColor Aether = FLinearColor::FromSRGBColor(FColor(160, 180, 182));
    const FLinearColor Brass = FLinearColor::FromSRGBColor(FColor(201, 162, 106));
    const FLinearColor Cream = FLinearColor::FromSRGBColor(FColor(245, 234, 213));
    const FLinearColor Blood = FLinearColor::FromSRGBColor(FColor(240, 64, 44));
    const FLinearColor HealthBar = FLinearColor::FromSRGBColor(FColor(214, 50, 36));
    const FLinearColor Plate2 = FLinearColor::FromSRGBColor(FColor(38, 20, 11));     // a menu button
    const FLinearColor PlateSel = FLinearColor::FromSRGBColor(FColor(92, 40, 12));   // the chosen one
    inline FLinearColor A(FLinearColor C, float Alpha) { C.A *= Alpha; return C; }
}
