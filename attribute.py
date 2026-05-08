from datetime import datetime

from api import DatabaseInterface

class WeatherAttribute(DatabaseInterface):
    def __init__(self, forecastObject, attributeObject: dict[str], start: datetime, end: datetime):
        self.forecast = forecastObject
        self.weather: str = attributeObject["weather"]
        self.coverage: str = attributeObject["coverage"]
        self.intensity: str = attributeObject["intensity"]
        self.start = start
        self.end = end
    
    def __eq__(self, other: "WeatherAttribute"):
        return (
            self.weatherEQ(other) and
            self.forecast == other.forecast and
            self.start == other.start and
            self.end == self.end
        )
    
    def weatherEQ(self, other: "WeatherAttribute"):
        return (
            type(other) == type(self) and
            self.weather == other.weather and
            self.coverage == other.coverage and
            self.intensity == other.intensity
        )
    
    @staticmethod
    def generate(forecast, attributeObject, start, end):
        if attributeObject is None: return None
        if attributeObject["weather"] is None and attributeObject["coverage"] is None and attributeObject["intensity"] is None: return None
        return WeatherAttribute(forecast, attributeObject, start, end)
    
    def dataIdentification(self):
        return (
            '''
                SELECT attribute_number
                    FROM forecast_attributes
                    WHERE forecast_id = %s
                        AND attribute_weather = %s
                        AND attribute_coverage = %s
                        AND attribute_intensity = %s
                        AND attribute_start_time = %s
                        AND attribute_end_time = %s
            ''',
            (
                self.forecast.id,
                self.weather,
                self.coverage,
                self.intensity,
                self.start,
                self.end
            )
        )
    
    def dataInsertion(self):
        return (
            '''
                INSERT INTO forecast_attributes
                    (forecast_id, attribute_number, attribute_weather, attribute_coverage, attribute_intensity, attribute_start_time, attribute_end_time)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
            ''',
            (
                self.forecast.id,
                self.forecast.attributes.index(self) + 1,
                self.weather,
                self.coverage,
                self.intensity,
                self.start,
                self.end
            )
        )