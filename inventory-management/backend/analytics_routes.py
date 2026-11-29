"""Favorita routes used by the existing FastAPI application."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from favorita_explorer import explorer

router = APIRouter(prefix="/analytics", tags=["Favorita explorer"])


def checked(action):
    try:
        return action()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/filters")
def filters():
    return checked(explorer.metadata)


@router.get("/explore")
def explore(request: Request):
    return checked(lambda: explorer.dashboard(dict(request.query_params)))


@router.get("/export.csv")
def export(request: Request):
    params = checked(lambda: explorer.normalize(dict(request.query_params)))
    checked(explorer.prepare)
    return StreamingResponse(explorer.export_csv(params), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="favorita-filtered.csv"'})
