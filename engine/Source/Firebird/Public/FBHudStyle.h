#pragma once

#include "CoreMinimal.h"

// Turn-of-the-century Ashgate palette (1870-1910 Tartaria / Great Fires):
// wrought iron, aged walnut, burnished brass, parchment ivory, oxblood wax, copper patina.
// Zero neon: light reads like sunlit brass, firelight, and weathered copper domes.
namespace FBUI
{
    // picked as sRGB (what the eye sees), stored linear (what the canvas wants)
    const FLinearColor Soot      = FLinearColor::FromSRGBColor(FColor(21, 15, 11));     // wrought iron / charred walnut plate
    const FLinearColor IronTop   = FLinearColor::FromSRGBColor(FColor(38, 28, 20));     // top bevel of a dark plaque
    const FLinearColor IronDeep  = FLinearColor::FromSRGBColor(FColor(14, 10, 7));      // recessed trough / shadow
    const FLinearColor Ember     = FLinearColor::FromSRGBColor(FColor(226, 116, 34));   // warm lantern fire
    const FLinearColor Gold      = FLinearColor::FromSRGBColor(FColor(238, 192, 82));   // burnished solar gilt
    const FLinearColor BrassBright = FLinearColor::FromSRGBColor(FColor(228, 194, 124));// sunlit brass highlight
    const FLinearColor Brass     = FLinearColor::FromSRGBColor(FColor(188, 150, 88));   // architectural brass frame
    const FLinearColor BrassDark = FLinearColor::FromSRGBColor(FColor(102, 76, 44));    // oxidized bronze / dark trim
    const FLinearColor Copper    = FLinearColor::FromSRGBColor(FColor(178, 102, 58));   // hammered copper (cartridge tips)
    const FLinearColor Aether    = FLinearColor::FromSRGBColor(FColor(138, 170, 160));  // weathered copper-dome patina (Riley / restored)
    const FLinearColor PatinaDark= FLinearColor::FromSRGBColor(FColor(62, 84, 78));     // dark verdigris fill
    const FLinearColor Moss      = FLinearColor::FromSRGBColor(FColor(132, 162, 92));   // dyed moss cloth (Dawnheart)
    const FLinearColor Cream     = FLinearColor::FromSRGBColor(FColor(244, 232, 206));  // warm parchment ivory
    const FLinearColor Parchment = FLinearColor::FromSRGBColor(FColor(218, 198, 162));  // aged paper / keycap face
    const FLinearColor Muted     = FLinearColor::FromSRGBColor(FColor(168, 148, 118));  // warm sepia subtitle
    const FLinearColor Blood     = FLinearColor::FromSRGBColor(FColor(218, 56, 42));    // bright danger crimson
    const FLinearColor HealthBar = FLinearColor::FromSRGBColor(FColor(186, 42, 34));    // deep wax-seal oxblood bar
    const FLinearColor Plate2    = FLinearColor::FromSRGBColor(FColor(38, 24, 15));     // menu button plate
    const FLinearColor PlateSel  = FLinearColor::FromSRGBColor(FColor(98, 52, 22));     // selected brass-warmed row
    inline FLinearColor A(FLinearColor C, float Alpha) { C.A *= Alpha; return C; }
}
