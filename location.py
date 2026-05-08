from collections.abc import Iterator

from api import DatabaseInterface, generateNWSRequest

class Location(DatabaseInterface):
    def __init__(self, latitude: float, longitude: float, locationDataObject: dict[str]):
        self.latitude = latitude
        self.longitude = longitude
        if locationDataObject is None: return

        self.wfo = locationDataObject["gridId"]
        self.gridX = locationDataObject["gridX"]
        self.gridY = locationDataObject["gridY"]
        self.locationName = locationDataObject["relativeLocation"]["city"]
        self.locationTerritory = locationDataObject["relativeLocation"]["state"]
    
    def __str__(self):
        return f"{self.locationName}, {self.locationTerritory} ({self.wfo} {self.gridX},{self.gridY})"
    
    def __eq__(self, other: "Location"):
        if type(other) is not Location: return False
        return str(self) == str(other)
    
    @staticmethod
    def generate(latitude: float, longitude: float):
        url = f"https://api.weather.gov/points/{latitude},{longitude}"

        response_json = generateNWSRequest(url)
        if response_json.get("status", None) == 404: return None
        if response_json.get("gridId", None) is None: return None
        return Location(float(latitude), float(longitude), response_json) if response_json is not None else None
    
    def dataIdentification(self):
        return (
            '''
                SELECT location_id
                    FROM locations
                    WHERE nws_wfo = %s AND nws_grid_x = %s AND nws_grid_y = %s
            ''',
            (
                self.wfo,
                self.gridX,
                self.gridY
            )
        )
    
    def dataInsertion(self):
        return (
            '''
                INSERT INTO locations
                    (location_lat, location_lon, location_name, location_territory, nws_wfo, nws_grid_x, nws_grid_y)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
            ''',
            (
                self.latitude,
                self.longitude,
                self.locationName,
                self.locationTerritory,
                self.wfo,
                self.gridX,
                self.gridY
            )
        )
    
class LocationStats(DatabaseInterface):
    def __init__(self, location: Location):
        self.location = location
    
    def dataQuery(self):
        return (
            """
                SELECT COUNT(DISTINCT forecast_id), COUNT(*)
                FROM forecasts JOIN forecast_hours USING (forecast_id)
                WHERE location_id = %s
            """,
            (self.location.id, )
        )
    
    def dataResponse(self, response: list[tuple]):
        self.forecasts = response[0][0]
        self.total = response[0][1]

class LocationCollection(DatabaseInterface):
    current = None

    def __init__(self):
        self.locations: list[Location] = []
    
    def __iter__(self) -> Iterator[Location]:
        return iter(self.locations)

    def dataQuery(self):
        return ("SELECT * FROM locations",)
           
    def dataResponse(self, response: list[tuple]):
        self.locations = []
        for location in response:
            new_location = Location(*location[1:3], None)
            new_location.id = location[0]
            new_location.locationName = location[3]
            new_location.locationTerritory = location[4]
            new_location.wfo = location[5]
            new_location.gridX = location[6]
            new_location.gridY = location[7]

            if LocationCollection.current is None: LocationCollection.current = new_location
            self.locations.append(new_location)