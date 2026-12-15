#pragma once

#include "Engine/GameViewportClient.h"
#include "FirebirdViewport.generated.h"

// The canvas menus poll buttons. Text needs ordered, keyboard-layout-aware characters.
UCLASS()
class FIREBIRD_API UFirebirdViewport : public UGameViewportClient
{
    GENERATED_BODY()
public:
    virtual bool InputChar(FViewport* InViewport, int32 ControllerId, TCHAR Character) override;
};
