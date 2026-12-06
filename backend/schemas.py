# -*- coding: utf-8 -*-
"""Pydantic 请求/响应模型"""
from typing import Optional, List
from pydantic import BaseModel


class BoxItem(BaseModel):
    cls: str
    conf: float
    x1: float
    y1: float
    x2: float
    y2: float


class DetectResult(BaseModel):
    count: int
    max_conf: float
    boxes: List[BoxItem]


class DeviceIn(BaseModel):
    device_id: str
    location: Optional[str] = None
    lng: Optional[float] = None
    lat: Optional[float] = None
    threshold: Optional[float] = 0.55


class DeviceUpdate(BaseModel):
    location: Optional[str] = None
    lng: Optional[float] = None
    lat: Optional[float] = None
    threshold: Optional[float] = None
    status: Optional[str] = None


class AlarmHandle(BaseModel):
    handler: str
    handle_note: Optional[str] = None


class StreamStart(BaseModel):
    source: str                      # RTSP 地址 / 摄像头编号 / 本地视频路径
    device_id: str
    alarm_type: str = 'search'
    fps: Optional[int] = 5
    lng: Optional[float] = None
    lat: Optional[float] = None
    altitude: Optional[float] = None


class LoginIn(BaseModel):
    username: str
    password: str
