import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, case, update
from app.database import get_db
from app.models import Order, TrackingEvent, OrderStatus, Driver, User, UserRole
from app.auth import RoleChecker
from app.schemas import TrackingEventCreate, TrackingEventOut

router = APIRouter()

@router.get("/public/{tracking_id}")
async def public_track(tracking_id: str, db: AsyncSession = Depends(get_db)):
    """Public tracking endpoint — no auth required."""
    result = await db.execute(
        select(Order).where(Order.tracking_id == tracking_id)
    )
    order = result.scalars().first()
    if not order:
        raise HTTPException(status_code=404, detail="Tracking ID not found")
        
    # Get latest event
    evt_res = await db.execute(
        select(TrackingEvent)
        .where(TrackingEvent.order_id == order.id)
        .order_by(desc(TrackingEvent.timestamp), desc(TrackingEvent.id))
        .limit(1)
    )
    latest_event = evt_res.scalars().first()
    
    return {
        "tracking_id": order.tracking_id,
        "status": order.status,
        "origin": {"city": order.origin_city, "lat": order.origin_lat, "lon": order.origin_lon},
        "dest": {"city": order.dest_city, "lat": order.dest_lat, "lon": order.dest_lon},
        "estimated_eta": order.estimated_eta,
        "current_pos": {
            "lat": latest_event.lat if latest_event else order.origin_lat,
            "lon": latest_event.lon if latest_event else order.origin_lon,
            "speed": latest_event.speed_kmh if latest_event else 0,
            "message": latest_event.message if latest_event else "Preparing for shipment"
        },
        "carbon_kg": order.carbon_kg,
        "mode": order.transport_mode
    }

@router.post("/update")
async def post_location(
    event: TrackingEventCreate,
    driver: User = Depends(RoleChecker([UserRole.DRIVER])),
    db: AsyncSession = Depends(get_db),
):
    # Check assignment and state in the write itself, including on SQLite.
    assigned = select(Driver.id).where(Driver.user_id == driver.id)
    result = await db.execute(
        update(Order)
        .where(
            Order.id == event.order_id,
            Order.driver_id.in_(assigned),
            Order.status.in_([OrderStatus.ASSIGNED, OrderStatus.IN_TRANSIT, OrderStatus.DELAYED]),
        )
        .values(status=case(
            (Order.status == OrderStatus.ASSIGNED, OrderStatus.IN_TRANSIT.name),
            else_=Order.status,
        ))
        .returning(Order.transport_mode)
    )
    mode = result.scalar_one_or_none()
    if mode is None:
        raise HTTPException(status_code=404, detail="Active assignment not found")
    if mode != event.transport_mode:
        raise HTTPException(status_code=409, detail="Transport mode differs from assignment")
    db.add(TrackingEvent(**event.model_dump()))
    await db.commit()
    return {"status": "recorded"}


async def latest_positions(db: AsyncSession):
    # A single query, including a stable tie-break for sub-second updates.
    ranked = select(
        TrackingEvent.order_id, TrackingEvent.lat, TrackingEvent.lon,
        TrackingEvent.transport_mode.label("mode"),
        func.row_number().over(
            partition_by=TrackingEvent.order_id,
            order_by=(TrackingEvent.timestamp.desc(), TrackingEvent.id.desc()),
        ).label("position_rank"),
    ).subquery()
    rows = await db.execute(
        select(Order.id, Order.tracking_id, ranked.c.lat, ranked.c.lon, ranked.c.mode)
        .join(ranked, ranked.c.order_id == Order.id)
        .where(Order.status == OrderStatus.IN_TRANSIT, ranked.c.position_rank == 1)
    )
    return [dict(row) for row in rows.mappings()]


admin_only = [Depends(RoleChecker([UserRole.ADMIN]))]


@router.get("/positions", dependencies=admin_only)
async def positions(db: AsyncSession = Depends(get_db)):
    return await latest_positions(db)


@router.get("/live", dependencies=admin_only)
async def live_stream(request: Request):
    from app.database import AsyncSessionLocal

    async def event_generator():
        while not await request.is_disconnected():
            async with AsyncSessionLocal() as session:
                data = await latest_positions(session)
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
