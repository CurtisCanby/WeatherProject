from itertools import cycle

from PySide6.QtCore import (
    Qt,
    Signal,
    Slot,
    QByteArray,
    QTimer,
    QPropertyAnimation
)
from PySide6.QtWidgets import (
    QWidget, 
    QMainWindow,
    QStackedWidget, 
    QLabel,
    QPushButton, 
    QDoubleSpinBox, 
    QListWidget, 
    QListWidgetItem,
    QMessageBox,
    QGraphicsOpacityEffect
)
from PySide6.QtGui import QPalette

from location import Location, LocationCollection
from api import DatabaseInterface

from widgets.units import T, ForecastUnits, ForecastMode, ComparisonTiming, DisplayMode
from widgets.forecastWidget import (
    CurrentForecastDBI,
    ForecastHiLoDBI,
    ForecastSummaryDBI,
    ForecastHoursDBI,
    ComparisonDBI,
    ForecastWidget
)

class Cycler():
    def __init__(self, listlike: list[T]):
        self.cycle = cycle(listlike)
        self.current = None

    def __next__(self) -> T:
        self.current = next(self.cycle)
        return self.current

    def currentValue(self): return self.current

class Controller(QWidget):
    queryDatabase = Signal(DatabaseInterface)
    checkInsertDatabase = Signal(DatabaseInterface)
    generateDatabase = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)

        self.locations = Cycler([])
        self.forecastMode = Cycler(ForecastMode)
        self.displayModes = Cycler(DisplayMode)
        self.comparisonModes = Cycler(ComparisonTiming)

        self.forecast_current_dbi = CurrentForecastDBI()
        self.forecast_hi_lo_dbi = ForecastHiLoDBI()
        self.forecast_summary_dbi = ForecastSummaryDBI()
        self.forecast_hours_dbi = ForecastHoursDBI()
        self.comparison_dbi = ComparisonDBI()

        self.forecast_messages = dict()

        self.status_timer = QTimer(self)
        self.status_timer.setInterval(10000)
        self.status_timer.timeout.connect(self.changeStatusMessage)


    def getWidgetChild(self, child_type: type[T], name: str) -> T:
        return self.mainWindow.findChild(child_type, name=name, options=Qt.FindChildOption.FindChildrenRecursively)

    def setMainWindow(self, window: QMainWindow):
        if hasattr(self, "mainWindow"): return

        self.mainWindow = window
        self.stackedWidget = self.getWidgetChild(QStackedWidget, "pages")

        self.forecast_icon = self.getWidgetChild(QLabel, "forecast_current_icon_label")
        self.forecast_temp = self.getWidgetChild(QLabel, "forecast_current_temp_label")
        self.forecast_feels = self.getWidgetChild(QLabel, "forecast_feels_like_label")
        self.forecast_hi_lo = self.getWidgetChild(QLabel, "forecast_hi_lo_summary")
        self.forecast_summary = self.getWidgetChild(QLabel, "forecast_current_summary")

        self.forecast_widget = self.getWidgetChild(ForecastWidget, "forecast_widget")
        self.forecast_widget.changeView(DisplayMode.FORECAST)
        self.comparison_widget = self.getWidgetChild(ForecastWidget, "comparison_widget")
        self.comparison_widget.changeView(DisplayMode.COMPARISON)
        
        self.locationButton = self.getWidgetChild(QPushButton, "location_button")
        self.categoryButton = self.getWidgetChild(QPushButton, "weather_cat_button")
        self.comparisonViewButton = self.getWidgetChild(QPushButton, "comparison_mode_button")
        self.viewButton = self.getWidgetChild(QPushButton, "view_button")
        
        self.locationList = self.getWidgetChild(QListWidget, "location_list")
        self.latitudeEditor = self.getWidgetChild(QDoubleSpinBox, "latitude_editor")
        self.longitudeEditor = self.getWidgetChild(QDoubleSpinBox, "longitude_editor")
        self.locationChangeButton = self.getWidgetChild(QPushButton, "location_change_button")

        self.status_widget = QLabel(margin=10)
        opacity_effect = QGraphicsOpacityEffect(self.status_widget)
        self.status_widget.setGraphicsEffect(opacity_effect)
        self.opacity_anim = QPropertyAnimation(opacity_effect, QByteArray("opacity"))
        self.opacity_anim.setDuration(750)
        self.opacity_anim.setStartValue(1.0)
        self.opacity_anim.setEndValue(0.0)
        self.opacity_anim.finished.connect(self.statusAnimationFinished)
        window.statusBar().addWidget(self.status_widget, stretch=1)

        self.updateLocationList()
        self.refreshRequested()

        self.blockSignals(True)
        self.locationChanged()
        self.categoryChanged()
        self.viewChanged()
        self.comparisonChanged()
        self.blockSignals(False)

        self.queryAll()
        self.stackedWidget.setCurrentIndex(0)

    def updateLocationList(self):
        locations = LocationCollection()
        self.queryDatabase.emit(locations)
        self.locations = Cycler(locations)

        self.locationList.clear()
        for location in locations:
            new_item = QListWidgetItem(str(location))
            new_item.setData(260, location.latitude)
            new_item.setData(261, location.longitude)
            self.locationList.addItem(new_item)
        self.locationList.item(0).setSelected(True)
        self.locationSelected(0)

    def queryAll(self):
        self.queryDatabase.emit(self.forecast_current_dbi)
        self.queryDatabase.emit(self.forecast_hi_lo_dbi)
        self.queryDatabase.emit(self.forecast_summary_dbi)
        self.queryDatabase.emit(self.forecast_hours_dbi)
        self.queryDatabase.emit(self.comparison_dbi)
        
        self.refreshForecast()
        self.refreshComparison()
        self.resetStatusBar()

    def refreshForecast(self):
        units = ForecastUnits.UnitType
        if self.locations.currentValue() is None or self.signalsBlocked(): return

        self.forecast_icon.setPixmap(self.forecast_current_dbi.pixmap)
        self.forecast_temp.setText(ForecastUnits.withUnit(self.forecast_current_dbi.real_temp, units.TEMPERATURE))
        self.forecast_feels.setText(f"Feels like {ForecastUnits.withUnit(self.forecast_current_dbi.feels_temp, units.TEMPERATURE)}")
        self.forecast_hi_lo.setText(self.forecast_hi_lo_dbi.message)
        self.forecast_summary.setText(self.forecast_summary_dbi.message)

        self.forecast_widget.setResponse(self.forecast_hours_dbi.response)
        self.forecast_widget.refresh()

    def refreshComparison(self):
        if self.locations.currentValue() is None or self.signalsBlocked(): return

        self.comparison_dbi.setView(self.comparisonModes.currentValue())
        self.comparison_widget.setResponse(self.comparison_dbi.response)
        self.comparison_widget.refresh()

    @Slot()
    def categoryChanged(self):
        next_enum = next(self.forecastMode)
        self.categoryButton.setText(next_enum.value)
        self.forecast_widget.changeDisplayMode(next_enum)
        self.comparison_widget.changeDisplayMode(next_enum)
        self.refreshForecast()
        self.refreshComparison()

    @Slot()
    def locationChanged(self):
        next_location = next(self.locations)
        LocationCollection.current = next_location
        self.locationButton.setText(f"{LocationCollection.current.locationName}, {LocationCollection.current.locationTerritory}")
        self.queryAll()

    @Slot()
    def viewChanged(self):
        next_view = next(self.displayModes)
        self.viewButton.setText(next_view.value)
        self.comparisonViewButton.setVisible(next_view.value == "Comparison")
        self.stackedWidget.setCurrentIndex(int(next_view.value == "Comparison"))

    @Slot()
    def comparisonChanged(self):
        next_comparison = next(self.comparisonModes)
        self.comparisonViewButton.setText(next_comparison.value)
        self.comparison_dbi.setView(next_comparison)
        self.queryDatabase.emit(self.comparison_dbi)
        self.refreshComparison()

    @Slot()
    def refreshRequested(self):
        self.generateDatabase.emit()

    @Slot(bool)
    def settingsRequested(self, on: bool):
        self.stackedWidget.setCurrentIndex(2 if on else int(self.displayModes.currentValue() == DisplayMode.COMPARISON))
        self.locationButton.setVisible(not on)
        self.categoryButton.setVisible(not on)
        self.viewButton.setVisible(not on)
        self.comparisonViewButton.setVisible(not on and self.displayModes.currentValue() == DisplayMode.COMPARISON)

    @Slot(bool)
    def metricChanged(self, on: bool):
        ForecastUnits.using_metric = on
        self.queryDatabase.emit(self.forecast_hi_lo_dbi)
        self.refreshForecast()
        self.refreshComparison()

    @Slot(int)
    def locationSelected(self, row: int):
        item = self.locationList.item(row)
        self.latitudeEditor.setValue(item.data(260))
        self.longitudeEditor.setValue(item.data(261))
        self.locationChangeButton.setEnabled(False)

    @Slot()
    def locationValueChanged(self):
        self.locationList.clearSelection()
        self.locationChangeButton.setEnabled(True)

        for i in range(self.locationList.count()):
            item = self.locationList.item(i)
            if item.data(260) == self.latitudeEditor.value() and item.data(261) == self.longitudeEditor.value():
                item.setSelected(True)
                self.locationChangeButton.setEnabled(False)
                return        

    @Slot()
    def locationButtonClicked(self):
        new_location = Location.generate(self.latitudeEditor.value(), self.longitudeEditor.value())
        if new_location is None:
            QMessageBox.information(
                None,
                "Location Invalid",
                "The specified location could not be requested.\nPlease try another location in the US."
            )
            return
        
        if QMessageBox.question(
                None,
                "Add Location",
                f"You are about to add {new_location} to the database.\nAre you sure? This cannot be undone.",
                buttons=QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
                defaultButton=QMessageBox.StandardButton.Cancel
            ) != QMessageBox.StandardButton.Ok: return

        self.checkInsertDatabase.emit(new_location)
        self.updateLocationList()
    
    @Slot(Location, list)
    def setForecastMessages(self, location: Location, messages: list[str]):
        self.forecast_messages[location.id] = messages
        self.refreshForecast()
        self.refreshComparison()
        self.resetStatusBar()

    def resetStatusBar(self):
        if self.locations.currentValue() is None: return
        self.current_messages = Cycler(self.forecast_messages[self.locations.currentValue().id])
        self.status_timer.start()
        self.changeStatusMessage()

    @Slot()
    def changeStatusMessage(self):
        self.opacity_anim.start()
        self.status_change_needed = True

    @Slot()
    def statusAnimationFinished(self):            
        if self.opacity_anim.direction() == QPropertyAnimation.Direction.Forward:
            self.opacity_anim.setDirection(QPropertyAnimation.Direction.Backward)

            next_message = next(self.current_messages)
            self.status_timer.setInterval(20000 if "!" in next_message else 10000)
            p = self.status_widget.palette()
            p.setColor(QPalette.ColorRole.WindowText, "tomato" if "in effect" in next_message else self.palette().color(QPalette.ColorRole.WindowText))
            self.status_widget.setPalette(p)
            self.status_widget.setText(next_message)
            self.opacity_anim.start()
        else:
            self.opacity_anim.setDirection(QPropertyAnimation.Direction.Forward)
            if self.status_change_needed: self.changeStatusMessage()
        
        self.status_change_needed = False