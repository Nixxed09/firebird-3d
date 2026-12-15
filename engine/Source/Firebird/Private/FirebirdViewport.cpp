#include "FirebirdViewport.h"
#include "FirebirdSession.h"

bool UFirebirdViewport::InputChar(FViewport* InViewport, int32 ControllerId, TCHAR Character)
{
    if (UFirebirdSession* Session = UFirebirdSession::Get(this); Session && Session->EditingRoom() && (Character >= 32 || Character == 8))
    {
        Session->TypeRoomChar(Character);
        return true;
    }
    return Super::InputChar(InViewport, ControllerId, Character);
}
