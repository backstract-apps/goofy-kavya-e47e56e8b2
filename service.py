from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def post_audit_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostAuditLogs,
):
    visitor_id: Union[int, float] = raw_data.visitor_id
    event_type: str = raw_data.event_type
    triggered_by: str = raw_data.triggered_by
    notes: str = raw_data.notes
    timestamp_dt: str = convert_to_datetime(raw_data.timestamp_dt)

    record_to_be_added = {
        "notes": notes,
        "event_type": event_type,
        "visitor_id": visitor_id,
        "timestamp_dt": timestamp_dt,
        "triggered_by": triggered_by,
    }
    new_audit_logs = models.AuditLogs(**record_to_be_added)
    db.add(new_audit_logs)
    db.commit()
    db.refresh(new_audit_logs)
    audit_logs_inserted_record = new_audit_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"audit_logs_inserted_record": audit_logs_inserted_record},
    }
    return res


async def put_audit_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAuditLogsId,
):
    id: str = raw_data.id
    visitor_id: Union[int, float] = raw_data.visitor_id
    event_type: str = raw_data.event_type
    triggered_by: str = raw_data.triggered_by
    notes: str = raw_data.notes
    timestamp_dt: str = convert_to_datetime(raw_data.timestamp_dt)

    query = db.query(models.AuditLogs)
    query = query.filter(and_(models.AuditLogs.id == id))
    audit_logs_edited_record = query.first()

    if audit_logs_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "event_type": event_type,
            "visitor_id": visitor_id,
            "timestamp_dt": timestamp_dt,
            "triggered_by": triggered_by,
        }.items():
            setattr(audit_logs_edited_record, key, value)

        db.commit()

        db.refresh(audit_logs_edited_record)

        audit_logs_edited_record = (
            audit_logs_edited_record.to_dict()
            if hasattr(audit_logs_edited_record, "to_dict")
            else vars(audit_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"audit_logs_edited_record": audit_logs_edited_record},
    }
    return res


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    staff_id: Union[int, float] = raw_data.staff_id
    visitor_id: Union[int, float] = raw_data.visitor_id
    title: str = raw_data.title
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    read_at_dt: str = convert_to_datetime(raw_data.read_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "is_read": is_read,
        "message": message,
        "staff_id": staff_id,
        "read_at_dt": read_at_dt,
        "visitor_id": visitor_id,
        "created_at_dt": created_at_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    staff_id: Union[int, float] = raw_data.staff_id
    visitor_id: Union[int, float] = raw_data.visitor_id
    title: str = raw_data.title
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    read_at_dt: str = convert_to_datetime(raw_data.read_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "is_read": is_read,
            "message": message,
            "staff_id": staff_id,
            "read_at_dt": read_at_dt,
            "visitor_id": visitor_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def get_zones(
    request: Request,
    db: Session,
):

    query = db.query(models.Zones)

    zones_all = query.all()
    zones_all = (
        [new_data.to_dict() for new_data in zones_all] if zones_all else zones_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zones_all": zones_all},
    }
    return res


async def get_zones_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Zones)
    query = query.filter(and_(models.Zones.id == id))

    zones_one = query.first()

    zones_one = (
        (zones_one.to_dict() if hasattr(zones_one, "to_dict") else vars(zones_one))
        if zones_one
        else zones_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zones_one": zones_one},
    }
    return res


async def get_audit_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.AuditLogs)

    audit_logs_all = query.all()
    audit_logs_all = (
        [new_data.to_dict() for new_data in audit_logs_all]
        if audit_logs_all
        else audit_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"audit_logs_all": audit_logs_all},
    }
    return res


async def get_audit_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuditLogs)
    query = query.filter(and_(models.AuditLogs.id == id))

    audit_logs_one = query.first()

    audit_logs_one = (
        (
            audit_logs_one.to_dict()
            if hasattr(audit_logs_one, "to_dict")
            else vars(audit_logs_one)
        )
        if audit_logs_one
        else audit_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"audit_logs_one": audit_logs_one},
    }
    return res


async def get_visitor_badges(
    request: Request,
    db: Session,
):

    query = db.query(models.VisitorBadges)

    visitor_badges_all = query.all()
    visitor_badges_all = (
        [new_data.to_dict() for new_data in visitor_badges_all]
        if visitor_badges_all
        else visitor_badges_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitor_badges_all": visitor_badges_all},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """jm0nMqzZyaxomSqQKglK7GhGsN8fEcfaWZlXoSNpIEw="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_visitor_badges_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.VisitorBadges)
    query = query.filter(and_(models.VisitorBadges.id == id))

    visitor_badges_one = query.first()

    visitor_badges_one = (
        (
            visitor_badges_one.to_dict()
            if hasattr(visitor_badges_one, "to_dict")
            else vars(visitor_badges_one)
        )
        if visitor_badges_one
        else visitor_badges_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitor_badges_one": visitor_badges_one},
    }
    return res


async def post_visitor_badges(
    request: Request,
    db: Session,
    raw_data: schemas.PostVisitorBadges,
):
    visitor_id: Union[int, float] = raw_data.visitor_id
    badge_code: str = raw_data.badge_code
    issued_at_dt: str = convert_to_datetime(raw_data.issued_at_dt)
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    is_printed: Union[int, float] = raw_data.is_printed
    is_revoked: Union[int, float] = raw_data.is_revoked
    revoked_at_dt: str = convert_to_datetime(raw_data.revoked_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "badge_code": badge_code,
        "is_printed": is_printed,
        "is_revoked": is_revoked,
        "visitor_id": visitor_id,
        "issued_at_dt": issued_at_dt,
        "created_at_dt": created_at_dt,
        "expires_at_dt": expires_at_dt,
        "revoked_at_dt": revoked_at_dt,
    }
    new_visitor_badges = models.VisitorBadges(**record_to_be_added)
    db.add(new_visitor_badges)
    db.commit()
    db.refresh(new_visitor_badges)
    visitor_badges_inserted_record = new_visitor_badges.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitor_badges_inserted_record": visitor_badges_inserted_record},
    }
    return res


async def put_visitor_badges_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutVisitorBadgesId,
):
    id: str = raw_data.id
    visitor_id: Union[int, float] = raw_data.visitor_id
    badge_code: str = raw_data.badge_code
    issued_at_dt: str = convert_to_datetime(raw_data.issued_at_dt)
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    is_printed: Union[int, float] = raw_data.is_printed
    is_revoked: Union[int, float] = raw_data.is_revoked
    revoked_at_dt: str = convert_to_datetime(raw_data.revoked_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.VisitorBadges)
    query = query.filter(and_(models.VisitorBadges.id == id))
    visitor_badges_edited_record = query.first()

    if visitor_badges_edited_record:
        for key, value in {
            "id": id,
            "badge_code": badge_code,
            "is_printed": is_printed,
            "is_revoked": is_revoked,
            "visitor_id": visitor_id,
            "issued_at_dt": issued_at_dt,
            "created_at_dt": created_at_dt,
            "expires_at_dt": expires_at_dt,
            "revoked_at_dt": revoked_at_dt,
        }.items():
            setattr(visitor_badges_edited_record, key, value)

        db.commit()

        db.refresh(visitor_badges_edited_record)

        visitor_badges_edited_record = (
            visitor_badges_edited_record.to_dict()
            if hasattr(visitor_badges_edited_record, "to_dict")
            else vars(visitor_badges_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitor_badges_edited_record": visitor_badges_edited_record},
    }
    return res


async def delete_visitor_badges_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.VisitorBadges)
    query = query.filter(and_(models.VisitorBadges.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        visitor_badges_deleted = record_to_delete.to_dict()
    else:
        visitor_badges_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitor_badges_deleted": visitor_badges_deleted},
    }
    return res


async def delete_audit_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuditLogs)
    query = query.filter(and_(models.AuditLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        audit_logs_deleted = record_to_delete.to_dict()
    else:
        audit_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"audit_logs_deleted": audit_logs_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """jm0nMqzZyaxomSqQKglK7GhGsN8fEcfaWZlXoSNpIEw=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_zones(
    request: Request,
    db: Session,
    raw_data: schemas.PostZones,
):
    name: str = raw_data.name
    description: str = raw_data.description
    access_level: str = raw_data.access_level
    floor: str = raw_data.floor
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "floor": floor,
        "is_active": is_active,
        "description": description,
        "access_level": access_level,
        "created_at_dt": created_at_dt,
    }
    new_zones = models.Zones(**record_to_be_added)
    db.add(new_zones)
    db.commit()
    db.refresh(new_zones)
    zones_inserted_record = new_zones.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zones_inserted_record": zones_inserted_record},
    }
    return res


async def put_zones_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutZonesId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    description: str = raw_data.description
    access_level: str = raw_data.access_level
    floor: str = raw_data.floor
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Zones)
    query = query.filter(and_(models.Zones.id == id))
    zones_edited_record = query.first()

    if zones_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "floor": floor,
            "is_active": is_active,
            "description": description,
            "access_level": access_level,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(zones_edited_record, key, value)

        db.commit()

        db.refresh(zones_edited_record)

        zones_edited_record = (
            zones_edited_record.to_dict()
            if hasattr(zones_edited_record, "to_dict")
            else vars(zones_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zones_edited_record": zones_edited_record},
    }
    return res


async def delete_zones_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Zones)
    query = query.filter(and_(models.Zones.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        zones_deleted = record_to_delete.to_dict()
    else:
        zones_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zones_deleted": zones_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """jm0nMqzZyaxomSqQKglK7GhGsN8fEcfaWZlXoSNpIEw="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_staff(
    request: Request,
    db: Session,
):

    query = db.query(models.Staff)

    staff_all = query.all()
    staff_all = (
        [new_data.to_dict() for new_data in staff_all] if staff_all else staff_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_all": staff_all},
    }
    return res


async def get_zone_access_rules(
    request: Request,
    db: Session,
):

    query = db.query(models.ZoneAccessRules)

    zone_access_rules_all = query.all()
    zone_access_rules_all = (
        [new_data.to_dict() for new_data in zone_access_rules_all]
        if zone_access_rules_all
        else zone_access_rules_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zone_access_rules_all": zone_access_rules_all},
    }
    return res


async def get_staff_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Staff)
    query = query.filter(and_(models.Staff.id == id))

    staff_one = query.first()

    staff_one = (
        (staff_one.to_dict() if hasattr(staff_one, "to_dict") else vars(staff_one))
        if staff_one
        else staff_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_one": staff_one},
    }
    return res


async def get_zone_access_rules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ZoneAccessRules)
    query = query.filter(and_(models.ZoneAccessRules.id == id))

    zone_access_rules_one = query.first()

    zone_access_rules_one = (
        (
            zone_access_rules_one.to_dict()
            if hasattr(zone_access_rules_one, "to_dict")
            else vars(zone_access_rules_one)
        )
        if zone_access_rules_one
        else zone_access_rules_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zone_access_rules_one": zone_access_rules_one},
    }
    return res


async def post_staff(
    request: Request,
    db: Session,
    raw_data: schemas.PostStaff,
):
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    role: str = raw_data.role
    department: str = raw_data.department
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "user_id": user_id,
        "full_name": full_name,
        "is_active": is_active,
        "department": department,
        "created_at_dt": created_at_dt,
    }
    new_staff = models.Staff(**record_to_be_added)
    db.add(new_staff)
    db.commit()
    db.refresh(new_staff)
    staff_inserted_record = new_staff.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_inserted_record": staff_inserted_record},
    }
    return res


async def get_notification_rules(
    request: Request,
    db: Session,
):

    query = db.query(models.NotificationRules)

    notification_rules_all = query.all()
    notification_rules_all = (
        [new_data.to_dict() for new_data in notification_rules_all]
        if notification_rules_all
        else notification_rules_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notification_rules_all": notification_rules_all},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_visitors(
    request: Request,
    db: Session,
):

    query = db.query(models.Visitors)

    visitors_all = query.all()
    visitors_all = (
        [new_data.to_dict() for new_data in visitors_all]
        if visitors_all
        else visitors_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitors_all": visitors_all},
    }
    return res


async def get_notification_rules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.NotificationRules)
    query = query.filter(and_(models.NotificationRules.id == id))

    notification_rules_one = query.first()

    notification_rules_one = (
        (
            notification_rules_one.to_dict()
            if hasattr(notification_rules_one, "to_dict")
            else vars(notification_rules_one)
        )
        if notification_rules_one
        else notification_rules_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notification_rules_one": notification_rules_one},
    }
    return res


async def get_visitors_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Visitors)
    query = query.filter(and_(models.Visitors.id == id))

    visitors_one = query.first()

    visitors_one = (
        (
            visitors_one.to_dict()
            if hasattr(visitors_one, "to_dict")
            else vars(visitors_one)
        )
        if visitors_one
        else visitors_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitors_one": visitors_one},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_notification_rules(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotificationRules,
):
    staff_id: Union[int, float] = raw_data.staff_id
    event_type: str = raw_data.event_type
    notify_via: str = raw_data.notify_via
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "staff_id": staff_id,
        "is_active": is_active,
        "event_type": event_type,
        "notify_via": notify_via,
        "created_at_dt": created_at_dt,
    }
    new_notification_rules = models.NotificationRules(**record_to_be_added)
    db.add(new_notification_rules)
    db.commit()
    db.refresh(new_notification_rules)
    notification_rules_inserted_record = new_notification_rules.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "notification_rules_inserted_record": notification_rules_inserted_record
        },
    }
    return res


async def put_notification_rules_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationRulesId,
):
    id: str = raw_data.id
    staff_id: Union[int, float] = raw_data.staff_id
    event_type: str = raw_data.event_type
    notify_via: str = raw_data.notify_via
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.NotificationRules)
    query = query.filter(and_(models.NotificationRules.id == id))
    notification_rules_edited_record = query.first()

    if notification_rules_edited_record:
        for key, value in {
            "id": id,
            "staff_id": staff_id,
            "is_active": is_active,
            "event_type": event_type,
            "notify_via": notify_via,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notification_rules_edited_record, key, value)

        db.commit()

        db.refresh(notification_rules_edited_record)

        notification_rules_edited_record = (
            notification_rules_edited_record.to_dict()
            if hasattr(notification_rules_edited_record, "to_dict")
            else vars(notification_rules_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notification_rules_edited_record": notification_rules_edited_record},
    }
    return res


async def delete_notification_rules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.NotificationRules)
    query = query.filter(and_(models.NotificationRules.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notification_rules_deleted = record_to_delete.to_dict()
    else:
        notification_rules_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notification_rules_deleted": notification_rules_deleted},
    }
    return res


async def post_zone_access_rules(
    request: Request,
    db: Session,
    raw_data: schemas.PostZoneAccessRules,
):
    zone_id: Union[int, float] = raw_data.zone_id
    visitor_type: str = raw_data.visitor_type
    is_allowed: Union[int, float] = raw_data.is_allowed
    max_duration_minutes: Union[int, float] = raw_data.max_duration_minutes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "zone_id": zone_id,
        "is_allowed": is_allowed,
        "visitor_type": visitor_type,
        "created_at_dt": created_at_dt,
        "max_duration_minutes": max_duration_minutes,
    }
    new_zone_access_rules = models.ZoneAccessRules(**record_to_be_added)
    db.add(new_zone_access_rules)
    db.commit()
    db.refresh(new_zone_access_rules)
    zone_access_rules_inserted_record = new_zone_access_rules.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "zone_access_rules_inserted_record": zone_access_rules_inserted_record
        },
    }
    return res


async def put_zone_access_rules_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutZoneAccessRulesId,
):
    id: str = raw_data.id
    zone_id: Union[int, float] = raw_data.zone_id
    visitor_type: str = raw_data.visitor_type
    is_allowed: Union[int, float] = raw_data.is_allowed
    max_duration_minutes: Union[int, float] = raw_data.max_duration_minutes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ZoneAccessRules)
    query = query.filter(and_(models.ZoneAccessRules.id == id))
    zone_access_rules_edited_record = query.first()

    if zone_access_rules_edited_record:
        for key, value in {
            "id": id,
            "zone_id": zone_id,
            "is_allowed": is_allowed,
            "visitor_type": visitor_type,
            "created_at_dt": created_at_dt,
            "max_duration_minutes": max_duration_minutes,
        }.items():
            setattr(zone_access_rules_edited_record, key, value)

        db.commit()

        db.refresh(zone_access_rules_edited_record)

        zone_access_rules_edited_record = (
            zone_access_rules_edited_record.to_dict()
            if hasattr(zone_access_rules_edited_record, "to_dict")
            else vars(zone_access_rules_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zone_access_rules_edited_record": zone_access_rules_edited_record},
    }
    return res


async def delete_zone_access_rules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ZoneAccessRules)
    query = query.filter(and_(models.ZoneAccessRules.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        zone_access_rules_deleted = record_to_delete.to_dict()
    else:
        zone_access_rules_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"zone_access_rules_deleted": zone_access_rules_deleted},
    }
    return res


async def put_staff_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStaffId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    role: str = raw_data.role
    department: str = raw_data.department
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Staff)
    query = query.filter(and_(models.Staff.id == id))
    staff_edited_record = query.first()

    if staff_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "user_id": user_id,
            "full_name": full_name,
            "is_active": is_active,
            "department": department,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(staff_edited_record, key, value)

        db.commit()

        db.refresh(staff_edited_record)

        staff_edited_record = (
            staff_edited_record.to_dict()
            if hasattr(staff_edited_record, "to_dict")
            else vars(staff_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_edited_record": staff_edited_record},
    }
    return res


async def delete_staff_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Staff)
    query = query.filter(and_(models.Staff.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        staff_deleted = record_to_delete.to_dict()
    else:
        staff_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_deleted": staff_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJpdHN1cHBvcnRAaW50ZXJwbGV4aW5kaWEuY29tIiwgInVzZXJfaWQiOiAiYjVmMzFlNGRjZjczNDczZjg5YzNhY2ZiZmNlNDYwMGYiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiT21DaGl0dGUiLCAic2lnbnVwX3F1ZXN0aW9uIjogMCwgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODE5NDk3NjAsICJleHBpcnlfdGltZSI6IDE3ODE5NDk3NjB9kS_OnXuUVr3JyeDxYA0PP3Sg0id12d0j2XbcM870GLrykn26Za9dd6o9-UA-A819fMKKnbRmQdtMudfHRSq4Dw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_6b28e45fbf474953aa5b9204c632fba9",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def post_visitors(
    request: Request,
    db: Session,
    raw_data: schemas.PostVisitors,
):
    host_id: Union[int, float] = raw_data.host_id
    zone_id: Union[int, float] = raw_data.zone_id
    full_name: str = raw_data.full_name
    email: str = raw_data.email
    phone: str = raw_data.phone
    company: str = raw_data.company
    photo_url: str = raw_data.photo_url
    visit_purpose: str = raw_data.visit_purpose
    status: str = raw_data.status
    qr_code: str = raw_data.qr_code
    check_in_dt: str = convert_to_datetime(raw_data.check_in_dt)
    check_out_dt: str = convert_to_datetime(raw_data.check_out_dt)
    badge_expiry_dt: str = convert_to_datetime(raw_data.badge_expiry_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "phone": phone,
        "status": status,
        "company": company,
        "host_id": host_id,
        "qr_code": qr_code,
        "zone_id": zone_id,
        "full_name": full_name,
        "photo_url": photo_url,
        "check_in_dt": check_in_dt,
        "check_out_dt": check_out_dt,
        "created_at_dt": created_at_dt,
        "visit_purpose": visit_purpose,
        "badge_expiry_dt": badge_expiry_dt,
    }
    new_visitors = models.Visitors(**record_to_be_added)
    db.add(new_visitors)
    db.commit()
    db.refresh(new_visitors)
    visitors_inserted_record = new_visitors.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitors_inserted_record": visitors_inserted_record},
    }
    return res


async def put_visitors_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutVisitorsId,
):
    id: str = raw_data.id
    host_id: Union[int, float] = raw_data.host_id
    zone_id: Union[int, float] = raw_data.zone_id
    full_name: str = raw_data.full_name
    email: str = raw_data.email
    phone: str = raw_data.phone
    company: str = raw_data.company
    photo_url: str = raw_data.photo_url
    visit_purpose: str = raw_data.visit_purpose
    status: str = raw_data.status
    qr_code: str = raw_data.qr_code
    check_in_dt: str = convert_to_datetime(raw_data.check_in_dt)
    check_out_dt: str = convert_to_datetime(raw_data.check_out_dt)
    badge_expiry_dt: str = convert_to_datetime(raw_data.badge_expiry_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Visitors)
    query = query.filter(and_(models.Visitors.id == id))
    visitors_edited_record = query.first()

    if visitors_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "phone": phone,
            "status": status,
            "company": company,
            "host_id": host_id,
            "qr_code": qr_code,
            "zone_id": zone_id,
            "full_name": full_name,
            "photo_url": photo_url,
            "check_in_dt": check_in_dt,
            "check_out_dt": check_out_dt,
            "created_at_dt": created_at_dt,
            "visit_purpose": visit_purpose,
            "badge_expiry_dt": badge_expiry_dt,
        }.items():
            setattr(visitors_edited_record, key, value)

        db.commit()

        db.refresh(visitors_edited_record)

        visitors_edited_record = (
            visitors_edited_record.to_dict()
            if hasattr(visitors_edited_record, "to_dict")
            else vars(visitors_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitors_edited_record": visitors_edited_record},
    }
    return res


async def delete_visitors_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Visitors)
    query = query.filter(and_(models.Visitors.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        visitors_deleted = record_to_delete.to_dict()
    else:
        visitors_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"visitors_deleted": visitors_deleted},
    }
    return res
