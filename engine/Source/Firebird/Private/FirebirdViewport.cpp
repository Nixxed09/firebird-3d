#include "FirebirdViewport.h"
#include "FirebirdSession.h"

bool UFirebirdViewport::InputChar(FViewport* InViewport, int32 ControllerId, TCHAR Character)
{
    if (UFirebirdSession* S = UFirebirdSession::Get(this); S && S->EditingRoom() && (Character >= 32 || Character == 8))
    {
        S->TypeRoomChar(Character);
        return true;
    }
    return Super::InputChar(InViewport, ControllerId, Character);
}
