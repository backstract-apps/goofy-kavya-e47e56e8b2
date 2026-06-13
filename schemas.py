from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AuditLogs(BaseModel):
    visitor_id: int
    event_type: str
    triggered_by: str
    notes: Optional[str]=None
    timestamp_dt: Any


class ReadAuditLogs(BaseModel):
    visitor_id: int
    event_type: str
    triggered_by: str
    notes: Optional[str]=None
    timestamp_dt: Any
    class Config:
        from_attributes = True


class NotificationRules(BaseModel):
    staff_id: int
    event_type: str
    notify_via: str
    is_active: int
    created_at_dt: Optional[Any]=None


class ReadNotificationRules(BaseModel):
    staff_id: int
    event_type: str
    notify_via: str
    is_active: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    staff_id: int
    visitor_id: Optional[Union[int, float]]=None
    title: str
    message: str
    is_read: int
    read_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    staff_id: int
    visitor_id: Optional[Union[int, float]]=None
    title: str
    message: str
    is_read: int
    read_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Staff(BaseModel):
    user_id: int
    full_name: str
    role: str
    department: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None


class ReadStaff(BaseModel):
    user_id: int
    full_name: str
    role: str
    department: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class VisitorBadges(BaseModel):
    visitor_id: int
    badge_code: str
    issued_at_dt: Any
    expires_at_dt: Any
    is_printed: int
    is_revoked: int
    revoked_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadVisitorBadges(BaseModel):
    visitor_id: int
    badge_code: str
    issued_at_dt: Any
    expires_at_dt: Any
    is_printed: int
    is_revoked: int
    revoked_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Visitors(BaseModel):
    host_id: int
    zone_id: Optional[Union[int, float]]=None
    full_name: str
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    photo_url: Optional[str]=None
    visit_purpose: Optional[str]=None
    status: str
    qr_code: Optional[str]=None
    check_in_dt: Optional[Any]=None
    check_out_dt: Optional[Any]=None
    badge_expiry_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadVisitors(BaseModel):
    host_id: int
    zone_id: Optional[Union[int, float]]=None
    full_name: str
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    photo_url: Optional[str]=None
    visit_purpose: Optional[str]=None
    status: str
    qr_code: Optional[str]=None
    check_in_dt: Optional[Any]=None
    check_out_dt: Optional[Any]=None
    badge_expiry_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ZoneAccessRules(BaseModel):
    zone_id: int
    visitor_type: str
    is_allowed: int
    max_duration_minutes: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadZoneAccessRules(BaseModel):
    zone_id: int
    visitor_type: str
    is_allowed: int
    max_duration_minutes: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Zones(BaseModel):
    name: str
    description: Optional[str]=None
    access_level: str
    floor: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None


class ReadZones(BaseModel):
    name: str
    description: Optional[str]=None
    access_level: str
    floor: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostAuditLogs(BaseModel):
    visitor_id: Union[int, float] = Field(...)
    event_type: str = Field(..., max_length=30)
    triggered_by: str = Field(..., max_length=50)
    notes: Optional[str]=None
    timestamp_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutAuditLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    visitor_id: Union[int, float] = Field(...)
    event_type: str = Field(..., max_length=30)
    triggered_by: str = Field(..., max_length=50)
    notes: Optional[str]=None
    timestamp_dt: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    staff_id: Union[int, float] = Field(...)
    visitor_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    message: str = Field(..., max_length=100)
    is_read: Union[int, float] = Field(...)
    read_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    staff_id: Union[int, float] = Field(...)
    visitor_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    message: str = Field(..., max_length=100)
    is_read: Union[int, float] = Field(...)
    read_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostVisitorBadges(BaseModel):
    visitor_id: Union[int, float] = Field(...)
    badge_code: str = Field(..., max_length=100)
    issued_at_dt: str = Field(..., max_length=100)
    expires_at_dt: str = Field(..., max_length=100)
    is_printed: Union[int, float] = Field(...)
    is_revoked: Union[int, float] = Field(...)
    revoked_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutVisitorBadgesId(BaseModel):
    id: str = Field(..., max_length=100)
    visitor_id: Union[int, float] = Field(...)
    badge_code: str = Field(..., max_length=100)
    issued_at_dt: str = Field(..., max_length=100)
    expires_at_dt: str = Field(..., max_length=100)
    is_printed: Union[int, float] = Field(...)
    is_revoked: Union[int, float] = Field(...)
    revoked_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostZones(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str]=None
    access_level: str = Field(..., max_length=20)
    floor: Optional[str]=None
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutZonesId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=100)
    description: Optional[str]=None
    access_level: str = Field(..., max_length=20)
    floor: Optional[str]=None
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStaff(BaseModel):
    user_id: int = Field(...)
    full_name: str = Field(..., max_length=100)
    role: str = Field(..., max_length=20)
    department: Optional[str]=None
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNotificationRules(BaseModel):
    staff_id: int = Field(...)
    event_type: str = Field(..., max_length=30)
    notify_via: str = Field(..., max_length=20)
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationRulesId(BaseModel):
    id: str = Field(..., max_length=100)
    staff_id: int = Field(...)
    event_type: str = Field(..., max_length=30)
    notify_via: str = Field(..., max_length=20)
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostZoneAccessRules(BaseModel):
    zone_id: Union[int, float] = Field(...)
    visitor_type: str = Field(..., max_length=50)
    is_allowed: Union[int, float] = Field(...)
    max_duration_minutes: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutZoneAccessRulesId(BaseModel):
    id: str = Field(..., max_length=100)
    zone_id: Union[int, float] = Field(...)
    visitor_type: str = Field(..., max_length=50)
    is_allowed: Union[int, float] = Field(...)
    max_duration_minutes: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStaffId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    full_name: str = Field(..., max_length=100)
    role: str = Field(..., max_length=20)
    department: Optional[str]=None
    is_active: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostVisitors(BaseModel):
    host_id: Union[int, float] = Field(...)
    zone_id: Optional[Union[int, float]]=None
    full_name: str = Field(..., max_length=100)
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    photo_url: Optional[str]=None
    visit_purpose: Optional[str]=None
    status: str = Field(..., max_length=20)
    qr_code: Optional[str]=None
    check_in_dt: Optional[str]=None
    check_out_dt: Optional[str]=None
    badge_expiry_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutVisitorsId(BaseModel):
    id: str = Field(..., max_length=100)
    host_id: Union[int, float] = Field(...)
    zone_id: Optional[Union[int, float]]=None
    full_name: str = Field(..., max_length=100)
    email: Optional[str]=None
    phone: Optional[str]=None
    company: Optional[str]=None
    photo_url: Optional[str]=None
    visit_purpose: Optional[str]=None
    status: str = Field(..., max_length=20)
    qr_code: Optional[str]=None
    check_in_dt: Optional[str]=None
    check_out_dt: Optional[str]=None
    badge_expiry_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetZonesIdQueryParams(BaseModel):
    """Query parameter validation for get_zones_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAuditLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_audit_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetVisitorBadgesIdQueryParams(BaseModel):
    """Query parameter validation for get_visitor_badges_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteVisitorBadgesIdQueryParams(BaseModel):
    """Query parameter validation for delete_visitor_badges_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAuditLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_audit_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteZonesIdQueryParams(BaseModel):
    """Query parameter validation for delete_zones_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStaffIdQueryParams(BaseModel):
    """Query parameter validation for get_staff_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetZoneAccessRulesIdQueryParams(BaseModel):
    """Query parameter validation for get_zone_access_rules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationRulesIdQueryParams(BaseModel):
    """Query parameter validation for get_notification_rules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetVisitorsIdQueryParams(BaseModel):
    """Query parameter validation for get_visitors_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationRulesIdQueryParams(BaseModel):
    """Query parameter validation for delete_notification_rules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteZoneAccessRulesIdQueryParams(BaseModel):
    """Query parameter validation for delete_zone_access_rules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStaffIdQueryParams(BaseModel):
    """Query parameter validation for delete_staff_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteVisitorsIdQueryParams(BaseModel):
    """Query parameter validation for delete_visitors_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
