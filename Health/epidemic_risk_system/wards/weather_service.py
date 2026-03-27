"""
Weather Service - Fetches environmental data from Open-Meteo API
Free API - No API key required
"""

import requests
from datetime import date, datetime
from django.conf import settings


class WeatherService:
    """Service to fetch weather and air quality data from Open-Meteo API"""
    
    # Default location: Mumbai, India (can be configured in settings)
    DEFAULT_LATITUDE = getattr(settings, 'WEATHER_LATITUDE', 19.0760)
    DEFAULT_LONGITUDE = getattr(settings, 'WEATHER_LONGITUDE', 72.8777)
    DEFAULT_LOCATION = getattr(settings, 'WEATHER_LOCATION', 'Hospital')
    
    WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"
    AIR_QUALITY_API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    
    @classmethod
    def get_current_weather(cls, latitude=None, longitude=None):
        """
        Fetch current weather data from Open-Meteo API
        Returns dict with temperature, humidity, and other weather data
        """
        lat = latitude or cls.DEFAULT_LATITUDE
        lon = longitude or cls.DEFAULT_LONGITUDE
        
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": ["temperature_2m", "relative_humidity_2m", "apparent_temperature"],
            "timezone": "auto"
        }
        
        try:
            response = requests.get(cls.WEATHER_API_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            current = data.get("current", {})
            return {
                "temperature": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "apparent_temperature": current.get("apparent_temperature"),
                "timestamp": current.get("time"),
                "success": True
            }
        except requests.RequestException as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    @classmethod
    def get_air_quality(cls, latitude=None, longitude=None):
        """
        Fetch current air quality data from Open-Meteo Air Quality API
        Returns dict with AQI and pollutant data
        """
        lat = latitude or cls.DEFAULT_LATITUDE
        lon = longitude or cls.DEFAULT_LONGITUDE
        
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": ["us_aqi", "pm10", "pm2_5"],
            "timezone": "auto"
        }
        
        try:
            response = requests.get(cls.AIR_QUALITY_API_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            current = data.get("current", {})
            return {
                "air_quality_index": current.get("us_aqi", 50),
                "pm10": current.get("pm10"),
                "pm2_5": current.get("pm2_5"),
                "timestamp": current.get("time"),
                "success": True
            }
        except requests.RequestException as e:
            return {
                "success": False,
                "error": str(e),
                "air_quality_index": 50  # Default value
            }
    
    @classmethod
    def get_season(cls, current_date=None):
        """Determine season based on month (Northern Hemisphere - India)"""
        if current_date is None:
            current_date = date.today()
        
        month = current_date.month
        
        if month in [3, 4, 5]:
            return 'summer'
        elif month in [6, 7, 8, 9]:
            return 'monsoon'
        elif month in [10, 11]:
            return 'autumn'
        elif month in [12, 1, 2]:
            return 'winter'
        return 'summer'
    
    @classmethod
    def get_complete_environmental_data(cls, latitude=None, longitude=None, location=None):
        """
        Get complete environmental data combining weather and air quality
        Returns dict ready to be used for EnvironmentalData model
        """
        weather = cls.get_current_weather(latitude, longitude)
        air_quality = cls.get_air_quality(latitude, longitude)
        
        today = date.today()
        
        return {
            "date": today,
            "location": location or cls.DEFAULT_LOCATION,
            "temperature": weather.get("temperature", 25.0) if weather.get("success") else 25.0,
            "humidity": weather.get("humidity", 50.0) if weather.get("success") else 50.0,
            "air_quality_index": air_quality.get("air_quality_index", 50),
            "season": cls.get_season(today),
            "weather_success": weather.get("success", False),
            "air_quality_success": air_quality.get("success", False),
        }
    
    @classmethod
    def fetch_and_save_environmental_data(cls, latitude=None, longitude=None, location=None):
        """
        Fetch environmental data and save to database
        Returns the created/updated EnvironmentalData instance
        """
        from .models import EnvironmentalData
        
        data = cls.get_complete_environmental_data(latitude, longitude, location)
        
        env_data, created = EnvironmentalData.objects.update_or_create(
            date=data["date"],
            location=data["location"],
            defaults={
                "temperature": data["temperature"],
                "humidity": data["humidity"],
                "air_quality_index": data["air_quality_index"],
                "season": data["season"],
            }
        )
        
        return env_data, created
