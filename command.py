from datetime import datetime, timedelta, UTC
from time import sleep
from math import ceil

from location import Location, LocationStats, LocationCollection
from hazard import HazardDetection
from forecast import asFormattedDate, RawForecast
from api import DatabaseAPI

def formatPastDate(date: datetime):
    delta = datetime.now(UTC) - date
    
    if delta.days > 0:
        return f"{delta.days} day{"s" if delta.days > 1 else ""} ago"
    elif delta.seconds > 6000:
        return f"{round(delta.seconds / 3600)} hours ago"
    elif delta.seconds > 100:
        return f"{round(delta.seconds / 60)} minutes ago"
    else:
        return f"{delta.seconds} seconds ago"

def getNextTimeInterval():
    now = datetime.now(UTC)
    delta = timedelta(hours=now.hour % 3, minutes=now.minute, seconds=now.second)
    return (timedelta(hours=5, minutes=40) - delta).seconds % 10800

def generateForecastData(database: DatabaseAPI, location: Location):
    forecast = RawForecast.generate(location)
    if forecast is None: return []

    return_arr = []

    forecast_in_db = database.checkInsert(forecast)
    if forecast_in_db:
        return_arr.append(f"Most recent forecast generated {formatPastDate(forecast.updateTime)} (#{forecast.id}).")
    else:
        database.insertAll(forecast.hourData())

        database.checkAll(forecast.hazards)
        database.insertAll(forecast.hazards)

        database.checkAll(forecast.attributes)
        database.insertAll(forecast.attributes)

        return_arr.append(f"New forecast generated (#{forecast.id})!")

    location_stats = LocationStats(location)
    database.query(location_stats)
    return_arr.append(f"For {location}, there are currently {location_stats.forecasts} forecasts in the database covering {location_stats.total} datapoints.")

    hazard_detection = HazardDetection(location)
    database.query(hazard_detection)
    return_arr += [f"{h.code} {h.significance} in effect until {asFormattedDate(h.end)}!" for h in hazard_detection]

    return return_arr  

if (__name__ == "__main__"):
    database = DatabaseAPI()

    locationCollection = LocationCollection()
    database.query(locationCollection)
    
    while True:
        for location in locationCollection:
            forecast_messages = generateForecastData(database, locationCollection)
            if len(forecast_messages) > 1: print(*forecast_messages[2:])

        print(f"Next regular forecast will generate in about {ceil(getNextTimeInterval() / 60):.0f} minutes.")
        sleep(300)