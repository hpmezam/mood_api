from fastapi import Depends, HTTPException, status
from app.utils.auth import get_current_user


def require_superadmin(current_user = Depends(get_current_user)):

    if not current_user["context"]["is_superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el superadmin puede realizar esta acción"
        )

    return current_user
