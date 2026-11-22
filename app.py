import sys
import random
import math
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QGraphicsView, QGraphicsScene, QGraphicsEllipseItem, 
    QGraphicsRectItem, QGraphicsItemGroup, QLabel, QSlider, QFrame, 
    QTabWidget, QComboBox, QButtonGroup, QAbstractButton
)
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPen, QLinearGradient, QPainter, QPolygonF

# --- Helper Functions ---
def lerp(a, b, t): return a + (b - a) * t
def lerp_color(c1, c2, t):
    r = int(lerp(c1.red(), c2.red(), t))
    g = int(lerp(c1.green(), c2.green(), t))
    b = int(lerp(c1.blue(), c2.blue(), t))
    return QColor(r, g, b)

class MeteorologyLab(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Meteorology & Atmospheric Physics Lab")
        self.resize(1000, 700)

        # State Variables
        self.current_weather = "sunny"
        self.time_of_day = 12.0
        self.wind_speed = 2
        self.snow_depth = 0.0
        self.coriolis_omega = 0.05
        
        # UI Setup
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Global Stylesheet
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; }
            QTabWidget::pane { border: none; background: #1e1e1e; }
            QTabBar::tab { background: #2b2b2b; color: #aaa; padding: 10px 20px; border: none; font-size: 14px; font-weight: bold; }
            QTabBar::tab:selected { background: #007acc; color: white; }
            QWidget#Sidebar { background-color: #2b2b2b; }
            QPushButton { background-color: #3c3c3c; color: white; border: 1px solid #555; border-radius: 5px; font-size: 13px; padding: 8px; }
            QPushButton:hover { background-color: #4c4c4c; }
            QPushButton:checked { background-color: #007acc; border: 1px solid #005c99; }
            QSlider::groove:horizontal { border: 1px solid #555; height: 5px; background: #1c1c1c; border-radius: 2px; }
            QSlider::handle:horizontal { background: white; width: 12px; margin: -4px 0; border-radius: 6px; }
            QComboBox { background-color: #3c3c3c; color: white; border: 1px solid #555; border-radius: 5px; padding: 5px; }
            QLabel { color: white; }
        """)

        # --- Main Tab Widget ---
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # --- Scenes ---
        self.side_scene = QGraphicsScene()
        self.top_scene = QGraphicsScene()
        self.lab_scene = QGraphicsScene()

        # Initialize Tabs
        self.setup_tab1_weather()
        self.setup_tab2_dynamics()
        self.setup_tab3_lab()

        # Timers
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_scene)
        self.update_timer.start(30)

        self.lightning_timer = QTimer(self)
        self.lightning_timer.timeout.connect(self.trigger_lightning)

        # Init Data
        self.set_weather("sunny")

    # ==========================================
    # TAB 1: LIVE WEATHER VISUALIZER (Side View)
    # ==========================================
    def setup_tab1_weather(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Sidebar
        sidebar = QWidget(objectName="Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(15, 15, 15, 15)
        side_layout.setSpacing(10)
        
        side_layout.addWidget(QLabel("Weather Pattern"))
        self.weather_buttons = QButtonGroup(self)
        self.weather_buttons.setExclusive(True)
        for weather in ["sunny", "cloudy", "rainy", "stormy", "snowy", "foggy"]:
            btn = QPushButton(weather.capitalize())
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, w=weather: self.set_weather(w))
            self.weather_buttons.addButton(btn)
            side_layout.addWidget(btn)
        self.weather_buttons.buttons()[0].setChecked(True)

        side_layout.addSpacing(10)
        side_layout.addWidget(QLabel("Time of Day"))
        self.time_slider = QSlider(Qt.Horizontal)
        self.time_slider.setRange(0, 240)
        self.time_slider.setValue(120)
        self.time_slider.valueChanged.connect(self.update_time_of_day)
        side_layout.addWidget(self.time_slider)
        self.time_value_label = QLabel("12:00 PM", alignment=Qt.AlignCenter)
        side_layout.addWidget(self.time_value_label)
        
        side_layout.addSpacing(10)
        side_layout.addWidget(QLabel("Wind Speed"))
        self.wind_slider = QSlider(Qt.Horizontal)
        self.wind_slider.setRange(-10, 10)
        self.wind_slider.setValue(2)
        self.wind_slider.valueChanged.connect(self.update_wind)
        side_layout.addWidget(self.wind_slider)
        self.wind_value_label = QLabel("2 mph E", alignment=Qt.AlignCenter)
        side_layout.addWidget(self.wind_value_label)
        
        side_layout.addStretch()
        layout.addWidget(sidebar)

        # Graphics View
        self.view_side = QGraphicsView(self.side_scene)
        self.view_side.setRenderHint(QPainter.Antialiasing)
        self.view_side.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view_side.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.view_side)

        # Scene Elements
        self.sky_rect = QGraphicsRectItem(); self.side_scene.addItem(self.sky_rect)
        self.ground_rect = QGraphicsRectItem(); self.side_scene.addItem(self.ground_rect)
        self.landscape_group = QGraphicsItemGroup(); self.side_scene.addItem(self.landscape_group)
        self.snow_accumulation = QGraphicsRectItem(0, 0, 0, 0)
        self.snow_accumulation.setBrush(QBrush(QColor(255, 255, 255, 240)))
        self.side_scene.addItem(self.snow_accumulation)
        self.roof_snow = QGraphicsPolygonItem()
        self.roof_snow.setBrush(QBrush(QColor(255, 255, 255, 240)))
        self.side_scene.addItem(self.roof_snow)
        self.sun = QGraphicsEllipseItem(-40, -40, 80, 80)
        self.sun.setBrush(QBrush(QColor(255, 220, 0, 255))); self.side_scene.addItem(self.sun)
        self.moon = QGraphicsEllipseItem(-30, -30, 60, 60)
        self.moon.setBrush(QBrush(QColor(230, 230, 240, 255))); self.side_scene.addItem(self.moon)
        self.side_clouds, self.side_rain, self.side_snow, self.stars = [], [], [], []
        self.lightning_bolt = None
        self.fog_overlay = QGraphicsRectItem()
        self.fog_overlay.setBrush(QBrush(QColor(200, 200, 200, 120)))
        self.fog_overlay.hide(); self.side_scene.addItem(self.fog_overlay)

        self.tabs.addTab(tab, "Live Weather")

    # ==========================================
    # TAB 2: WEATHER DYNAMICS (Top-Down + Coriolis)
    # ==========================================
    def setup_tab2_dynamics(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Sidebar
        sidebar = QWidget(objectName="Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(15, 15, 15, 15)
        side_layout.setSpacing(10)
        
        side_layout.addWidget(QLabel("Pressure System"))
        self.pressure_buttons = QButtonGroup(self)
        self.pressure_buttons.setExclusive(True)
        btn_low = QPushButton("Low Pressure (Cyclone)")
        btn_low.setCheckable(True)
        btn_low.clicked.connect(lambda: self.set_pressure_system("low"))
        self.pressure_buttons.addButton(btn_low)
        side_layout.addWidget(btn_low)
        
        btn_high = QPushButton("High Pressure (Anticyclone)")
        btn_high.setCheckable(True)
        btn_high.clicked.connect(lambda: self.set_pressure_system("high"))
        self.pressure_buttons.addButton(btn_high)
        side_layout.addWidget(btn_high)
        btn_low.setChecked(True)
        self.pressure_system = "low"

        side_layout.addSpacing(10)
        side_layout.addWidget(QLabel("Coriolis Strength (Latitude)"))
        self.coriolis_slider = QSlider(Qt.Horizontal)
        self.coriolis_slider.setRange(0, 20)
        self.coriolis_slider.setValue(10)
        self.coriolis_slider.valueChanged.connect(self.update_coriolis)
        side_layout.addWidget(self.coriolis_slider)
        self.coriolis_label = QLabel("ω = 0.10 rad/s", alignment=Qt.AlignCenter)
        side_layout.addWidget(self.coriolis_label)
        
        side_layout.addStretch()
        layout.addWidget(sidebar)

        # Graphics View
        self.view_top = QGraphicsView(self.top_scene)
        self.view_top.setRenderHint(QPainter.Antialiasing)
        self.view_top.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view_top.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.view_top)

        # Scene Elements
        self.top_ground = QGraphicsRectItem(); self.top_scene.addItem(self.top_ground)
        self.top_landscape = QGraphicsItemGroup(); self.top_scene.addItem(self.top_landscape)
        self.top_clouds, self.top_splashes = [], []
        
        self.pressure_center = QGraphicsEllipseItem(-15, -15, 30, 30)
        self.pressure_center.setZValue(10)
        self.top_scene.addItem(self.pressure_center)
        
        self.top_label = QLabel("L", self.view_top)
        self.top_label.setStyleSheet("color: white; font-size: 20px; font-weight: bold; background: transparent;")

        self.tabs.addTab(tab, "Weather Dynamics")

    # ==========================================
    # TAB 3: ATMOSPHERIC PHYSICS LAB
    # ==========================================
    def setup_tab3_lab(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Sidebar
        sidebar = QWidget(objectName="Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(15, 15, 15, 15)
        side_layout.setSpacing(10)
        
        side_layout.addWidget(QLabel("Select Simulation"))
        self.lab_combo = QComboBox()
        self.lab_combo.addItems(["Ideal Gas Law (PV=nRT)", "Greenhouse Effect", "Atmospheric Convection"])
        self.lab_combo.currentIndexChanged.connect(self.setup_lab_sim)
        side_layout.addWidget(self.lab_combo)
        
        side_layout.addSpacing(10)
        self.lab_slider_label = QLabel("Temperature (K)")
        side_layout.addWidget(self.lab_slider_label)
        self.lab_slider = QSlider(Qt.Horizontal)
        self.lab_slider.setRange(50, 400)
        self.lab_slider.setValue(300)
        self.lab_slider.valueChanged.connect(self.update_lab_slider)
        side_layout.addWidget(self.lab_slider)
        self.lab_value_label = QLabel("300 K", alignment=Qt.AlignCenter)
        side_layout.addWidget(self.lab_value_label)
        
        side_layout.addStretch()
        layout.addWidget(sidebar)

        # Graphics View
        self.view_lab = QGraphicsView(self.lab_scene)
        self.view_lab.setRenderHint(QPainter.Antialiasing)
        self.view_lab.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view_lab.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.view_lab)

        # Lab Elements
        self.gas_container = QGraphicsRectItem(); self.lab_scene.addItem(self.gas_container)
        self.gas_particles = []
        
        self.gh_ground = QGraphicsRectItem(); self.lab_scene.addItem(self.gh_ground)
        self.gh_atmosphere = QGraphicsRectItem(); self.lab_scene.addItem(self.gh_atmosphere)
        self.gh_sun = QGraphicsEllipseItem(-20, -20, 40, 40)
        self.gh_sun.setBrush(QBrush(QColor(255, 200, 0))); self.lab_scene.addItem(self.gh_sun)
        self.greenhouse_photons = []
        
        self.conv_top_plate = QGraphicsRectItem(); self.lab_scene.addItem(self.conv_top_plate)
        self.conv_bottom_plate = QGraphicsRectItem(); self.lab_scene.addItem(self.conv_bottom_plate)
        self.convection_particles = []

        self.setup_lab_sim()
        self.tabs.addTab(tab, "Physics Lab")

    # ==========================================
    # GLOBAL EVENT HANDLING
    # ==========================================
    def resizeEvent(self, event):
        w, h = self.width(), self.height()
        
        # Side Scene
        self.side_scene.setSceneRect(0, 0, w, h)
        self.sky_rect.setRect(0, 0, w, h)
        ground_y = h * 0.75
        self.ground_rect.setRect(0, ground_y, w, h - ground_y)
        self.fog_overlay.setRect(0, 0, w, h)
        
        # Top Scene
        self.top_scene.setSceneRect(0, 0, w, h)
        self.top_ground.setRect(0, 0, w, h)
        
        # Lab Scene
        self.lab_scene.setSceneRect(0, 0, w, h)
        self.gas_container.setRect(w*0.2, h*0.2, w*0.6, h*0.6)
        self.gh_atmosphere.setRect(0, 0, w, h*0.4)
        self.gh_ground.setRect(0, h*0.8, w, h*0.2)
        self.gh_sun.setPos(w - 100, 50)
        self.conv_top_plate.setRect(0, 0, w, 20)
        self.conv_bottom_plate.setRect(0, h-20, w, 20)
        
        self.build_landscapes()
        self.update_background()
        if event: super().resizeEvent(event)

    # ==========================================
    # TAB 1 LOGIC: LIVE WEATHER
    # ==========================================
    def build_landscapes(self):
        # Clear old
        for item in self.landscape_group.childItems():
            self.landscape_group.removeFromGroup(item); self.side_scene.removeItem(item)
        for item in self.top_landscape.childItems():
            self.top_landscape.removeFromGroup(item); self.top_scene.removeItem(item)

        w, h = self.width(), self.height()
        ground_y = h * 0.75

        # Side View Landscape
        house_base = QGraphicsRectItem(w * 0.7, ground_y - 80, 100, 80)
        house_base.setBrush(QBrush(QColor(150, 100, 80)))
        self.landscape_group.addToGroup(house_base)
        self.window1 = QGraphicsRectItem(w * 0.72, ground_y - 60, 20, 20)
        self.landscape_group.addToGroup(self.window1)
        self.window2 = QGraphicsRectItem(w * 0.78, ground_y - 60, 20, 20)
        self.landscape_group.addToGroup(self.window2)
        roof = QGraphicsPolygonItem(QPolygonF([QPointF(w * 0.7 - 10, ground_y - 80), QPointF(w * 0.7 + 110, ground_y - 80), QPointF(w * 0.7 + 50, ground_y - 130)]))
        roof.setBrush(QBrush(QColor(100, 50, 40)))
        self.landscape_group.addToGroup(roof)
        for x_offset in [0.15, 0.35, 0.55, 0.9]:
            trunk = QGraphicsRectItem(w * x_offset, ground_y - 40, 15, 40)
            trunk.setBrush(QBrush(QColor(80, 50, 30)))
            self.landscape_group.addToGroup(trunk)
            leaves = QGraphicsEllipseItem(w * x_offset - 20, ground_y - 90, 55, 55)
            leaves.setBrush(QBrush(QColor(40, 110, 50)))
            self.landscape_group.addToGroup(leaves)

        # Top-Down Landscape
        pond = QGraphicsEllipseItem(w * 0.2, h * 0.3, 150, 100)
        pond.setBrush(QBrush(QColor(50, 100, 150)))
        self.top_landscape.addToGroup(pond)
        house_top = QGraphicsRectItem(w * 0.6, h * 0.5, 120, 100)
        house_top.setBrush(QBrush(QColor(130, 130, 130)))
        self.top_landscape.addToGroup(house_top)
        for _ in range(15):
            tx, ty = random.randint(0, w), random.randint(0, h)
            if (w * 0.55 < tx < w * 0.75 and h * 0.45 < ty < h * 0.65) or (w * 0.15 < tx < w * 0.4 and h * 0.25 < ty < h * 0.45): continue
            tree = QGraphicsEllipseItem(tx, ty, 30, 30)
            tree.setBrush(QBrush(QColor(30, 90, 40)))
            self.top_landscape.addToGroup(tree)

    def set_weather(self, weather_type):
        self.current_weather = weather_type
        for btn in self.weather_buttons.buttons(): btn.setChecked(btn.text().lower() == weather_type)

        if weather_type != "snowy":
            self.snow_depth = 0.0; self.snow_accumulation.setRect(0,0,0,0); self.roof_snow.setPolygon(QPolygonF())
        if weather_type == "stormy": self.lightning_timer.start(random.randint(2000, 5000))
        else:
            self.lightning_timer.stop()
            if self.lightning_bolt: self.side_scene.removeItem(self.lightning_bolt); self.lightning_bolt = None

        for cloud in self.side_clouds: self.side_scene.removeItem(cloud)
        self.side_clouds.clear()
        cloud_counts = {"sunny": 1, "cloudy": 8, "rainy": 6, "stormy": 10, "snowy": 5, "foggy": 3}
        for _ in range(cloud_counts.get(weather_type, 0)): self.create_side_cloud()

        if weather_type == "foggy": self.fog_overlay.show()
        else: self.fog_overlay.hide()

        self.update_background()

    def update_time_of_day(self, value):
        self.time_of_day = value / 10.0
        h = int(self.time_of_day); m = int((self.time_of_day - h) * 60)
        ampm = "AM" if h < 12 else "PM"; h_12 = h % 12
        if h_12 == 0: h_12 = 12
        self.time_value_label.setText(f"{h_12}:{m:02d} {ampm}")
        self.update_background()

    def update_wind(self, value):
        self.wind_speed = value
        direction = "E" if value > 0 else "W" if value < 0 else ""
        self.wind_value_label.setText(f"{abs(value)} mph {direction}")

    def update_background(self):
        w, h = self.width(), self.height()
        ground_y = h * 0.75
        t = math.sin((self.time_of_day / 24.0) * math.pi)
        is_day = t > 0
        
        night_top, night_bot = QColor(10, 10, 40), QColor(30, 30, 70)
        day_top, day_bot = QColor(135, 206, 235), QColor(200, 230, 255)
        sunset_top, sunset_bot = QColor(255, 100, 50), QColor(255, 180, 100)
        
        if self.time_of_day < 6 or self.time_of_day > 18: c1, c2 = night_top, night_bot
        elif 6 <= self.time_of_day < 8:
            mix = (self.time_of_day - 6) / 2.0
            c1, c2 = lerp_color(night_top, sunset_top, mix), lerp_color(night_bot, sunset_bot, mix)
        elif 8 <= self.time_of_day <= 16: c1, c2 = day_top, day_bot
        elif 16 < self.time_of_day <= 18:
            mix = (self.time_of_day - 16) / 2.0
            c1, c2 = lerp_color(day_top, sunset_top, mix), lerp_color(day_bot, sunset_bot, mix)
        else:
            mix = max(0, (self.time_of_day - 18) / 2.0)
            c1, c2 = lerp_color(sunset_top, night_top, mix), lerp_color(sunset_bot, night_bot, mix)

        if self.current_weather == "stormy": c1, c2 = lerp_color(c1, QColor(50, 50, 50), 0.7), lerp_color(c2, QColor(80, 80, 80), 0.7)
        elif self.current_weather == "foggy": c1, c2 = lerp_color(c1, QColor(200, 200, 200), 0.6), lerp_color(c2, QColor(220, 220, 220), 0.6)

        sky_grad = QLinearGradient(0, 0, 0, h)
        sky_grad.setColorAt(0, c1); sky_grad.setColorAt(1, c2)
        self.sky_rect.setBrush(QBrush(sky_grad)); self.sky_rect.setZValue(-2)

        ground_grad = QLinearGradient(0, ground_y, 0, h)
        g1, g2 = QColor(80, 130, 60), QColor(50, 90, 40)
        if not is_day: g1, g2 = QColor(30, 50, 30), QColor(20, 30, 20)
        if self.current_weather == "snowy": g1, g2 = QColor(255, 255, 255), QColor(200, 200, 210)
        elif self.current_weather in ["rainy", "stormy"]: g1, g2 = QColor(60, 80, 50), QColor(40, 50, 40)
        ground_grad.setColorAt(0, g1); ground_grad.setColorAt(1, g2)
        self.ground_rect.setBrush(QBrush(ground_grad)); self.ground_rect.setZValue(-1)

        window_color = QColor(255, 230, 100, 255) if not is_day else QColor(50, 50, 50, 255)
        self.window1.setBrush(QBrush(window_color)); self.window2.setBrush(QBrush(window_color))

        if not is_day and not self.stars:
            for _ in range(80):
                star = QGraphicsEllipseItem(random.randint(0, w), random.randint(0, int(ground_y)), 2, 2)
                star.setBrush(QBrush(QColor(255, 255, 255, 200))); star.setPen(Qt.NoPen); star.setZValue(-1)
                self.side_scene.addItem(star); self.stars.append(star)
        elif is_day and self.stars:
            for star in self.stars: self.side_scene.removeItem(star)
            self.stars.clear()

        top_grad = QLinearGradient(0, 0, 0, h)
        tg1, tg2 = QColor(70, 120, 60), QColor(100, 140, 80)
        if self.current_weather == "snowy": tg1, tg2 = QColor(220, 230, 240), QColor(255, 255, 255)
        elif self.current_weather in ["rainy", "stormy"]: tg1, tg2 = QColor(50, 70, 50), QColor(80, 100, 80)
        top_grad.setColorAt(0, tg1); top_grad.setColorAt(1, tg2)
        self.top_ground.setBrush(QBrush(top_grad)); self.top_ground.setZValue(-2)

    def create_side_cloud(self):
        cloud_group = QGraphicsItemGroup()
        cloud_color = QColor(255, 255, 255, 220)
        if self.current_weather in ["rainy", "stormy", "cloudy"]: cloud_color = QColor(80, 80, 90, 230)
        elif self.current_weather == "foggy": cloud_color = QColor(180, 180, 180, 150)
        elif not (6 <= self.time_of_day <= 18): cloud_color = QColor(60, 60, 70, 200)
        for _ in range(random.randint(4, 7)):
            e = QGraphicsEllipseItem(random.randint(0, 40), random.randint(0, 20), random.randint(40, 80), random.randint(30, 50))
            e.setBrush(QBrush(cloud_color)); e.setPen(Qt.NoPen)
            cloud_group.addToGroup(e)
        cloud_group.setPos(random.randint(0, self.width()), random.randint(20, int(self.height() * 0.3)))
        cloud_group.setZValue(1); cloud_group.speed = random.uniform(0.2, 0.8)
        self.side_scene.addItem(cloud_group); self.side_clouds.append(cloud_group)

    def trigger_lightning(self):
        if self.tabs.currentIndex() == 0:
            if self.lightning_bolt: self.side_scene.removeItem(self.lightning_bolt)
            path_x = random.randint(100, self.width() - 100)
            path_points = [QPointF(path_x, 0)]
            current_y = 0
            ground_y = self.height() * 0.75
            group = QGraphicsItemGroup()
            while current_y < ground_y:
                current_y += random.randint(20, 50)
                path_x += random.randint(-40, 40)
                path_points.append(QPointF(path_x, current_y))
            for i in range(len(path_points) - 1):
                line = self.side_scene.addLine(path_points[i].x(), path_points[i].y(), path_points[i+1].x(), path_points[i+1].y())
                line.setPen(QPen(QColor(255, 255, 200), 3))
                group.addToGroup(line)
            for i in range(1, len(path_points)-2):
                if random.random() < 0.3:
                    p1 = path_points[i]
                    p2 = QPointF(p1.x() + random.randint(-60, 60), p1.y() + random.randint(20, 60))
                    line = self.side_scene.addLine(p1.x(), p1.y(), p2.x(), p2.y())
                    line.setPen(QPen(QColor(255, 255, 200), 2))
                    group.addToGroup(line)
            self.lightning_bolt = group
            self.lightning_bolt.setZValue(3)
            self.sky_rect.setBrush(QBrush(QColor(255, 255, 255, 240)))
            QTimer.singleShot(100, self.clear_lightning)

    def clear_lightning(self):
        if self.lightning_bolt: self.side_scene.removeItem(self.lightning_bolt); self.lightning_bolt = None
        self.update_background()

    def update_tab1(self):
        w, h = self.width(), self.height()
        is_day = 6 <= self.time_of_day <= 18
        if is_day:
            self.moon.hide()
            if self.current_weather in ["sunny", "cloudy", "foggy"]:
                self.sun.show()
                progress = (self.time_of_day - 6) / 12.0
                self.sun.setPos(lerp(50, w - 50, progress), h * 0.4 - math.sin(progress * math.pi) * (h * 0.35))
            else: self.sun.hide()
        else:
            self.sun.hide(); self.moon.show()
            progress = (self.time_of_day - 18) / 12.0 if self.time_of_day >= 18 else (self.time_of_day + 6) / 12.0
            self.moon.setPos(lerp(50, w - 50, progress), h * 0.4 - math.sin(progress * math.pi) * (h * 0.35))

        if not is_day:
            for star in self.stars:
                opacity = 150 + int(100 * math.sin(sys.time() * 2 + star.x()))
                star.setBrush(QBrush(QColor(255, 255, 255, opacity)))

        for cloud in self.side_clouds:
            cloud.moveBy(cloud.speed + self.wind_speed * 0.5, 0)
            if cloud.x() > w + 150: cloud.setPos(-150, cloud.y())
            elif cloud.x() < -200: cloud.setPos(w + 100, cloud.y())

        if self.current_weather in ["rainy", "stormy"]:
            for _ in range(10 if self.current_weather == "rainy" else 25): self.create_side_rain_drop()
        for drop in self.side_rain[:]:
            drop.moveBy(self.wind_speed * 0.3, drop.speed)
            if drop.y() > h: self.side_scene.removeItem(drop); self.side_rain.remove(drop)

        if self.current_weather == "snowy":
            for _ in range(4): self.create_side_snowflake()
            if self.snow_depth < 40:
                self.snow_depth += 0.02
                self.update_snow_accumulation()
        for flake in self.side_snow[:]:
            flake.moveBy(flake.drift + self.wind_speed * 0.1, flake.speed)
            if flake.y() > h: self.side_scene.removeItem(flake); self.side_snow.remove(flake)

    def create_side_rain_drop(self):
        drop = QGraphicsRectItem(random.randint(0, self.width()), -10, 2, 15)
        drop.setBrush(QBrush(QColor(150, 200, 255, 220))); drop.setPen(Qt.NoPen); drop.setZValue(2)
        drop.speed = random.uniform(10, 18)
        angle = math.atan2(drop.speed, self.wind_speed)
        drop.setRotation(-math.degrees(angle) + 90)
        self.side_scene.addItem(drop); self.side_rain.append(drop)

    def create_side_snowflake(self):
        flake = QGraphicsEllipseItem(random.randint(0, self.width()), -10, random.randint(3, 7), random.randint(3, 7))
        flake.setBrush(QBrush(QColor(255, 255, 255, 240))); flake.setPen(Qt.NoPen); flake.setZValue(2)
        flake.speed = random.uniform(1, 4); flake.drift = random.uniform(-0.5, 0.5)
        self.side_scene.addItem(flake); self.side_snow.append(flake)

    def update_snow_accumulation(self):
        w, h = self.width(), self.height()
        ground_y = h * 0.75
        self.snow_accumulation.setRect(0, ground_y - self.snow_depth, w, self.snow_depth)
        offset = self.snow_depth * 0.5
        self.roof_snow.setPolygon(QPolygonF([QPointF(w * 0.7 - 10, ground_y - 80 - offset), QPointF(w * 0.7 + 110, ground_y - 80 - offset), QPointF(w * 0.7 + 50, ground_y - 130 - offset)]))

    # ==========================================
    # TAB 2 LOGIC: WEATHER DYNAMICS
    # ==========================================
    def set_pressure_system(self, system):
        self.pressure_system = system
        if system == "low":
            self.pressure_center.setBrush(QBrush(QColor(255, 0, 0, 150)))
            self.top_label.setText("L")
            self.top_label.setStyleSheet("color: red; font-size: 20px; font-weight: bold; background: transparent;")
        else:
            self.pressure_center.setBrush(QBrush(QColor(0, 100, 255, 150)))
            self.top_label.setText("H")
            self.top_label.setStyleSheet("color: blue; font-size: 20px; font-weight: bold; background: transparent;")

    def update_coriolis(self, val):
        self.coriolis_omega = val / 100.0
        self.coriolis_label.setText(f"ω = {self.coriolis_omega:.2f} rad/s")

    def update_tab2(self):
        w, h = self.width(), self.height()
        cx, cy = w/2, h/2
        self.pressure_center.setPos(cx, cy)
        self.top_label.move(int(cx) - 10, int(cy) - 15)
        
        # Spawn Clouds
        if len(self.top_clouds) < 30 and random.random() < 0.2:
            c = QGraphicsItemGroup()
            for _ in range(random.randint(2, 4)):
                e = QGraphicsEllipseItem(random.randint(-30, 30), random.randint(-15, 15), random.randint(60, 120), random.randint(40, 80))
                e.setBrush(QBrush(QColor(255, 255, 255, 200))); e.setPen(Qt.NoPen)
                c.addToGroup(e)
            c.setZValue(5)
            
            # Spawn at edge
            angle = random.uniform(0, 2 * math.pi)
            radius = math.hypot(w, h) / 2
            c.setPos(cx + radius * math.cos(angle), cy + radius * math.sin(angle))
            c.vx = 0; c.vy = 0
            self.top_scene.addItem(c); self.top_clouds.append(c)
            
        for c in self.top_clouds[:]:
            # Vector towards/away from center
            dx = cx - c.x()
            dy = cy - c.y()
            dist = math.hypot(dx, dy)
            if dist > 0:
                # Low pressure pulls in, High pressure pushes out
                direction = 1 if self.pressure_system == "low" else -1
                fx = (dx / dist) * direction * 0.2
                fy = (dy / dist) * direction * 0.2
                
                # Apply Coriolis force (perpendicular to velocity)
                # Low pressure + Coriolis = Cyclone (Counter-clockwise in N. Hem)
                ax = 2 * self.coriolis_omega * c.vy
                ay = -2 * self.coriolis_omega * c.vx
                
                c.vx += fx + ax
                c.vy += fy + ay
                
            c.moveBy(c.vx, c.vy)
            
            # Remove if too close to center (absorbed by low) or too far (escaped high)
            if dist < 30 and self.pressure_system == "low":
                self.top_scene.removeItem(c); self.top_clouds.remove(c)
            elif dist > math.hypot(w, h) / 2 + 100:
                self.top_scene.removeItem(c); self.top_clouds.remove(c)

    # ==========================================
    # TAB 3 LOGIC: PHYSICS LAB
    # ==========================================
    def setup_lab_sim(self):
        sim_idx = self.lab_combo.currentIndex()
        # Hide all
        self.gas_container.hide()
        for p in self.gas_particles: p.hide()
        self.gh_ground.hide(); self.gh_atmosphere.hide(); self.gh_sun.hide()
        for p in self.greenhouse_photons: p.hide()
        self.conv_top_plate.hide(); self.conv_bottom_plate.hide()
        for p in self.convection_particles: p.hide()

        if sim_idx == 0: # Gas Law
            self.lab_slider_label.setText("Temperature (K)")
            self.lab_slider.setRange(50, 400); self.lab_slider.setValue(300)
            self.gas_container.show()
            if not self.gas_particles: self.init_gas_law()
            for p in self.gas_particles: p.show()
        elif sim_idx == 1: # Greenhouse
            self.lab_slider_label.setText("CO2 Level (%)")
            self.lab_slider.setRange(0, 100); self.lab_slider.setValue(30)
            self.gh_ground.show(); self.gh_atmosphere.show(); self.gh_sun.show()
            if not self.greenhouse_photons: self.init_greenhouse()
        elif sim_idx == 2: # Convection
            self.lab_slider_label.setText("Bottom Plate Heat")
            self.lab_slider.setRange(0, 100); self.lab_slider.setValue(60)
            self.conv_top_plate.show(); self.conv_bottom_plate.show()
            if not self.convection_particles: self.init_convection()
            for p in self.convection_particles: p.show()

    def update_lab_slider(self, val):
        if self.lab_combo.currentIndex() == 0:
            self.lab_value_label.setText(f"{val} K")
        elif self.lab_combo.currentIndex() == 1:
            self.lab_value_label.setText(f"{val}% CO2")
        elif self.lab_combo.currentIndex() == 2:
            self.lab_value_label.setText(f"{val}° Heat")

    def init_gas_law(self):
        rect = self.gas_container.rect()
        for _ in range(50):
            p = QGraphicsEllipseItem(0, 0, 8, 8)
            p.setBrush(QBrush(QColor(255, 150, 50))); p.setPen(Qt.NoPen)
            p.setPos(random.uniform(rect.left()+10, rect.right()-10), random.uniform(rect.top()+10, rect.bottom()-10))
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            p.vx = speed * math.cos(angle); p.vy = speed * math.sin(angle)
            self.lab_scene.addItem(p); self.gas_particles.append(p)

    def init_greenhouse(self):
        self.gh_ground.setBrush(QBrush(QColor(80, 50, 30)))
        self.gh_atmosphere.setPen(QPen(QColor(100, 200, 255, 100), 2, Qt.DashLine))

    def init_convection(self):
        w, h = self.width(), self.height()
        self.conv_top_plate.setBrush(QBrush(QColor(50, 100, 200)))
        for _ in range(150):
            p = QGraphicsEllipseItem(0, 0, 6, 6)
            p.setPen(Qt.NoPen)
            p.setPos(random.randint(10, w-10), random.randint(30, h-30))
            p.vx = random.uniform(-0.5, 0.5)
            p.vy = random.uniform(-0.5, 0.5)
            p.temp = 50.0
            self.lab_scene.addItem(p); self.convection_particles.append(p)

    def update_tab3(self):
        sim_idx = self.lab_combo.currentIndex()
        if sim_idx == 0: self.update_gas_law()
        elif sim_idx == 1: self.update_greenhouse()
        elif sim_idx == 2: self.update_convection()

    def update_gas_law(self):
        rect = self.gas_container.rect()
        temp_k = self.lab_slider.value()
        target_speed = temp_k / 50.0 
        for p in self.gas_particles:
            curr_speed = math.hypot(p.vx, p.vy)
            if curr_speed > 0:
                p.vx = (p.vx / curr_speed) * target_speed
                p.vy = (p.vy / curr_speed) * target_speed
            p.moveBy(p.vx, p.vy)
            if p.x() <= rect.left() + 4: p.setX(rect.left() + 4); p.vx *= -1
            elif p.x() >= rect.right() - 4: p.setX(rect.right() - 4); p.vx *= -1
            if p.y() <= rect.top() + 4: p.setY(rect.top() + 4); p.vy *= -1
            elif p.y() >= rect.bottom() - 4: p.setY(rect.bottom() - 4); p.vy *= -1

    def update_greenhouse(self):
        co2_level = self.lab_slider.value() / 100.0
        w, h = self.width(), self.height()
        ground_y = h * 0.8
        atmos_y = h * 0.4
        
        self.gh_atmosphere.setBrush(QBrush(QColor(150, 150, 150, int(co2_level * 100))))
        
        if len(self.greenhouse_photons) < 50 and random.random() < 0.5:
            p = QGraphicsRectItem(0, 0, 4, 10)
            p.setBrush(QBrush(QColor(255, 255, 0))); p.setPen(Qt.NoPen)
            p.setPos(random.randint(0, w), 20)
            p.type = "solar"; p.vy = random.uniform(2, 4)
            self.lab_scene.addItem(p); self.greenhouse_photons.append(p)
            
        for p in self.greenhouse_photons[:]:
            p.show()
            p.moveBy(0, p.vy)
            if p.type == "solar" and p.y() >= ground_y:
                self.lab_scene.removeItem(p); self.greenhouse_photons.remove(p)
                ir = QGraphicsRectItem(0, 0, 4, 10)
                ir.setBrush(QBrush(QColor(255, 50, 50))); ir.setPen(Qt.NoPen)
                ir.setPos(p.x(), ground_y)
                ir.type = "ir"; ir.vy = -random.uniform(2, 4)
                self.lab_scene.addItem(ir); self.greenhouse_photons.append(ir)
            elif p.type == "ir" and p.y() <= atmos_y:
                if random.random() < co2_level: p.vy *= -1
            if p.y() < -10 or p.y() > h + 10:
                self.lab_scene.removeItem(p); self.greenhouse_photons.remove(p)

    def update_convection(self):
        w, h = self.width(), self.height()
        bottom_heat = self.lab_slider.value()
        self.conv_bottom_plate.setBrush(QBrush(QColor(150 + bottom_heat, 50, 50)))
        
        for p in self.convection_particles:
            if p.y() > h - 30: p.temp = lerp(p.temp, bottom_heat, 0.1)
            elif p.y() < 30: p.temp = lerp(p.temp, 0, 0.1)
            else: p.temp = lerp(p.temp, 50, 0.005)
            
            buoyancy = (p.temp - 50) / 50.0
            p.vy -= buoyancy * 0.1
            
            center_x = w / 2
            dist_x = p.x() - center_x
            if p.vy < 0: p.vx += 0.01 * (dist_x / center_x)
            else: p.vx -= 0.01 * (dist_x / center_x)
                
            p.vx *= 0.98; p.vy *= 0.98
            p.moveBy(p.vx, p.vy)
            
            if p.x() < 10: p.setX(10); p.vx *= -0.5
            if p.x() > w-10: p.setX(w-10); p.vx *= -0.5
            if p.y() < 25: p.setY(25); p.vy *= -0.5
            if p.y() > h-25: p.setY(h-25); p.vy *= -0.5
            
            t = max(0, min(1, p.temp / 100.0))
            r = int(lerp(50, 255, t))
            b = int(lerp(200, 50, t))
            p.setBrush(QBrush(QColor(r, 50, b)))

    # ==========================================
    # MAIN UPDATE ROUTER
    # ==========================================
    def update_scene(self):
        idx = self.tabs.currentIndex()
        if idx == 0: self.update_tab1()
        elif idx == 1: self.update_tab2()
        elif idx == 2: self.update_tab3()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MeteorologyLab()
    window.show()
    sys.exit(app.exec())