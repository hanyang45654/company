from pydantic import BaseModel
from typing import Optional, Any, List
from datetime import date, datetime


# ─── 机场 ───

class Airport(BaseModel):
    code: str
    name: str
    city: Optional[str] = None
    province: Optional[str] = None

    class Config:
        from_attributes = True


# ─── 航空公司 ───

class Airline(BaseModel):
    code: str
    name_cn: str

    class Config:
        from_attributes = True


# ─── 航班运控数据 (DBF) ───

class FlightSchedule(BaseModel):
    id: int
    source_file: Optional[str] = None
    flight_date: Optional[str] = None
    carrier: Optional[str] = None
    airport_code: Optional[str] = None
    region_code: Optional[str] = None
    flight_no: Optional[str] = None
    aircraft_type: Optional[str] = None
    flight_nature: Optional[str] = None
    route: Optional[str] = None
    route_cn: Optional[str] = None
    route_class: Optional[str] = None
    segment: Optional[str] = None
    segment_class: Optional[str] = None
    max_payload: Optional[int] = None
    max_seats: Optional[int] = None
    quota_payload: Optional[int] = None
    quota_seats: Optional[int] = None
    available_payload: Optional[int] = None
    available_seats: Optional[int] = None
    is_off_in: Optional[str] = None
    daily_freq: Optional[int] = None
    dep_arr_time: Optional[str] = None
    adult_tickets: Optional[int] = None
    child_tickets: Optional[int] = None
    infant_tickets: Optional[int] = None
    adult_fx: Optional[int] = None
    child_fx: Optional[int] = None
    infant_fx: Optional[int] = None
    luggage: Optional[int] = None
    mail: Optional[int] = None
    cargo: Optional[int] = None
    ticket_code: Optional[str] = None
    is_related: Optional[int] = None
    is_schedule: Optional[int] = None
    aircraft_reg: Optional[str] = None
    doc_summary: Optional[int] = None
    luggage_settlement: Optional[int] = None

    class Config:
        from_attributes = True


# ─── 航班动态数据 (Excel) ───

class FlightDynamic(BaseModel):
    id: int
    associated_id: Optional[int] = None
    normal_state: Optional[str] = None
    abnormal_state: Optional[str] = None
    abnormal_state_reason: Optional[str] = None
    task: Optional[str] = None
    exe_date: Optional[str] = None
    plan_time: Optional[str] = None
    zone: Optional[str] = None
    airways_code: Optional[str] = None
    flight_no: Optional[str] = None
    is_off_in: Optional[str] = None
    craft_no: Optional[str] = None
    craft_type: Optional[str] = None
    craft_site: Optional[str] = None
    gate: Optional[str] = None
    belt: Optional[str] = None
    counter: Optional[str] = None
    start_station: Optional[str] = None
    start_scheme_takeoff_time: Optional[str] = None
    start_alter_takeoff_time: Optional[str] = None
    start_real_takeoff_time: Optional[str] = None
    terminal_scheme_landing_time: Optional[str] = None
    terminal_alter_landing_time: Optional[str] = None
    terminal_real_landing_time: Optional[str] = None
    terminal_station: Optional[str] = None
    nearest_station: Optional[str] = None
    nearest_real_takeoff_time: Optional[str] = None
    airline_full: Optional[str] = None
    airline_full_cn: Optional[str] = None
    shared_flight_no: Optional[str] = None
    wheel_gear_on_time: Optional[str] = None
    wheel_gear_off_time: Optional[str] = None
    carbin_door_open_time: Optional[str] = None
    carbin_door_closed_time: Optional[str] = None
    insert_time: Optional[str] = None
    update_time: Optional[str] = None

    class Config:
        from_attributes = True


# ─── 通用响应 ───

class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]


class StatsResponse(BaseModel):
    label: str
    value: Any


class StatsCollection(BaseModel):
    title: str
    stats: List[StatsResponse]


class QueryRequest(BaseModel):
    question: str
    top_k: int = 10
    history: Optional[List[dict]] = None


class QueryResponse(BaseModel):
    question: str
    answer: str
    sql: Optional[str] = None
    data: Optional[List[dict]] = None
    chart_type: Optional[str] = None
    chart_data: Optional[dict] = None
    is_chat: bool = False
