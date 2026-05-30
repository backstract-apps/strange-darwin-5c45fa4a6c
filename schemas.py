from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class CommandLogs(BaseModel):
    user_id: int
    raw_input: str
    interpreted_intent: Optional[str]=None
    ai_response: Optional[str]=None
    input_type: str
    created_at_dt: Optional[Any]=None


class ReadCommandLogs(BaseModel):
    user_id: int
    raw_input: str
    interpreted_intent: Optional[str]=None
    ai_response: Optional[str]=None
    input_type: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DashboardConfigs(BaseModel):
    user_id: int
    widget_layout: Optional[str]=None
    active_feeds: Optional[str]=None
    theme_overrides: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadDashboardConfigs(BaseModel):
    user_id: int
    widget_layout: Optional[str]=None
    active_feeds: Optional[str]=None
    theme_overrides: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class FeedSources(BaseModel):
    user_id: int
    source_name: str
    source_type: str
    source_url: Optional[str]=None
    config_json: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadFeedSources(BaseModel):
    user_id: int
    source_name: str
    source_type: str
    source_url: Optional[str]=None
    config_json: Optional[str]=None
    is_active: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    user_id: int
    title: str
    body: Optional[str]=None
    notification_type: str
    is_read: int
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    user_id: int
    title: str
    body: Optional[str]=None
    notification_type: str
    is_read: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Reminders(BaseModel):
    user_id: int
    task_id: Optional[Union[int, float]]=None
    title: str
    remind_at_dt: Any
    is_triggered: int
    source: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadReminders(BaseModel):
    user_id: int
    task_id: Optional[Union[int, float]]=None
    title: str
    remind_at_dt: Any
    is_triggered: int
    source: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Tasks(BaseModel):
    user_id: int
    title: str
    description: Optional[str]=None
    priority: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: int
    source: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadTasks(BaseModel):
    user_id: int
    title: str
    description: Optional[str]=None
    priority: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: int
    source: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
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




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostReminders(BaseModel):
    user_id: int = Field(...)
    task_id: Optional[int]=None
    title: str = Field(..., max_length=255)
    remind_at_dt: str = Field(..., max_length=100)
    is_triggered: int = Field(...)
    source: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTasks(BaseModel):
    user_id: int = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    priority: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: int = Field(...)
    source: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTasksId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    priority: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: int = Field(...)
    source: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRemindersId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    task_id: Optional[int]=None
    title: str = Field(..., max_length=255)
    remind_at_dt: str = Field(..., max_length=100)
    is_triggered: int = Field(...)
    source: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCommandLogs(BaseModel):
    user_id: int = Field(...)
    raw_input: str = Field(..., max_length=100)
    interpreted_intent: Optional[str]=None
    ai_response: Optional[str]=None
    input_type: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCommandLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    raw_input: str = Field(..., max_length=100)
    interpreted_intent: Optional[str]=None
    ai_response: Optional[str]=None
    input_type: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostFeedSources(BaseModel):
    user_id: Union[int, float] = Field(...)
    source_name: str = Field(..., max_length=255)
    source_type: str = Field(..., max_length=50)
    source_url: Optional[str]=None
    config_json: Optional[str]=None
    is_active: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFeedSourcesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    source_name: str = Field(..., max_length=255)
    source_type: str = Field(..., max_length=50)
    source_url: Optional[str]=None
    config_json: Optional[str]=None
    is_active: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDashboardConfigs(BaseModel):
    user_id: Union[int, float] = Field(...)
    widget_layout: Optional[str]=None
    active_feeds: Optional[str]=None
    theme_overrides: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDashboardConfigsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    widget_layout: Optional[str]=None
    active_feeds: Optional[str]=None
    theme_overrides: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    user_id: int = Field(...)
    title: str = Field(..., max_length=255)
    body: Optional[str]=None
    notification_type: str = Field(..., max_length=50)
    is_read: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    body: Optional[str]=None
    notification_type: str = Field(..., max_length=50)
    is_read: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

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



# Query Parameter Validation Schemas

class GetRemindersIdQueryParams(BaseModel):
    """Query parameter validation for get_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTasksIdQueryParams(BaseModel):
    """Query parameter validation for get_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTasksIdQueryParams(BaseModel):
    """Query parameter validation for delete_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRemindersIdQueryParams(BaseModel):
    """Query parameter validation for delete_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCommandLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_command_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCommandLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_command_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFeedSourcesIdQueryParams(BaseModel):
    """Query parameter validation for get_feed_sources_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFeedSourcesIdQueryParams(BaseModel):
    """Query parameter validation for delete_feed_sources_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDashboardConfigsIdQueryParams(BaseModel):
    """Query parameter validation for get_dashboard_configs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDashboardConfigsIdQueryParams(BaseModel):
    """Query parameter validation for delete_dashboard_configs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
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
