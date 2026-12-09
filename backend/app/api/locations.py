from typing import Optional, List, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict

from app.core.database import get_db
from app.models.location import Country, StateProvince, District, MandalTehsil, CityTown, PostalCode
from app.models.job import Job

router = APIRouter(prefix="/locations", tags=["Geographic Database"])


async def _require_active_parent(db: AsyncSession, model: Any, record_id: int, label: str) -> Any:
    record = (await db.execute(select(model).where(model.id == record_id, model.is_active.is_(True)))).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Active {label} not found.")
    return record

class CountryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    iso2: str
    iso3: str
    phone_code: str
    region: str
    currency_code: str
    flag_emoji: Optional[str] = None
    is_active: bool
    active_jobs_count: int = 0


class StateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    country_id: int
    name: str
    code: Optional[str] = None
    is_active: bool


class DistrictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    state_id: int
    name: str
    is_active: bool


class MandalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    district_id: int
    name: str
    is_active: bool


class CityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    state_id: int
    district_id: Optional[int] = None
    name: str
    is_active: bool


class PostalCodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    city_id: Optional[int] = None
    district_id: Optional[int] = None
    mandal_id: Optional[int] = None
    pin_code: str
    locality_name: Optional[str] = None


@router.get("/countries", response_model=List[CountryResponse])
async def list_countries(
    region: Optional[str] = Query(None, description="Asia, Europe, North America, etc."),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch active countries."""
    conditions = [Country.is_active == True]
    if region:
        conditions.append(Country.region == region)

    stmt = select(Country).where(and_(*conditions)).order_by(Country.name.asc())
    countries = (await db.execute(stmt)).scalars().all()

    # Optimized aggregate query to eliminate N+1 overhead
    job_counts_stmt = (
        select(Job.country, func.count(Job.id))
        .where(
            Job.status == "PUBLISHED",
            (Job.application_deadline.is_(None) | (Job.application_deadline > datetime.now(timezone.utc))),
        )
        .group_by(Job.country)
    )
    job_counts_res = await db.execute(job_counts_stmt)
    job_counts = dict(job_counts_res.all())

    response_items = []
    for c in countries:
        active_jobs = job_counts.get(c.name, 0)

        item = CountryResponse(
            id=c.id,
            name=c.name,
            iso2=c.iso2,
            iso3=c.iso3,
            phone_code=c.phone_code,
            region=c.region,
            currency_code=c.currency_code,
            flag_emoji=c.flag_emoji,
            is_active=c.is_active,
            active_jobs_count=active_jobs
        )
        response_items.append(item)

    return response_items


@router.get("/states", response_model=List[StateResponse])
async def list_states(
    country_id: Optional[int] = Query(None),
    country: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch states/provinces by country query param."""
    return await _fetch_states(db, country_id=country_id, country_name=country)


@router.get("/states/{country_id}", response_model=List[StateResponse])
async def get_states_by_country_id(
    country_id: int = Path(..., description="Country ID"),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch states/provinces by country path parameter."""
    return await _fetch_states(db, country_id=country_id)


async def _fetch_states(db: AsyncSession, country_id: Optional[int] = None, country_name: Optional[str] = None) -> List[StateResponse]:
    conditions = [StateProvince.is_active.is_(True), Country.is_active.is_(True)]
    if country_id is not None:
        await _require_active_parent(db, Country, country_id, "country")
        conditions.append(StateProvince.country_id == country_id)
    if country_name:
        conditions.append(Country.name.ilike(f"%{country_name.strip()}%"))

    stmt = select(StateProvince).join(Country, Country.id == StateProvince.country_id)
    if country_name and not (await db.execute(select(Country.id).where(Country.is_active.is_(True), Country.name.ilike(f"%{country_name.strip()}%")))).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active country not found.")
    stmt = stmt.where(and_(*conditions)).order_by(StateProvince.name.asc())
    states = (await db.execute(stmt)).scalars().all()
    return [StateResponse.model_validate(s) for s in states]


@router.get("/districts", response_model=List[DistrictResponse])
async def list_districts(
    state_id: Optional[int] = Query(None),
    state: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch districts by state query parameter."""
    return await _fetch_districts(db, state_id=state_id, state_name=state)


@router.get("/districts/{state_id}", response_model=List[DistrictResponse])
async def get_districts_by_state_id(
    state_id: int = Path(..., description="State ID"),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch districts by state path parameter."""
    return await _fetch_districts(db, state_id=state_id)


async def _fetch_districts(db: AsyncSession, state_id: Optional[int] = None, state_name: Optional[str] = None) -> List[DistrictResponse]:
    conditions = [District.is_active.is_(True), StateProvince.is_active.is_(True), Country.is_active.is_(True)]
    if state_id is not None:
        await _require_active_parent(db, StateProvince, state_id, "state/province")
        conditions.append(District.state_id == state_id)
    if state_name:
        conditions.append(StateProvince.name.ilike(f"%{state_name.strip()}%"))

    stmt = select(District).join(StateProvince, StateProvince.id == District.state_id).join(Country, Country.id == StateProvince.country_id)
    if state_name and not (await db.execute(select(StateProvince.id).where(StateProvince.is_active.is_(True), StateProvince.name.ilike(f"%{state_name.strip()}%")))).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active state/province not found.")
    stmt = stmt.where(and_(*conditions)).order_by(District.name.asc())
    districts = (await db.execute(stmt)).scalars().all()
    return [DistrictResponse.model_validate(d) for d in districts]


@router.get("/mandals", response_model=List[MandalResponse])
async def list_mandals(
    district_id: Optional[int] = Query(None, description="District ID"),
    district: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch mandals/tehsils by district query parameter."""
    return await _fetch_mandals(db, district_id=district_id, district_name=district)


@router.get("/mandals/{district_id}", response_model=List[MandalResponse])
async def get_mandals_by_district_id(
    district_id: int = Path(..., description="District ID"),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch mandals/tehsils by district path parameter."""
    return await _fetch_mandals(db, district_id=district_id)


async def _fetch_mandals(db: AsyncSession, district_id: Optional[int] = None, district_name: Optional[str] = None) -> List[MandalResponse]:
    conditions = [MandalTehsil.is_active.is_(True), District.is_active.is_(True), StateProvince.is_active.is_(True), Country.is_active.is_(True)]
    if district_id is not None:
        await _require_active_parent(db, District, district_id, "district")
        conditions.append(MandalTehsil.district_id == district_id)
    if district_name:
        conditions.append(District.name.ilike(f"%{district_name.strip()}%"))

    stmt = select(MandalTehsil).join(District, District.id == MandalTehsil.district_id).join(StateProvince, StateProvince.id == District.state_id).join(Country, Country.id == StateProvince.country_id)
    if district_name and not (await db.execute(select(District.id).where(District.is_active.is_(True), District.name.ilike(f"%{district_name.strip()}%")))).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active district not found.")
    stmt = stmt.where(and_(*conditions)).order_by(MandalTehsil.name.asc())
    mandals = (await db.execute(stmt)).scalars().all()
    return [MandalResponse.model_validate(m) for m in mandals]


@router.get("/cities", response_model=List[CityResponse])
async def list_cities(
    state_id: Optional[int] = Query(None),
    state: Optional[str] = Query(None),
    district_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch cities/towns by state and optional district query params."""
    return await _fetch_cities(db, state_id=state_id, state_name=state, district_id=district_id)


@router.get("/cities/{state_id}", response_model=List[CityResponse])
async def get_cities_by_state_id(
    state_id: int = Path(..., description="State ID"),
    district_id: Optional[int] = Query(None, description="Optional District filter"),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch cities/towns by state path parameter and optional district query param."""
    return await _fetch_cities(db, state_id=state_id, district_id=district_id)


async def _fetch_cities(
    db: AsyncSession,
    state_id: Optional[int] = None,
    state_name: Optional[str] = None,
    district_id: Optional[int] = None
) -> List[CityResponse]:
    conditions = [CityTown.is_active.is_(True), StateProvince.is_active.is_(True), Country.is_active.is_(True)]
    if state_id is not None:
        await _require_active_parent(db, StateProvince, state_id, "state/province")
        conditions.append(CityTown.state_id == state_id)
    if state_name:
        conditions.append(StateProvince.name.ilike(f"%{state_name.strip()}%"))

    if district_id is not None:
        district = await _require_active_parent(db, District, district_id, "district")
        if state_id is not None and district.state_id != state_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="District does not belong to the selected state/province.")
        conditions.append(CityTown.district_id == district_id)

    stmt = select(CityTown).join(StateProvince, StateProvince.id == CityTown.state_id).join(Country, Country.id == StateProvince.country_id).outerjoin(District, District.id == CityTown.district_id)
    conditions.append(or_(
        District.id.is_(None),
        and_(District.is_active.is_(True), District.state_id == CityTown.state_id),
    ))
    if state_name and not (await db.execute(select(StateProvince.id).where(StateProvince.is_active.is_(True), StateProvince.name.ilike(f"%{state_name.strip()}%")))).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active state/province not found.")
    stmt = stmt.where(and_(*conditions)).order_by(CityTown.name.asc())
    cities = (await db.execute(stmt)).scalars().all()
    return [CityResponse.model_validate(c) for c in cities]


@router.get("/postal-codes", response_model=List[PostalCodeResponse])
async def list_postal_codes(
    q: Optional[str] = Query(None, description="PIN code or locality name search"),
    city_id: Optional[int] = Query(None),
    district_id: Optional[int] = Query(None),
    mandal_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Fetch postal codes / PIN codes filtered by city, district, mandal, or text query."""
    conditions = []
    if q:
        conditions.append(
            (PostalCode.pin_code.ilike(f"%{q.strip()}%")) |
            (PostalCode.locality_name.ilike(f"%{q.strip()}%"))
        )
    if city_id:
        conditions.append(PostalCode.city_id == city_id)
    if district_id:
        conditions.append(PostalCode.district_id == district_id)
    if mandal_id:
        conditions.append(PostalCode.mandal_id == mandal_id)

    stmt = select(PostalCode)
    if conditions:
        stmt = stmt.where(and_(*conditions))
    stmt = stmt.order_by(PostalCode.pin_code.asc()).limit(100)
    pins = (await db.execute(stmt)).scalars().all()
    return [PostalCodeResponse.model_validate(p) for p in pins]
