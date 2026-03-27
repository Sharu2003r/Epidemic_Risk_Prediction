"""
Management command to fetch environmental data from weather API
Can be scheduled via cron or Windows Task Scheduler
"""

from django.core.management.base import BaseCommand
from wards.weather_service import WeatherService


class Command(BaseCommand):
    help = 'Fetch environmental data from weather API and save to database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--latitude',
            type=float,
            help='Latitude for weather data (default: from settings)',
        )
        parser.add_argument(
            '--longitude',
            type=float,
            help='Longitude for weather data (default: from settings)',
        )
        parser.add_argument(
            '--location',
            type=str,
            help='Location name (default: Hospital)',
        )

    def handle(self, *args, **options):
        latitude = options.get('latitude')
        longitude = options.get('longitude')
        location = options.get('location')
        
        self.stdout.write('Fetching environmental data from API...')
        
        try:
            # Get complete environmental data
            data = WeatherService.get_complete_environmental_data(
                latitude=latitude,
                longitude=longitude,
                location=location
            )
            
            self.stdout.write(f"Weather API Success: {data.get('weather_success')}")
            self.stdout.write(f"Air Quality API Success: {data.get('air_quality_success')}")
            self.stdout.write(f"Temperature: {data.get('temperature')}°C")
            self.stdout.write(f"Humidity: {data.get('humidity')}%")
            self.stdout.write(f"Air Quality Index: {data.get('air_quality_index')}")
            self.stdout.write(f"Season: {data.get('season')}")
            
            # Save to database
            env_data, created = WeatherService.fetch_and_save_environmental_data(
                latitude=latitude,
                longitude=longitude,
                location=location
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully created environmental data for {env_data.date}')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully updated environmental data for {env_data.date}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to fetch environmental data: {str(e)}')
            )
