DROP DATABASE IF EXISTS weather;
CREATE DATABASE weather;

USE weather;

CREATE TABLE `locations` (
  `location_id` int unsigned NOT NULL AUTO_INCREMENT,
  `location_lat` decimal(10,4) NOT NULL,
  `location_lon` decimal(10,4) NOT NULL,
  `location_name` varchar(255) DEFAULT NULL,
  `location_territory` varchar(255) DEFAULT NULL,
  `nws_wfo` varchar(3) NOT NULL,
  `nws_grid_x` int NOT NULL,
  `nws_grid_y` int NOT NULL,
  PRIMARY KEY (`location_id`),
  UNIQUE KEY `location_id_UNIQUE` (`location_id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `forecasts` (
  `forecast_id` int unsigned NOT NULL AUTO_INCREMENT,
  `location_id` int unsigned NOT NULL,
  `forecast_generate_date` datetime NOT NULL,
  PRIMARY KEY (`forecast_id`),
  UNIQUE KEY `forecast_id_UNIQUE` (`forecast_id`),
  KEY `forecast_location_fk_idx` (`location_id`),
  CONSTRAINT `forecast_location_fk` FOREIGN KEY (`location_id`) REFERENCES `locations` (`location_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `forecast_hours` (
  `forecast_hour` datetime NOT NULL,
  `forecast_id` int unsigned NOT NULL,
  `real_temperature` int DEFAULT NULL,
  `apparent_temperature` int DEFAULT NULL,
  `minimum_temperature` int DEFAULT NULL,
  `maximum_temperature` int DEFAULT NULL,
  `heat_index` int DEFAULT NULL,
  `wind_chill` int DEFAULT NULL,
  `wind_speed` int DEFAULT NULL,
  `wind_dir` varchar(3) DEFAULT NULL,
  `dewpoint` int DEFAULT NULL,
  `rel_humidity_pct` int DEFAULT NULL,
  `sky_coverage_pct` int DEFAULT NULL,
  `visibility_distance` decimal(5,2) DEFAULT NULL,
  `precip_pct` int DEFAULT NULL,
  `precip_quant` int DEFAULT NULL,
  `snow_quant` decimal(5,2) DEFAULT NULL,
  `ice_quant` decimal(5,2) DEFAULT NULL,
  PRIMARY KEY (`forecast_hour`,`forecast_id`),
  KEY `forecast_generator_fk_idx` (`forecast_id`),
  CONSTRAINT `forecast_generator_fk` FOREIGN KEY (`forecast_id`) REFERENCES `forecasts` (`forecast_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `forecast_attributes` (
  `forecast_id` int unsigned NOT NULL,
  `attribute_number` int unsigned NOT NULL,
  `attribute_weather` varchar(32) DEFAULT NULL,
  `attribute_coverage` varchar(32) DEFAULT NULL,
  `attribute_intensity` varchar(32) DEFAULT NULL,
  `attribute_start_time` datetime NOT NULL,
  `attribute_end_time` datetime NOT NULL,
  PRIMARY KEY (`forecast_id`,`attribute_number`),
  CONSTRAINT `forecasts_attributes_fk` FOREIGN KEY (`forecast_id`) REFERENCES `forecasts` (`forecast_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `hazard_significances` (
  `hazard_sig_id` int unsigned NOT NULL AUTO_INCREMENT,
  `hazard_sig_code` char(1) NOT NULL,
  `hazard_sig_desc` varchar(16) NOT NULL,
  PRIMARY KEY (`hazard_sig_id`),
  UNIQUE KEY `hazard_sig_code_UNIQUE` (`hazard_sig_code`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `hazards` (
  `hazard_id` int unsigned NOT NULL AUTO_INCREMENT,
  `hazard_code` varchar(2) NOT NULL,
  `hazard_type` varchar(32) NOT NULL,
  `hazard_desc` varchar(64) NOT NULL,
  PRIMARY KEY (`hazard_id`),
  UNIQUE KEY `hazard_code_UNIQUE` (`hazard_code`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `hazard_occurrences` (
  `hazard_occurrence_id` int unsigned NOT NULL,
  `hazard_id` int unsigned NOT NULL,
  `hazard_sig_id` int unsigned NOT NULL,
  `event_number` int DEFAULT NULL,
  `detection_forecast_id` int unsigned NOT NULL,
  `hazard_start_time` datetime NOT NULL,
  `hazard_end_time` datetime NOT NULL,
  PRIMARY KEY (`hazard_occurrence_id`),
  KEY `hazards_fk_idx` (`hazard_id`),
  KEY `significances_fk_idx` (`hazard_sig_id`),
  KEY `forecasts_fk_idx` (`detection_forecast_id`),
  CONSTRAINT `forecasts_fk` FOREIGN KEY (`detection_forecast_id`) REFERENCES `forecasts` (`forecast_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `hazards_fk` FOREIGN KEY (`hazard_id`) REFERENCES `hazards` (`hazard_id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `significances_fk` FOREIGN KEY (`hazard_sig_id`) REFERENCES `hazard_significances` (`hazard_sig_id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO `locations` VALUES
  (1, 39.4430, -77.804, "Shepherdstown",  "WV", "LWX",  67, 92),
  (2, 43.6150, -83.857, "Essexville",     "MI", "DTX",  34, 91),
  (3, 36.8563, -76.008, "Virginia Beach", "VA", "AKQ", 100, 53);

INSERT INTO `hazards` VALUES
  ( 1, "AF", "Other",             "Ashfall (land)"                   ),
  ( 2, "AS", "Other",             "Air Stagnation"                   ),
  ( 3, "BS", "Winter",            "Blowing Snow"                     ),
  ( 4, "BW", "Marine & Coastal",  "Brisk Wind"                       ),
  ( 5, "BZ", "Winter",            "Blizzard"                         ),
  ( 6, "CF", "Marine & Coastal",  "Coastal Flood"                    ),
  ( 7, "DF", "Hydrologic",        "Debris Flow"                      ),
  ( 8, "DS", "Non-Precipitation", "Dust Storm"                       ),
  ( 9, "DU", "Non-Precipitation", "Blowing Dust"                     ),
  (10, "EC", "Non-Precipitation", "Extreme Cold"                     ),
  (11, "EH", "Non-Precipitation", "Excessive Heat"                   ),
  (12, "EW", "Tropical",          "Extreme Wind"                     ),
  (13, "FA", "Hydrologic",        "Areal Flood"                      ),
  (14, "FF", "Hydrologic",        "Flash Flood"                      ),
  (15, "FG", "Non-Precipitation", "Dense Fog (land)"                 ),
  (16, "FL", "Hydrologic",        "Flood"                            ),
  (17, "FR", "Non-Precipitation", "Frost"                            ),
  (18, "FW", "Other",             "Fire Weather"                     ),
  (19, "FZ", "Non-Precipitation", "Freeze"                           ),
  (20, "GL", "Marine & Coastal",  "Gale"                             ),
  (21, "HF", "Marine & Coastal",  "Hurricane Force Wind"             ),
  (22, "HI", "Tropical",          "Hurricane Wind"                   ),
  (23, "HS", "Winter",            "Heavy Snow"                       ),
  (24, "HT", "Non-Precipitation", "Heat"                             ),
  (25, "HU", "Tropical",          "Hurricane"                        ),
  (26, "HW", "Non-Precipitation", "High Wind"                        ),
  (27, "HY", "Hydrologic",        "Hydrologic"                       ),
  (28, "HZ", "Non-Precipitation", "Hard Freeze"                      ),
  (29, "IP", "Winter",            "Sleet"                            ),
  (30, "IS", "Winter",            "Ice Storm"                        ),
  (31, "LB", "Winter",            "Lake Effect Snow and Blowing Snow"),
  (32, "LE", "Winter",            "Lake Effect Snow"                 ),
  (33, "LO", "Marine & Coastal",  "Low Water"                        ),
  (34, "LS", "Marine & Coastal",  "Lakeshore Flood"                  ),
  (35, "LW", "Non-Precipitation", "Lake Wind"                        ),
  (36, "MA", "Marine & Coastal",  "Marine"                           ),
  (37, "MF", "Marine & Coastal",  "Dense Fog (marine)"               ),
  (38, "MH", "Marine & Coastal",  "Ashfall (marine)"                 ),
  (39, "MS", "Marine & Coastal",  "Dense Smoke (marine)"             ),
  (40, "RB", "Marine & Coastal",  "Small Craft for Rough Bar"        ),
  (41, "SB", "Winter",            "Snow and Blowing Snow"            ),
  (42, "SC", "Marine & Coastal",  "Small Craft"                      ),
  (43, "SE", "Marine & Coastal",  "Hazardous Seas"                   ),
  (44, "SI", "Marine & Coastal",  "Small Craft for Winds"            ),
  (45, "SM", "Non-Precipitation", "Dense Smoke (land)"               ),
  (46, "SN", "Winter",            "Snow"                             ),
  (47, "SR", "Marine & Coastal",  "Storm"                            ),
  (48, "SU", "Marine & Coastal",  "High Surf"                        ),
  (49, "SV", "Severe Storms",     "Severe Thunderstorm"              ),
  (50, "SW", "Marine & Coastal",  "Small Craft for Hazardous Seas"   ),
  (51, "TI", "Tropical",          "Tropical Storm Wind"              ),
  (52, "TO", "Severe Storms",     "Tornado"                          ),
  (53, "TR", "Tropical",          "Tropical Storm"                   ),
  (54, "TS", "Marine & Coastal",  "Tsunami"                          ),
  (55, "TY", "Tropical",          "Typhoon"                          ),
  (56, "UP", "Marine & Coastal",  "Heavy Freezing Spray"             ),
  (57, "WC", "Winter",            "Wind Chill"                       ),
  (58, "WI", "Non-Precipitation", "Wind"                             ),
  (59, "WS", "Winter",            "Winter Storm"                     ),
  (60, "WW", "Winter",            "Winter Weather"                   ),
  (61, "ZF", "Non-Precipitation", "Freezing Fog"                     ),
  (62, "ZR", "Winter",            "Freezing Rain"                    ),
  (63, "ZY", "Marine & Coastal",  "Freezing Spray"                   );

INSERT INTO `hazard_significances` VALUES
  (1, "A", "Watch"    ),
  (2, "F", "Forecast" ),
  (3, "N", "Synopsis" ),
  (4, "O", "Outlook"  ),
  (5, "S", "Statement"),
  (6, "W", "Warning"  ),
  (7, "Y", "Advisory" );