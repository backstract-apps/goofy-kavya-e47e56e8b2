from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text as text_sql, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class AuditLogs(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visitor_id = Column(Integer)
    event_type = Column(String)
    triggered_by = Column(String)
    notes = Column(String, nullable=True)
    timestamp_dt = Column(DateTime, server_default=text_sql("now()"))


class NotificationRules(Base):
    __tablename__ = "notification_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(Integer)
    event_type = Column(String)
    notify_via = Column(String)
    is_active = Column(Integer)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Notifications(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(Integer)
    visitor_id = Column(Integer, nullable=True)
    title = Column(String)
    message = Column(String)
    is_read = Column(Integer)
    read_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    full_name = Column(String)
    role = Column(String)
    department = Column(String, nullable=True)
    is_active = Column(Integer)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String)
    password = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class VisitorBadges(Base):
    __tablename__ = "visitor_badges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    visitor_id = Column(Integer)
    badge_code = Column(String)
    issued_at_dt = Column(DateTime, server_default=text_sql("now()"))
    expires_at_dt = Column(DateTime, server_default=text_sql("now()"))
    is_printed = Column(Integer)
    is_revoked = Column(Integer)
    revoked_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Visitors(Base):
    __tablename__ = "visitors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    host_id = Column(Integer)
    zone_id = Column(Integer, nullable=True)
    full_name = Column(String)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    company = Column(String, nullable=True)
    photo_url = Column(String, nullable=True)
    visit_purpose = Column(String, nullable=True)
    status = Column(String)
    qr_code = Column(String, nullable=True)
    check_in_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    check_out_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    badge_expiry_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class ZoneAccessRules(Base):
    __tablename__ = "zone_access_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_id = Column(Integer)
    visitor_type = Column(String)
    is_allowed = Column(Integer)
    max_duration_minutes = Column(Integer, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Zones(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String)
    description = Column(String, nullable=True)
    access_level = Column(String)
    floor = Column(String, nullable=True)
    is_active = Column(Integer)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


