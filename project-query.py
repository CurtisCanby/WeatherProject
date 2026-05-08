from datetime import datetime, UTC

from api import DatabaseAPI

def projectQuery():
    database = DatabaseAPI()
    
    # MINIMUM TEMPERATURE
    #
    # This is the minimum temperature calculated from the real temperature for each day.
    # This stretches from October 16, 2025 to about 7 days after the query.
    #
    # This query uses data accumulated in Shepherdstown, WV only.
    print("MINIMUM TEMPERATURE")
    min_temp = database.query('''
        SELECT
            DATE(forecast_hour) AS forecast_date,
            MIN(real_temperature)
        FROM forecast_hours JOIN forecasts USING (forecast_id)
        WHERE location_id = 1
        GROUP BY DATE(forecast_hour)
        ORDER BY forecast_date
    ''')
    for date_entry in min_temp:
        print(f"{date_entry[0]}: {date_entry[1]:4d} F")
    print()

    # AVERAGE WIND SPEED
    #
    # This is a cumulative average wind speed for each day
    # This stretches from October 16, 2025 to about 7 days after the query.
    #
    # This query uses data accumulated in Shepherdstown, WV only.
    print("AVERAGE WIND SPEED")
    wind_avg = database.query('''
        SELECT
            DATE(forecast_hour) AS forecast_date,
            AVG(wind_speed)
        FROM forecast_hours JOIN forecasts USING (forecast_id)
        WHERE location_id = 1
        GROUP BY DATE(forecast_hour)
        ORDER BY forecast_date
    ''')
    for date_entry in wind_avg:
        print(f"{date_entry[0]}: {date_entry[1]:7.3f} mph")
    print()

    # APPARENT VS REAL
    #
    # This is a comparison of the apparent temperature versus the real observed temperature.
    # It is measured using the averages of the forecasts at every hour.
    # Example: all entries at 11 AM are averaged together to produce one single representation of 11 AM.
    #
    # This query only uses data measured from October 16, 2025 to about 7 days after the query,
    # and uses data accumulated from Shepherdstown, WV only.
    print("APPARENT VS REAL TEMPERATURE")
    apparent_v_real_data = database.query('''
        SELECT
            HOUR(forecast_hour) AS forecast_date,
            AVG(IFNULL(apparent_temperature, real_temperature)) AS apparent_avg,
            AVG(real_temperature) AS real_avg,
            AVG(IFNULL(apparent_temperature, real_temperature) - real_temperature) AS difference
        FROM forecast_hours JOIN forecasts USING (forecast_id)
        WHERE location_id = 1
        GROUP BY HOUR(forecast_hour)
        ORDER BY HOUR(forecast_hour)
    ''')

    current_offset = int(datetime.now(UTC).astimezone().utcoffset().total_seconds() / 3600)
    apparent_v_real_result = []
    for data_entry in apparent_v_real_data:
        apparent_v_real_result.append(((data_entry[0] + current_offset) % 24, *data_entry[1:]))
    apparent_v_real_result.sort(key=lambda x: x[0])

    for data_entry in apparent_v_real_result:
        print(f"Hour {(data_entry[0] + 1):2d} ({data_entry[0]:2d}:00): {data_entry[1]:7.3f} F - {data_entry[2]:7.3f} F = {data_entry[3]:7.3f} F")

if (__name__ == "__main__"):
    projectQuery()