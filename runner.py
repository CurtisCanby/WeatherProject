import sys
from datetime import datetime

from location import Location, LocationCollection
from api import DatabaseAPI, DatabaseInterface
from command import generateForecastData

from widgets.controller import Controller
from widgets.forecastWidget import ForecastWidget

from PySide6.QtCore import Qt, QObject, QThread, QTimer, Signal, Slot
from PySide6.QtWidgets import QApplication, QMainWindow, QTextEdit, QStatusBar, QLabel
from PySide6.QtGui import QIcon
from PySide6.QtUiTools import QUiLoader

class DatabaseHandler(QObject):
    forecastDataResponse = Signal(Location, list)
    queryResponded = Signal(DatabaseInterface, list)

    def __init__(self, database: DatabaseAPI):
        super().__init__()
        self.database = database

        self.label_timer = QTimer(self)
        self.label_timer.timeout.connect(self.updateTimerLabel)
        self.label_timer.start(100)

        self.generate_timer = QTimer(self)
        self.generate_timer.timeout.connect(self.generateForecast)
        self.generate_timer.start(300000)

    def timers(self):
        return (self.label_timer, self.generate_timer)

    def setStatusBar(self, status: QStatusBar):
        self.status = status
        self.timer_label = QLabel("00:00", alignment=Qt.AlignmentFlag.AlignRight, margin=10)
        status.addPermanentWidget(self.timer_label)
    
    def updateTimerLabel(self):
        self.timer_label.setText(datetime.now().strftime("%B %d, %Y %I:%M:%S%p").capitalize())
    
    @Slot()
    def generateForecast(self):
        self.timer_label.setText("Running...")

        locations = LocationCollection()
        self.database.query(locations)

        for location in locations:
            self.forecastDataResponse.emit(location, generateForecastData(self.database, location))

    @Slot()
    def quit(self):
        for timer in self.timers(): timer.stop()
        QThread.currentThread().quit()

class WeatherApplication(QApplication):
    def __init__(self, argv: list[str]):
        super().__init__(argv)

        self.database = DatabaseAPI()
        self.database_handler = DatabaseHandler(self.database)

        ui_loader = QUiLoader(self)
        ui_loader.registerCustomWidget(Controller)
        ui_loader.registerCustomWidget(ForecastWidget)
        window: QMainWindow = ui_loader.load("widgets/weather-window.ui")

        window.setWindowIcon(QIcon("widgets/icons/cloud.svg"))
        self.database_handler.setStatusBar(window.statusBar())

        self.controller = window.findChild(Controller, name="controller", options=Qt.FindChildOption.FindChildrenRecursively)
        self.controller.generateDatabase.connect(self.database_handler.generateForecast)
        self.controller.queryDatabase.connect(self.database.query)
        self.controller.checkInsertDatabase.connect(self.database.checkInsert)
        self.database_handler.forecastDataResponse.connect(self.controller.setForecastMessages)
        self.controller.setMainWindow(window)

        with open("widgets/sql_list.html") as md_file:
            queries_label = window.findChild(QTextEdit, name="query_view", options=Qt.FindChildOption.FindChildrenRecursively)
            queries_label.setHtml(md_file.read())

        thread = QThread(self)
        thread.setObjectName("DatabaseThread")
        QObject.moveToThread(self.database_handler, thread)
        for timer in self.database_handler.timers(): QObject.moveToThread(timer, thread)
        thread.start()

        window.showMaximized()
        window.destroyed.connect(self.database_handler.quit)
        thread.finished.connect(self.quit)   

if __name__ == "__main__":
    sys.exit(WeatherApplication(sys.argv).exec())