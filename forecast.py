from datetime import datetime, timedelta
import re

from api import DatabaseInterface, generateNWSRequest
from location import Location
from hazard import Hazard
from attribute import WeatherAttribute

def asIs(value, unused):
    return value

def asFormattedDate(date: datetime):
    return date.astimezone().strftime("%B %d, %Y %I:%M%p").capitalize()

def asFahrenheit(degrees, unit):
    if degrees is None: return None
    if "C" in unit: return int(1.8 * degrees + 32.0)
    return degrees

def asMiles(km, unit):
    if km is None: return None
    if unit == "wmoUnit:m": return round(0.0006214 * km, 1)
    if "km" in unit: return round(0.621371 * km, 2)
    return km

def asInches(mm, unit):
    if mm is None: return None
    if unit == "wmoUnit:mm": return round(mm / 25.4, 2)
    return mm

def asDirection(degrees, unit):
    if degrees is None: return None
    directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW", "N"]
    return directions[round(degrees / 22.5)]

def getValidTimeStart(validTimeString: str):
    if validTimeString is None: return None
    return datetime.fromisoformat(validTimeString.split("/")[0])

def getValidTimeDuration(validTimeString: str):
    if validTimeString is None: return None
    durationString = validTimeString.split("/")[1]
    regexResult = re.search(r"P(?:(\d+)D)?(?:T(\d+)H)?", durationString)
    return int(regexResult.group(2) or 0) + (int(regexResult.group(1) or 0) * 24)

def getValidTimeEnd(validTimeString: str):
    return getValidTimeStart(validTimeString) + timedelta(hours=getValidTimeDuration(validTimeString)-1)


class RawForecastData:
    def __init__(self, forecastDataObject: dict[str, int | str], conversionFunction=None, extendDurations=False):
        self.datapoints: list[int | str] = []

        unit = forecastDataObject["uom"] if "uom" in forecastDataObject.keys() else None
        if conversionFunction is None: conversionFunction = asIs

        for forecastValue in forecastDataObject["values"]:
            duration = getValidTimeDuration(forecastValue["validTime"])
            self.datapoints += [conversionFunction(forecastValue["value"], unit)] * duration
            if extendDurations and duration > 12 and duration < 24: self.datapoints += [None] * (24 - duration)
    
    @staticmethod
    def generateMultiple(parent, forecastDataObject: dict[str], generationFunction=None):
        return list(filter(lambda v: v is not None, [
            generationFunction(parent, item, getValidTimeStart(forecastValue["validTime"]), getValidTimeEnd(forecastValue["validTime"]))
            for forecastValue in forecastDataObject["values"]
            for item in forecastValue["value"]
        ]))

    @staticmethod
    def clean(attrs: list):
        removal = []
        for a in attrs:
            results = list(filter(lambda b: a == b or (a.weatherEQ(b) and b.start - a.end == timedelta(hours=1)), attrs))
            if len(results) == 1: continue

            results[0].end = results[1].end
            removal.append(results[1])
        
        if len(removal) == 0: return attrs
        for a in removal: attrs.remove(a)
        return RawForecastData.clean(attrs)
    
    def __len__(self):
        return len(self.datapoints)

    def __iter__(self):
        return iter(self.datapoints)
    
    def __getitem__(self, index):
        return self.datapoints[index] if index >= 0 and index < len(self) else None

class RawForecast(DatabaseInterface):
    def __init__(self, location: Location, forecastData: dict[str]):
        self.location = location

        self.updateTime = datetime.fromisoformat(forecastData["updateTime"])
        self.validStartTime = getValidTimeStart(forecastData["validTimes"])
        self.validDuration = getValidTimeDuration(forecastData["validTimes"])

        self.attributes: list[WeatherAttribute] = RawForecastData.generateMultiple(self, forecastData["weather"], WeatherAttribute.generate)
        self.attributes = RawForecastData.clean(self.attributes)

        self.hazards: list[Hazard] = RawForecastData.generateMultiple(self, forecastData["hazards"], Hazard.generate)
        self.hazards = RawForecastData.clean(self.hazards)

        self.temperature = RawForecastData(forecastData["temperature"], asFahrenheit)
        self.apparentTemperature = RawForecastData(forecastData["apparentTemperature"], asFahrenheit)
        self.minTemperature = RawForecastData(forecastData["minTemperature"], asFahrenheit, extendDurations=True)
        self.maxTemperature = RawForecastData(forecastData["maxTemperature"], asFahrenheit, extendDurations=True)
        self.heatIndex = RawForecastData(forecastData["heatIndex"], asFahrenheit)
        self.windChill = RawForecastData(forecastData["windChill"], asFahrenheit)

        self.windSpeed = RawForecastData(forecastData["windSpeed"], asMiles)
        self.windDirection = RawForecastData(forecastData["windDirection"], asDirection)

        self.dewpoint = RawForecastData(forecastData["dewpoint"], asFahrenheit)
        self.relativeHumidity = RawForecastData(forecastData["relativeHumidity"])
        self.skyCover = RawForecastData(forecastData["skyCover"])
        self.visibility = RawForecastData(forecastData["visibility"], asMiles)

        self.probabilityOfPrecipitation = RawForecastData(forecastData["probabilityOfPrecipitation"])
        self.quantitativePrecipitation = RawForecastData(forecastData["quantitativePrecipitation"], asInches)
        self.snowfallAmount = RawForecastData(forecastData["snowfallAmount"], asInches)
        self.iceAccumulation = RawForecastData(forecastData["iceAccumulation"], asInches)

    @staticmethod
    def generate(location: Location):
        if location is None: return None
        url = f"https://api.weather.gov/gridpoints/{location.wfo}/{location.gridX},{location.gridY}"

        response_json = generateNWSRequest(url)
        return RawForecast(location, response_json) if response_json is not None else None
    
    def __iter__(self):
        return iter((
            self.temperature,
            self.apparentTemperature,
            self.minTemperature,
            self.maxTemperature,
            self.heatIndex,
            self.windChill,
            self.windSpeed,
            self.windDirection,
            self.dewpoint,
            self.relativeHumidity,
            self.skyCover,
            self.visibility,
            self.probabilityOfPrecipitation,
            self.quantitativePrecipitation,
            self.snowfallAmount,
            self.iceAccumulation
        ))
    
    def hourAfterStart(self, hour: int):
        return self.validStartTime + timedelta(hours=hour)
    
    def dataIdentification(self):
        return (
            '''
                SELECT forecast_id
                    FROM forecasts
                    WHERE location_id = %s AND forecast_generate_date = %s
            ''',
            (
                self.location.id,
                self.updateTime
            )
        )
    
    def dataInsertion(self):
        return (
            '''
                INSERT INTO forecasts
                    (location_id, forecast_generate_date)
                    VALUES (%s, %s)
            ''',
            (
                self.location.id,
                self.updateTime
            )
        )
    
    def hourData(self):
        return (
            '''
                INSERT INTO forecast_hours
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ''',
            [
                (
                    self.hourAfterStart(hour),
                    self.id,
                    *(data[hour] for data in self)
                )
                for hour in range(self.validDuration)
            ]
        )
