# weather-database

CIS 388 Project files.

## Installation

Install these packages before running using this command:

` python -m pip install pyside6 requests mysql-connector-python `

## Prerequisite

You will have to set up a MySQL server for this to work. It must be accessible with the username ***cis388*** and password ***shepherd***.

Once you have a MySQL database server set up, run the `weather-create.sql` script in it (do this through MySQL Workbench). The program should now function properly.

## Running the Program

Run the program using this command (make sure your execution path is the directory containing the runner.py file):

` python runner.py `