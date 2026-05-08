from datetime import datetime

from location import Location
from api import DatabaseInterface

class HazardDetection(DatabaseInterface):
    def __init__(self, location: Location):
        self.location = location

    def __iter__(self):
        return iter(self.hazards)

    def dataQuery(self):
        return (
            """
                WITH
	                ho AS (
		                SELECT hazard_occurrence_id, hazard_desc, hazard_sig_desc, hazard_start_time, hazard_end_time
                        FROM hazard_occurrences
                            JOIN forecasts ON forecasts.forecast_id = hazard_occurrences.detection_forecast_id
                            JOIN hazards USING (hazard_id)
                            JOIN hazard_significances USING (hazard_sig_id)
                        WHERE
                            location_id = %s AND
                            hazard_end_time > NOW()
	                )
                SELECT *
                FROM ho
                WHERE
                    hazard_occurrence_id IN (
                        SELECT DISTINCT MAX(hazard_occurrence_id) OVER (PARTITION BY hazard_desc, hazard_sig_desc)
                        FROM ho
                    )
            """,
            (self.location.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        self.hazards: list[Hazard] = []

        for hazard in response:
            new_hazard = Hazard(None, None, *hazard[3:])
            new_hazard.id = hazard[0]
            new_hazard.code = hazard[1]
            new_hazard.significance = hazard[2]
            self.hazards.append(new_hazard)

class Hazard(DatabaseInterface):
    def __init__(self, forecastObject, hazardObject: dict[str], start: datetime, end: datetime):
        self.start = start
        self.end = end
        if hazardObject is None: return

        self.forecast = forecastObject
        self.code = hazardObject["phenomenon"]
        self.significance = hazardObject["significance"]
        self.event_number = hazardObject["event_number"]

    def weatherEQ(self, other: "Hazard"):
        return (
            type(self) == type(other) and
            self.code == other.code and
            self.significance == other.significance and
            self.event_number == other.event_number
        )
    
    @staticmethod
    def generate(forecast, hazardObject, start, end):
        if hazardObject is None: return None
        return Hazard(forecast, hazardObject, start, end)
    
    def dataIdentification(self):
        return (
            '''
                SELECT hazard_occurrence_id
                FROM hazard_occurrences
                WHERE hazard_id = (SELECT hazard_id FROM hazards WHERE hazard_code = %s)
                    AND hazard_sig_id = (SELECT hazard_sig_id FROM hazard_significances WHERE hazard_sig_code = %s)
                    AND hazard_start_time = %s
                    AND hazard_end_time = %s
            ''',
            (
                self.code,
                self.significance,
                self.start,
                self.end
            )
        )
    
    def dataInsertion(self):
        return (
            '''
                INSERT INTO hazard_occurrences
                    (hazard_id, hazard_sig_id, event_number, detection_forecast_id, hazard_start_time, hazard_end_time)
                SELECT
                    hazard_id, hazard_sig_id, %s, %s, %s, %s
                FROM
                    hazards CROSS JOIN hazard_significances
                WHERE
                    hazard_code = %s AND hazard_sig_code = %s
            ''',
            (
                self.event_number,
                self.forecast.id,
                self.start,
                self.end,
                self.code,
                self.significance
            )
        )