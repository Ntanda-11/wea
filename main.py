from kivy import Config

# Configure app settings
Config.set('kivy', 'default_encoding', 'utf-8')

import kivy

kivy.require('2.0.0')

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.properties import StringProperty, ListProperty
from kivy.core.window import Window
from datetime import datetime, timedelta
import requests
from kivy.logger import Logger
from kivy.clock import Clock

from kivy.lang import Builder

#Builder.load_file('weather.kv')

# Set window size
Window.size = (900, 700)
Window.clearcolor = (0.1, 0.2, 0.5, 1)


class WeatherAppLayout(BoxLayout):
    # Current weather properties
    current_date = StringProperty('')
    current_time = StringProperty('')
    current_temp = StringProperty('--°C')
    current_weather = StringProperty('')
    current_humidity = StringProperty('--%')
    current_wind = StringProperty('-- m/s')
    current_pressure = StringProperty('-- hPa')
    location_name = StringProperty('Search for location')

    # Forecast properties for all 7 days
    forecast_days = ListProperty(['--'] * 7)
    forecast_dates = ListProperty([''] * 7)
    forecast_temps_min = ListProperty(['--'] * 7)
    forecast_temps_max = ListProperty(['--'] * 7)
    forecast_weather = ListProperty([''] * 7)

    # API key
    api_key = "47c4b8b325b608c869ce276f2afc77f9"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = 10
        self.padding = 20

        self.update_datetime()
        Clock.schedule_interval(lambda dt: self.update_datetime(), 1)

        #Clock.schedule_once(lambda dt: self.get_weather('kampala'), 1)

    def update_datetime(self):
        """Update current date and time"""
        try:
            now = datetime.now()
            self.current_date = now.strftime("%A, %d %B %Y")
            self.current_time = now.strftime("%H:%M:%S")
        except Exception as e:
            Logger.error(f"DateTime Error: {str(e)}")

    def get_weather(self, location):
        """Fetching weather data from OpenWeatherMap API"""
        if not location:
            return

        try:
            # Clear previous data
            self.clear_weather_data()

            # Get coordinates
            geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={location}&limit=1&appid={self.api_key}"
            geo_response = requests.get(geo_url, timeout=10)

            if geo_response.status_code == 200 and geo_response.json():
                location_data = geo_response.json()[0]
                lat, lon = location_data['lat'], location_data['lon']
                self.location_name = f"{location_data.get('name', location)}, {location_data.get('country', '')}"

                # Get weather data
                current_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={self.api_key}&units=metric"
                forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={self.api_key}&units=metric&cnt=40"

                current_response = requests.get(current_url, timeout=10)
                forecast_response = requests.get(forecast_url, timeout=10)

                if current_response.status_code == 200 and forecast_response.status_code == 200:
                    self.process_weather_data(current_response.json(), forecast_response.json())
                    if hasattr(self, 'ids') and hasattr(self.ids, 'search_input'):
                        self.ids.search_input.text = ''  # Clear search input
                else:
                    self.location_name = "Error fetching weather data"
            else:
                self.location_name = "Location not found"

        except Exception as e:
            Logger.error(f"WeatherApp: Error: {str(e)}")
            self.location_name = "Weather data error"

    def clear_weather_data(self):
        """Clear all weather data"""
        self.current_temp = '--°C'
        self.current_weather = ''
        self.current_humidity = '--%'
        self.current_wind = '-- m/s'
        self.current_pressure = '-- hPa'
        self.forecast_days = ['--'] * 7
        self.forecast_dates = [''] * 7
        self.forecast_temps_min = ['--'] * 7
        self.forecast_temps_max = ['--'] * 7
        self.forecast_weather = [''] * 7

    def process_weather_data(self, current_data, forecast_data):
        """Process the weather data and update UI"""
        try:
            # Current weather
            self.current_temp = f"{round(current_data['main']['temp'])}°C"
            self.current_weather = current_data['weather'][0]['description'].title()
            self.current_humidity = f"{current_data['main']['humidity']}%"
            self.current_wind = f"{round(current_data['wind']['speed'], 1)} m/s"
            self.current_pressure = f"{current_data['main']['pressure']} hPa"

            # Process forecast data for 7 days
            today = datetime.now().date()
            forecast_days = []
            forecast_dates = []
            forecast_temps_min = []
            forecast_temps_max = []
            forecast_weather = []

            for day_offset in range(8):  # Today + next 6 days
                target_date = today + timedelta(days=day_offset)
                target_str = target_date.strftime('%Y-%m-%d')

                # Get all forecasts for this day
                day_forecasts = [f for f in forecast_data['list'] if f['dt_txt'].startswith(target_str)]

                if day_forecasts:
                    # Calculate min/max temp
                    min_temp = min(f['main']['temp_min'] for f in day_forecasts)
                    max_temp = max(f['main']['temp_max'] for f in day_forecasts)

                    # Get the most common weather condition for the day
                    weather_conditions = [f['weather'][0]['description'].title() for f in day_forecasts]
                    most_common_weather = max(set(weather_conditions), key=weather_conditions.count)

                    forecast_days.append(target_date.strftime('%A'))
                    forecast_dates.append(target_date.strftime('%d %b'))
                    forecast_temps_min.append(f"{round(min_temp)}°")
                    forecast_temps_max.append(f"{round(max_temp)}°")
                    forecast_weather.append(most_common_weather)
                else:
                    forecast_days.append(target_date.strftime('%A'))
                    forecast_dates.append(target_date.strftime('%d %b'))
                    forecast_temps_min.append('--')
                    forecast_temps_max.append('--')
                    forecast_weather.append('')

            self.forecast_days = forecast_days
            self.forecast_dates = forecast_dates
            self.forecast_temps_min = forecast_temps_min
            self.forecast_temps_max = forecast_temps_max
            self.forecast_weather = forecast_weather

        except Exception as e:
            Logger.error(f"Process Error: {str(e)}")

    def search_location(self):
        """Handle search button press"""
        if hasattr(self, 'ids') and hasattr(self.ids, 'search_input'):
            location = self.ids.search_input.text.strip()
            if location:
                self.get_weather(location)


class WeatherApp(App):
    def build(self):
        self.title = 'Weekly Weather Forecast'
        return WeatherAppLayout()


if __name__ == "__main__":
    try:
        WeatherApp().run()
    except Exception as e:
        Logger.critical(f"WeatherApp: Critical error - {str(e)}")
