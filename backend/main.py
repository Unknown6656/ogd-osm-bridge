from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from osmpid import ElementType, OSMPID, Tag
from osmpid.core import ChangedReason, Core
from osmpid.osm_fetch_service import OsmFetchService


class TagModel(BaseModel):
    key: str
    value: str | None = None

    def to_tag(self) -> Tag:
        return Tag(self.key, self.value)

    @classmethod
    def from_tag(cls, tag: Tag) -> "TagModel":
        return cls(key=tag.key, value=tag.value)


class GenerateRequest(BaseModel):
    type: ElementType
    id: int
    tags: list[TagModel] | None = None


class OSMPIDModel(BaseModel):
    type: ElementType
    id: int
    version: int
    latest_child_timestamp: datetime | None
    tags: list[TagModel]

    @classmethod
    def from_osmpid(cls, pid: OSMPID) -> "OSMPIDModel":
        return cls(
            type=pid.type,
            id=pid.id,
            version=pid.version,
            latest_child_timestamp=pid.latest_child_timestamp,
            tags=[TagModel.from_tag(t) for t in pid.tags],
        )


class ValidateRequest(BaseModel):
    osmpid: str


class ChangedReasonModel(BaseModel):
    version_changed: bool
    child_changed: bool
    tag_changed: bool

    @classmethod
    def from_reason(cls, r: ChangedReason) -> "ChangedReasonModel":
        return cls(
            version_changed=r.version_changed,
            child_changed=r.child_changed,
            tag_changed=r.tag_changed,
        )


class ValidateResponse(BaseModel):
    status: str
    osmpid: OSMPIDModel | None = None
    changed_reason: ChangedReasonModel | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    with OsmFetchService() as service:
        app.state.core = Core(service)
        yield


app = FastAPI(lifespan=lifespan)


@app.post("/generate", response_model=OSMPIDModel)
def generate(req: GenerateRequest) -> OSMPIDModel:
    core: Core = app.state.core
    tags = [t.to_tag() for t in req.tags] if req.tags else None
    pid = core.generate(req.type, req.id, tags)
    if pid is None:
        raise HTTPException(status_code=404, detail="Element unknown or deleted")
    return OSMPIDModel.from_osmpid(pid)


@app.post("/validate", response_model=ValidateResponse)
def validate(req: ValidateRequest) -> ValidateResponse:
    core: Core = app.state.core
    try:
        pid = OSMPID(req.osmpid)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result = core.validate(pid)
    return ValidateResponse(
        status=result.status,
        osmpid=OSMPIDModel.from_osmpid(result.osmpid) if result.osmpid else None,
        changed_reason=ChangedReasonModel.from_reason(result.changed_reason)
        if result.changed_reason
        else None,
    )
