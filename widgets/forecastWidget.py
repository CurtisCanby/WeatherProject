from datetime import datetime, UTC

from api import DatabaseInterface
from location import LocationCollection

from widgets.units import (
    clearLayout,
    getWeatherIcon,
    asLocalDatetime,
    ForecastUnits,
    ForecastMode,
    DisplayMode,
    ComparisonTiming
)

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
            
class CurrentForecastDBI(DatabaseInterface):
    def __init__(self):
        pass
    
    def dataQuery(self):
        return (
            """
                SELECT forecast_hour, real_temperature, apparent_temperature, sky_coverage_pct, precip_pct, snow_quant
                FROM forecasts JOIN forecast_hours USING (forecast_id)
                WHERE forecast_hour = DATE_FORMAT(NOW(), "%Y-%m-%d %H:00:00")
                    AND forecast_id = (SELECT forecast_id FROM forecasts WHERE location_id = %s ORDER BY forecast_id DESC LIMIT 1)
            """,
            (LocationCollection.current.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        data = response[0]
        self.pixmap = getWeatherIcon(data[0], *data[3:], 144)
        self.real_temp = data[1]
        self.feels_temp = data[2]

class ForecastHiLoDBI(DatabaseInterface):
    def __init__(self):
        pass
    
    def dataQuery(self):
        return (
            """
                SELECT minimum_temperature, maximum_temperature
                FROM forecast_hours
                WHERE forecast_id = (SELECT MAX(forecast_id) FROM forecasts WHERE location_id = %s)
	                AND forecast_hour >= NOW()
                    AND forecast_hour <  NOW() + INTERVAL 24 HOUR
            """,
            (LocationCollection.current.id, )
        )
    
    @classmethod
    def temperatureRegion(self, temperature: int):
        if ForecastUnits.using_metric: temperature = round((temperature - 32) * (5/9))

        r = temperature % 10
        n = temperature - r

        if r < 3:
            return f"lower {n}s"
        elif r > 6:
            return f"upper {n}s"
        else:
            return f"mid {n}s"
    
    def dataResponse(self, response: list[tuple]):
        min_ends_first = None
        min_temp_a = []
        max_temp_a = []

        for data in response:
            if data[0] not in min_temp_a: min_temp_a.append(data[0])
            if data[1] not in max_temp_a: max_temp_a.append(data[1])
            if None in data and min_ends_first is None: min_ends_first = data[0] is None

        if min_ends_first:
            min_temp = min_temp_a[0] if min_temp_a[0] is not None else min_temp_a[1]
            max_temp = max_temp_a[-1] if max_temp_a[-1] is not None else max_temp_a[-2]
        else:
            min_temp = min_temp_a[-1] if min_temp_a[-1] is not None else min_temp_a[-2]
            max_temp = max_temp_a[0] if max_temp_a[0] is not None else max_temp_a[1]

        low_message = f"Lows in the {self.temperatureRegion(min_temp)}."
        high_message = f"Highs in the {self.temperatureRegion(max_temp)}."

        self.message = "\n".join((low_message, high_message) if min_ends_first else (high_message, low_message))

class ForecastSummaryDBI(DatabaseInterface):
    def __init__(self):
        pass
    
    def dataQuery(self):
        return (
            """
                SELECT attribute_weather, attribute_coverage, attribute_intensity, attribute_start_time, attribute_end_time
                FROM forecast_attributes
                WHERE forecast_id = (SELECT MAX(forecast_id) FROM forecasts WHERE location_id = %s)
	                AND attribute_start_time >= NOW() - INTERVAL  1 HOUR
                    AND attribute_end_time   <= NOW() + INTERVAL 12 HOUR
            """,
            (LocationCollection.current.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        co = ForecastUnits.coverage_order
        io = ForecastUnits.intensity_order
        response.sort(key=lambda data: co.index(data[1]) * (1 + io.index(data[2])), reverse=True)

        self.message = f"No significant weather for the next 12 hours." if len(response) == 0 else ForecastUnits.asText(*response[0])

class ForecastHoursDBI(DatabaseInterface):
    def __init__(self):
        pass
    
    def dataQuery(self):
        return (
            """
                SELECT *
                FROM forecast_hours
                WHERE forecast_id = (SELECT MAX(forecast_id) FROM forecasts WHERE location_id = %s)
	                AND forecast_hour >= NOW() - INTERVAL  1 HOUR
                    AND forecast_hour <= NOW() + INTERVAL 24 HOUR
            """,
            (LocationCollection.current.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        self.response = response

class ComparisonDBI(DatabaseInterface):
    queries = {
        ComparisonTiming.CURRENT: "SELECT MAX(forecast_id) FROM fh",
        ComparisonTiming.SIX_HOURS_AGO: "SELECT MAX(forecast_id) FROM fh WHERE forecast_generate_date < (NOW() - INTERVAL 6 HOUR)",
        ComparisonTiming.ONE_DAY_AGO: "SELECT MAX(forecast_id) FROM fh WHERE forecast_generate_date < (NOW() - INTERVAL 1 DAY)",
        ComparisonTiming.THREE_DAYS_AGO: "SELECT MAX(forecast_id) FROM fh WHERE forecast_generate_date < (NOW() - INTERVAL 3 DAY)",
        ComparisonTiming.EARLIEST: "SELECT MIN(forecast_id) FROM fh"
    }

    def __init__(self):
        self.current_view = ComparisonTiming.CURRENT

    def setView(self, view: ComparisonTiming):
        self.current_view = view
    
    def dataQuery(self):
        return (
            f"""
                WITH
                    fh AS (
                        SELECT *
                        FROM forecast_hours JOIN forecasts USING (forecast_id)
                        WHERE location_id = %s
                            AND forecast_hour >= NOW() - INTERVAL  1 HOUR
                            AND forecast_hour <= NOW() + INTERVAL 24 HOUR
                    )
                SELECT *
                FROM fh
                WHERE forecast_id = ({ComparisonDBI.queries[self.current_view]})
            """,
            (LocationCollection.current.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        self.response = response

class ForecastWidget(QWidget):
    def __init__(self, parent: QWidget):
        super().__init__(parent)

        self.currentData = None

        font = self.font()
        font.setPointSize(18)
        self.setFont(font)

        self.main_layout = QHBoxLayout()
        self.main_layout.setContentsMargins(0,0,0,0)
        self.main_layout.setSpacing(10)
        self.setLayout(self.main_layout)

    def changeDisplayMode(self, mode: ForecastMode):
        if type(mode) is not ForecastMode: return
        self.display_mode = mode

    def changeView(self, view: DisplayMode):
        self.in_forecast_mode = view == DisplayMode.FORECAST

    def setResponse(self, db_data: list[tuple]):
        self.currentData = db_data

    def generateLabel(self, datapoint, unit: ForecastUnits.UnitType, heading: str = None) -> QHBoxLayout:
        layout = QHBoxLayout()

        if heading is not None and len(heading) > 0:
            header = QLabel(heading, alignment=Qt.AlignmentFlag.AlignVCenter)
            font = header.font()
            font.setPointSize(12)
            font.setItalic(True)
            header.setFont(font)
            layout.addWidget(header, stretch=1)

        label = QLabel(ForecastUnits.withUnit(datapoint, unit), alignment=Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(heading is not None and len(heading) == 0)
        layout.addWidget(label)

        font = label.font()
        font.setPointSize(16 if heading is not None else 30)
        font.setBold(heading is None)
        label.setFont(font)

        return layout

    def refresh(self):
        clearLayout(self.main_layout)

        current_hour = asLocalDatetime(datetime.now(UTC).replace(minute=0, second=0, microsecond=0))
        align = Qt.AlignmentFlag.AlignCenter
        units = ForecastUnits.UnitType

        for data in self.currentData:
            hour_frame = QFrame()
            hour_frame.setMinimumWidth(160)
            hour_frame.setMaximumWidth(160)
            self.main_layout.addWidget(hour_frame)

            hour_layout = QVBoxLayout()
            hour_layout.setSpacing(10)
            hour_frame.setLayout(hour_layout)

            date: datetime = data[0] if self.in_forecast_mode else data[1]

            local_hour: datetime = asLocalDatetime(date)
            local_hour_str = local_hour.strftime("%I%p").lower().removeprefix("0")
            hour_label = QLabel("Now" if local_hour == current_hour else local_hour_str, alignment=align)
            hour_label.setFont(self.font())
            hour_layout.addWidget(hour_label)

            hour_image = QLabel(alignment=align, margin=10)
            hour_image.setPixmap(getWeatherIcon(date, data[12], data[14], data[16], 64))
            hour_layout.addWidget(hour_image)

            match self.display_mode:
                case ForecastMode.TEMPERATURE:
                    hour_layout.addLayout(self.generateLabel(data[2], units.TEMPERATURE))
                    hour_layout.addStretch(10)
                    hour_layout.addLayout(self.generateLabel(data[3], units.TEMPERATURE, "Feels Like"))
                    if data[6] is not None:
                        hour_layout.addLayout(self.generateLabel(data[6], units.TEMPERATURE, "Heat Index"))
                    if data[7] is not None:
                        hour_layout.addLayout(self.generateLabel(data[7], units.TEMPERATURE, "Wind Chill"))
                
                case ForecastMode.AIR:
                    hour_layout.addLayout(self.generateLabel(data[8], units.SPEED))
                    hour_layout.addLayout(self.generateLabel(data[9], units.NONE, ""))
                    hour_layout.addStretch(10)
                    hour_layout.addLayout(self.generateLabel(data[10], units.TEMPERATURE, "Dewpoint"))
                    hour_layout.addLayout(self.generateLabel(data[11], units.PERCENTAGE, "Humidity"))
                    hour_layout.addLayout(self.generateLabel(data[12], units.PERCENTAGE, "Clouds"))
                    hour_layout.addLayout(self.generateLabel(data[13], units.DISTANCE, "Visibility"))

                case ForecastMode.PRECIPITATION:
                    hour_layout.addLayout(self.generateLabel(data[14], units.PERCENTAGE))
                    hour_layout.addStretch(10)
                    if data[15] is not None and data[15] > 0: hour_layout.addLayout(self.generateLabel(data[15], units.LENGTH, "Rain"))
                    if data[16] is not None and data[16] > 0: hour_layout.addLayout(self.generateLabel(data[16], units.LENGTH, "Snow"))
                    if data[17] is not None and data[17] > 0: hour_layout.addLayout(self.generateLabel(data[17], units.LENGTH, "Ice"))
        
        if len(self.currentData) < 25:
            unavailable_label = QLabel("Additional\nWeather Data\nNot Available", alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True)
            unavailable_label.setMinimumWidth(400)
            font = unavailable_label.font()
            font.setPointSize(20)
            font.setItalic(True)
            unavailable_label.setFont(font)
            self.main_layout.addWidget(unavailable_label)