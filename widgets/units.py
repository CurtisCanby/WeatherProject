from datetime import datetime, UTC
from enum import Enum
from math import floor
from typing import TypeVar

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLayout

T = TypeVar("T")

def asLocalDatetime(dt: datetime):
    return dt.replace(tzinfo=UTC).astimezone()

def clearLayout(layout: QLayout):
    while layout.count() > 0:
        item = layout.takeAt(0)
        if item.widget() is not None:
            item.widget().deleteLater()
        else:
            clearLayout(item.layout())

def getWeatherIcon(time: datetime, sky_cover: int, rain_chance: int, snow_chance: float, length: int):
    hour = asLocalDatetime(time).hour
    night_mode = hour >= 20 or hour <= 6
    icon_name = "sunny"
    
    if snow_chance is not None and snow_chance > 0:
        icon_name = "snow"
    elif rain_chance is not None and rain_chance >= 40:
        icon_name = "rain-night" if night_mode else "rain"
    elif sky_cover is not None and sky_cover >= 60:
        icon_name = "cloud-night" if night_mode else "cloud"
    elif sky_cover is not None and sky_cover >= 30:
        icon_name = "cloud-night" if night_mode else "partly-cloudy"
        
    return QPixmap(f"widgets/icons/{icon_name}.svg").scaled(length, length, aspectMode=Qt.AspectRatioMode.KeepAspectRatioByExpanding, mode=Qt.TransformationMode.SmoothTransformation)

class DisplayMode(Enum):
    FORECAST = "Forecast"
    COMPARISON = "Comparison"

class ComparisonTiming(Enum):
    CURRENT = "Current"
    SIX_HOURS_AGO = "6 hours ago"
    ONE_DAY_AGO = "1 day ago"
    THREE_DAYS_AGO = "3 days ago"
    EARLIEST = "Earliest"

class ForecastMode(Enum):
    TEMPERATURE = "Temperature"
    AIR = "Air"
    PRECIPITATION = "Precipitation"

class ForecastUnits:
    using_metric = False

    class UnitType(Enum):
        TEMPERATURE = "Temperature"
        SPEED = "Speed"
        DISTANCE = "Distance"
        LENGTH = "Length"
        PERCENTAGE = "Percentage"
        NONE = "None"

    coverage_order = [
        None,
        "slight_chance",
        "brief",
        "few",
        "chance",
        "patchy",
        "isolated",
        "occasional",
        "intermittent",
        "scattered",
        "periods",
        "areas",
        "likely",
        "frequent",
        "numerous",
        "definite",
        "widespread"
    ]

    intensity_order = [None, "very_light", "light", "moderate", "heavy"]

    @staticmethod
    def withUnit(value, unit_kind: UnitType) -> str:
        if value is None or type(unit_kind) is not ForecastUnits.UnitType: return "---"

        match unit_kind:
            case ForecastUnits.UnitType.TEMPERATURE:
                if ForecastUnits.using_metric: value = round((value - 32) * (5/9))
                return f"{value}°"
            case ForecastUnits.UnitType.SPEED:
                if ForecastUnits.using_metric: value = round(float(value) * 1.609344)
                return f"{value} {"mph" if not ForecastUnits.using_metric else "kph"}"
            case ForecastUnits.UnitType.DISTANCE:
                if ForecastUnits.using_metric: value = round(float(value) * 1.609344)
                return f"{floor(value * 10) / 10} {"mi" if not ForecastUnits.using_metric else "km"}"
            case ForecastUnits.UnitType.LENGTH:
                if ForecastUnits.using_metric: value = round(float(value) * 25.4)
                return f"{value} {"in" if not ForecastUnits.using_metric else "mm"}"
            case ForecastUnits.UnitType.PERCENTAGE:
                return f"{value}%"
            case ForecastUnits.UnitType.NONE:
                return str(value)
            
    @staticmethod
    def asText(weather: str, coverage: str, intensity: str, start: datetime, end: datetime):
        now = datetime.now().astimezone()
        is_current = now > start.astimezone()
        duration = round(((end if is_current else start).astimezone() - now).total_seconds() / 3600)
        
        match weather:
            case "rain":
                if ForecastUnits.coverage_order.index(coverage) > 10:
                    return f"{intensity.capitalize()} rain {"for the next" if is_current else "beginning in"} {duration} hours."
            case _:
                return f"No significant weather for the next 12 hours."