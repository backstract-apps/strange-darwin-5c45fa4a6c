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


async def get_tasks(
    request: Request,
    db: Session,
):

    query = db.query(models.Tasks)

    tasks_all = query.all()
    tasks_all = (
        [new_data.to_dict() for new_data in tasks_all] if tasks_all else tasks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_all": tasks_all},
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

    secret_key = """UHbHxIjoMvbJWrwU_veW0iMOaj7ExlDlcHWM1yu4tXM="""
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

    secret_key = """UHbHxIjoMvbJWrwU_veW0iMOaj7ExlDlcHWM1yu4tXM="""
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


async def get_reminders(
    request: Request,
    db: Session,
):

    query = db.query(models.Reminders)

    reminders_all = query.all()
    reminders_all = (
        [new_data.to_dict() for new_data in reminders_all]
        if reminders_all
        else reminders_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"reminders_all": reminders_all},
    }
    return res


async def get_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Reminders)
    query = query.filter(and_(models.Reminders.id == id))

    reminders_one = query.first()

    reminders_one = (
        (
            reminders_one.to_dict()
            if hasattr(reminders_one, "to_dict")
            else vars(reminders_one)
        )
        if reminders_one
        else reminders_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"reminders_one": reminders_one},
    }
    return res


async def post_reminders(
    request: Request,
    db: Session,
    raw_data: schemas.PostReminders,
):
    user_id: Union[int, float] = raw_data.user_id
    task_id: Union[int, float] = raw_data.task_id
    title: str = raw_data.title
    remind_at_dt: str = convert_to_datetime(raw_data.remind_at_dt)
    is_triggered: Union[int, float] = raw_data.is_triggered
    source: str = raw_data.source
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "source": source,
        "task_id": task_id,
        "user_id": user_id,
        "is_triggered": is_triggered,
        "remind_at_dt": remind_at_dt,
        "created_at_dt": created_at_dt,
    }
    new_reminders = models.Reminders(**record_to_be_added)
    db.add(new_reminders)
    db.commit()
    db.refresh(new_reminders)
    reminders_inserted_record = new_reminders.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"reminders_inserted_record": reminders_inserted_record},
    }
    return res


async def get_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    tasks_one = query.first()

    tasks_one = (
        (tasks_one.to_dict() if hasattr(tasks_one, "to_dict") else vars(tasks_one))
        if tasks_one
        else tasks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_one": tasks_one},
    }
    return res


async def post_tasks(
    request: Request,
    db: Session,
    raw_data: schemas.PostTasks,
):
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    description: str = raw_data.description
    priority: str = raw_data.priority
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    source: str = raw_data.source
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "source": source,
        "user_id": user_id,
        "priority": priority,
        "description": description,
        "due_date_dt": due_date_dt,
        "is_completed": is_completed,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_tasks = models.Tasks(**record_to_be_added)
    db.add(new_tasks)
    db.commit()
    db.refresh(new_tasks)
    tasks_inserted_record = new_tasks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_inserted_record": tasks_inserted_record},
    }
    return res


async def put_tasks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTasksId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    description: str = raw_data.description
    priority: str = raw_data.priority
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    source: str = raw_data.source
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))
    tasks_edited_record = query.first()

    if tasks_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "source": source,
            "user_id": user_id,
            "priority": priority,
            "description": description,
            "due_date_dt": due_date_dt,
            "is_completed": is_completed,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(tasks_edited_record, key, value)

        db.commit()

        db.refresh(tasks_edited_record)

        tasks_edited_record = (
            tasks_edited_record.to_dict()
            if hasattr(tasks_edited_record, "to_dict")
            else vars(tasks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_edited_record": tasks_edited_record},
    }
    return res


async def delete_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        tasks_deleted = record_to_delete.to_dict()
    else:
        tasks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_deleted": tasks_deleted},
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
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJwcml5YW5jZWszMEBnbWFpbC5jb20iLCAidXNlcl9pZCI6ICJmYzY1YWRjNTVlODg0MzkxODY4ZjQ4NGZjYWE4OTBlMyIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTE0IiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJQcml5YW5jZUt1bWFyIiwgInNpZ251cF9xdWVzdGlvbiI6IDAsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgwNzU1NDY0LCAiZXhwaXJ5X3RpbWUiOiAxNzgwNzU1NDY0fSqAX6xdyIw6T04Qm3wZHbLmzDtdRH1PMtjaBS-pg-OB6uPgb1vyYxMQxqjLI2QsBlxs-YWT17Z2PXM7P-zhrQU",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_babdd07cae2a43658f8346cbed1c0a4e",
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


async def put_reminders_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRemindersId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    task_id: Union[int, float] = raw_data.task_id
    title: str = raw_data.title
    remind_at_dt: str = convert_to_datetime(raw_data.remind_at_dt)
    is_triggered: Union[int, float] = raw_data.is_triggered
    source: str = raw_data.source
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Reminders)
    query = query.filter(and_(models.Reminders.id == id))
    reminders_edited_record = query.first()

    if reminders_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "source": source,
            "task_id": task_id,
            "user_id": user_id,
            "is_triggered": is_triggered,
            "remind_at_dt": remind_at_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(reminders_edited_record, key, value)

        db.commit()

        db.refresh(reminders_edited_record)

        reminders_edited_record = (
            reminders_edited_record.to_dict()
            if hasattr(reminders_edited_record, "to_dict")
            else vars(reminders_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"reminders_edited_record": reminders_edited_record},
    }
    return res


async def delete_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Reminders)
    query = query.filter(and_(models.Reminders.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        reminders_deleted = record_to_delete.to_dict()
    else:
        reminders_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"reminders_deleted": reminders_deleted},
    }
    return res


async def get_command_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.CommandLogs)

    command_logs_all = query.all()
    command_logs_all = (
        [new_data.to_dict() for new_data in command_logs_all]
        if command_logs_all
        else command_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"command_logs_all": command_logs_all},
    }
    return res


async def get_command_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CommandLogs)
    query = query.filter(and_(models.CommandLogs.id == id))

    command_logs_one = query.first()

    command_logs_one = (
        (
            command_logs_one.to_dict()
            if hasattr(command_logs_one, "to_dict")
            else vars(command_logs_one)
        )
        if command_logs_one
        else command_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"command_logs_one": command_logs_one},
    }
    return res


async def post_command_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostCommandLogs,
):
    user_id: Union[int, float] = raw_data.user_id
    raw_input: str = raw_data.raw_input
    interpreted_intent: str = raw_data.interpreted_intent
    ai_response: str = raw_data.ai_response
    input_type: str = raw_data.input_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "raw_input": raw_input,
        "input_type": input_type,
        "ai_response": ai_response,
        "created_at_dt": created_at_dt,
        "interpreted_intent": interpreted_intent,
    }
    new_command_logs = models.CommandLogs(**record_to_be_added)
    db.add(new_command_logs)
    db.commit()
    db.refresh(new_command_logs)
    command_logs_inserted_record = new_command_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"command_logs_inserted_record": command_logs_inserted_record},
    }
    return res


async def put_command_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCommandLogsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    raw_input: str = raw_data.raw_input
    interpreted_intent: str = raw_data.interpreted_intent
    ai_response: str = raw_data.ai_response
    input_type: str = raw_data.input_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.CommandLogs)
    query = query.filter(and_(models.CommandLogs.id == id))
    command_logs_edited_record = query.first()

    if command_logs_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "raw_input": raw_input,
            "input_type": input_type,
            "ai_response": ai_response,
            "created_at_dt": created_at_dt,
            "interpreted_intent": interpreted_intent,
        }.items():
            setattr(command_logs_edited_record, key, value)

        db.commit()

        db.refresh(command_logs_edited_record)

        command_logs_edited_record = (
            command_logs_edited_record.to_dict()
            if hasattr(command_logs_edited_record, "to_dict")
            else vars(command_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"command_logs_edited_record": command_logs_edited_record},
    }
    return res


async def delete_command_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CommandLogs)
    query = query.filter(and_(models.CommandLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        command_logs_deleted = record_to_delete.to_dict()
    else:
        command_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"command_logs_deleted": command_logs_deleted},
    }
    return res


async def get_feed_sources(
    request: Request,
    db: Session,
):

    query = db.query(models.FeedSources)

    feed_sources_all = query.all()
    feed_sources_all = (
        [new_data.to_dict() for new_data in feed_sources_all]
        if feed_sources_all
        else feed_sources_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"feed_sources_all": feed_sources_all},
    }
    return res


async def get_dashboard_configs(
    request: Request,
    db: Session,
):

    query = db.query(models.DashboardConfigs)

    dashboard_configs_all = query.all()
    dashboard_configs_all = (
        [new_data.to_dict() for new_data in dashboard_configs_all]
        if dashboard_configs_all
        else dashboard_configs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"dashboard_configs_all": dashboard_configs_all},
    }
    return res


async def get_feed_sources_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FeedSources)
    query = query.filter(and_(models.FeedSources.id == id))

    feed_sources_one = query.first()

    feed_sources_one = (
        (
            feed_sources_one.to_dict()
            if hasattr(feed_sources_one, "to_dict")
            else vars(feed_sources_one)
        )
        if feed_sources_one
        else feed_sources_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"feed_sources_one": feed_sources_one},
    }
    return res


async def post_feed_sources(
    request: Request,
    db: Session,
    raw_data: schemas.PostFeedSources,
):
    user_id: Union[int, float] = raw_data.user_id
    source_name: str = raw_data.source_name
    source_type: str = raw_data.source_type
    source_url: str = raw_data.source_url
    config_json: str = raw_data.config_json
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "is_active": is_active,
        "source_url": source_url,
        "config_json": config_json,
        "source_name": source_name,
        "source_type": source_type,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_feed_sources = models.FeedSources(**record_to_be_added)
    db.add(new_feed_sources)
    db.commit()
    db.refresh(new_feed_sources)
    feed_sources_inserted_record = new_feed_sources.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"feed_sources_inserted_record": feed_sources_inserted_record},
    }
    return res


async def put_feed_sources_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFeedSourcesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    source_name: str = raw_data.source_name
    source_type: str = raw_data.source_type
    source_url: str = raw_data.source_url
    config_json: str = raw_data.config_json
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.FeedSources)
    query = query.filter(and_(models.FeedSources.id == id))
    feed_sources_edited_record = query.first()

    if feed_sources_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "is_active": is_active,
            "source_url": source_url,
            "config_json": config_json,
            "source_name": source_name,
            "source_type": source_type,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(feed_sources_edited_record, key, value)

        db.commit()

        db.refresh(feed_sources_edited_record)

        feed_sources_edited_record = (
            feed_sources_edited_record.to_dict()
            if hasattr(feed_sources_edited_record, "to_dict")
            else vars(feed_sources_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"feed_sources_edited_record": feed_sources_edited_record},
    }
    return res


async def delete_feed_sources_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FeedSources)
    query = query.filter(and_(models.FeedSources.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        feed_sources_deleted = record_to_delete.to_dict()
    else:
        feed_sources_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"feed_sources_deleted": feed_sources_deleted},
    }
    return res


async def get_dashboard_configs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DashboardConfigs)
    query = query.filter(and_(models.DashboardConfigs.id == id))

    dashboard_configs_one = query.first()

    dashboard_configs_one = (
        (
            dashboard_configs_one.to_dict()
            if hasattr(dashboard_configs_one, "to_dict")
            else vars(dashboard_configs_one)
        )
        if dashboard_configs_one
        else dashboard_configs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"dashboard_configs_one": dashboard_configs_one},
    }
    return res


async def post_dashboard_configs(
    request: Request,
    db: Session,
    raw_data: schemas.PostDashboardConfigs,
):
    user_id: Union[int, float] = raw_data.user_id
    widget_layout: str = raw_data.widget_layout
    active_feeds: str = raw_data.active_feeds
    theme_overrides: str = raw_data.theme_overrides
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "active_feeds": active_feeds,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "widget_layout": widget_layout,
        "theme_overrides": theme_overrides,
    }
    new_dashboard_configs = models.DashboardConfigs(**record_to_be_added)
    db.add(new_dashboard_configs)
    db.commit()
    db.refresh(new_dashboard_configs)
    dashboard_configs_inserted_record = new_dashboard_configs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "dashboard_configs_inserted_record": dashboard_configs_inserted_record
        },
    }
    return res


async def put_dashboard_configs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDashboardConfigsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    widget_layout: str = raw_data.widget_layout
    active_feeds: str = raw_data.active_feeds
    theme_overrides: str = raw_data.theme_overrides
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.DashboardConfigs)
    query = query.filter(and_(models.DashboardConfigs.id == id))
    dashboard_configs_edited_record = query.first()

    if dashboard_configs_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "active_feeds": active_feeds,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "widget_layout": widget_layout,
            "theme_overrides": theme_overrides,
        }.items():
            setattr(dashboard_configs_edited_record, key, value)

        db.commit()

        db.refresh(dashboard_configs_edited_record)

        dashboard_configs_edited_record = (
            dashboard_configs_edited_record.to_dict()
            if hasattr(dashboard_configs_edited_record, "to_dict")
            else vars(dashboard_configs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"dashboard_configs_edited_record": dashboard_configs_edited_record},
    }
    return res


async def delete_dashboard_configs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DashboardConfigs)
    query = query.filter(and_(models.DashboardConfigs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        dashboard_configs_deleted = record_to_delete.to_dict()
    else:
        dashboard_configs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"dashboard_configs_deleted": dashboard_configs_deleted},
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
            """UHbHxIjoMvbJWrwU_veW0iMOaj7ExlDlcHWM1yu4tXM=""",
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
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    body: str = raw_data.body
    notification_type: str = raw_data.notification_type
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "body": body,
        "title": title,
        "is_read": is_read,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "notification_type": notification_type,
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
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    body: str = raw_data.body
    notification_type: str = raw_data.notification_type
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "body": body,
            "title": title,
            "is_read": is_read,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "notification_type": notification_type,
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
