from datetime import datetime, timedelta

import requests
from django.conf import settings
from django.utils import timezone

from .models import EpidemicData


class EpidemicDataService:
    """Fetches live epidemic data from a public API and persists it."""

    CURRENT_URL = 'https://disease.sh/v3/covid-19/countries/{country}'
    HISTORICAL_URL = 'https://disease.sh/v3/covid-19/historical/{country}'

    @classmethod
    def get_country(cls):
        return getattr(settings, 'EPIDEMIC_DATA_COUNTRY', 'India')

    @classmethod
    def get_history_days(cls):
        return getattr(settings, 'EPIDEMIC_DATA_HISTORY_DAYS', 30)

    @classmethod
    def refresh_dataset(cls, country=None, history_days=None):
        country = country or cls.get_country()
        history_days = history_days or cls.get_history_days()

        cls._prune_stale_rows(country=country)
        records_written = 0
        try:
            records_written = cls.fetch_historical_data(country=country, history_days=history_days)
        except requests.RequestException:
            records_written = 0

        if records_written == 0:
            try:
                cls.fetch_recent_snapshots(country=country)
            except requests.RequestException:
                pass

        try:
            cls.fetch_current_snapshot(country=country)
        except requests.RequestException:
            pass

        cls.normalize_existing_rows(country=country)
        return records_written

    @classmethod
    def normalize_existing_rows(cls, country=None):
        country = country or cls.get_country()
        rows = EpidemicData.objects.filter(
            region=country,
            disease_name='COVID-19',
            source='gov',
        ).order_by('date')

        previous_total_recovered = None
        for row in rows:
            if row.total_cases > 0 and row.total_recovered == 0:
                row.total_recovered = max(row.total_cases - row.total_deaths, 0)

            if previous_total_recovered is not None:
                row.daily_recovered = max(row.total_recovered - previous_total_recovered, 0)

            row.positivity_rate = round((row.daily_cases / row.total_cases) * 100, 6) if row.total_cases else 0.0

            row.save(update_fields=['total_recovered', 'daily_recovered', 'positivity_rate'])
            previous_total_recovered = row.total_recovered

    @classmethod
    def _prune_stale_rows(cls, country):
        cutoff_date = timezone.now().date() - timedelta(days=60)
        EpidemicData.objects.filter(
            region=country,
            disease_name='COVID-19',
            source='gov',
            date__lt=cutoff_date,
        ).delete()

    @classmethod
    def _fetch_country_payload(cls, country, *, yesterday=False, two_days_ago=False):
        params = {'strict': 'true'}
        if yesterday:
            params['yesterday'] = 'true'
        if two_days_ago:
            params['twoDaysAgo'] = 'true'

        response = requests.get(
            cls.CURRENT_URL.format(country=country),
            params=params,
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    @classmethod
    def _persist_snapshot_payload(cls, payload, country, record_date=None):
        daily_cases = max(payload.get('todayCases') or 0, 0)
        total_cases = max(payload.get('cases') or 0, 0)
        total_deaths = max(payload.get('deaths') or 0, 0)
        active_cases = max(payload.get('active') or 0, 0)

        recovered_raw = payload.get('recovered')
        total_recovered = max(recovered_raw or 0, 0)
        if total_recovered == 0 and total_cases > 0:
            inferred_recovered = max(total_cases - total_deaths - active_cases, 0)

            # Some upstream snapshots report inflated active counts while recovered is missing.
            # In that case, fall back to total_cases - total_deaths as a conservative recovered estimate.
            if inferred_recovered == 0 and active_cases > (total_cases * 0.2):
                active_cases = 0
                inferred_recovered = max(total_cases - total_deaths, 0)

            total_recovered = inferred_recovered

        today_recovered_raw = payload.get('todayRecovered')
        daily_recovered = max(today_recovered_raw or 0, 0)

        if daily_recovered == 0:
            previous_day = EpidemicData.objects.filter(
                region=payload.get('country', country),
                disease_name='COVID-19',
                date__lt=datetime.utcfromtimestamp(payload['updated'] / 1000).date(),
            ).order_by('-date').first()
            if previous_day and previous_day.total_recovered:
                daily_recovered = max(total_recovered - previous_day.total_recovered, 0)

        infection_growth_rate = round((daily_cases / total_cases) * 100, 6) if total_cases else 0.0

        snapshot_date = record_date or datetime.utcfromtimestamp(payload['updated'] / 1000).date()

        epidemic_data, _ = EpidemicData.objects.update_or_create(
            date=snapshot_date,
            region=payload.get('country', country),
            disease_name='COVID-19',
            defaults={
                'daily_cases': daily_cases,
                'total_cases': total_cases,
                'daily_deaths': max(payload.get('todayDeaths') or 0, 0),
                'total_deaths': total_deaths,
                'daily_recovered': daily_recovered,
                'total_recovered': total_recovered,
                'positivity_rate': infection_growth_rate,
                'reproduction_rate': 1.0,
                'source': 'gov',
            },
        )
        return epidemic_data

    @classmethod
    def fetch_current_snapshot(cls, country=None):
        country = country or cls.get_country()
        payload = cls._fetch_country_payload(country)
        return cls._persist_snapshot_payload(payload, country)

    @classmethod
    def fetch_recent_snapshots(cls, country=None):
        country = country or cls.get_country()
        today = timezone.now().date()
        payloads = [
            (cls._fetch_country_payload(country, two_days_ago=True), today - timedelta(days=2)),
            (cls._fetch_country_payload(country, yesterday=True), today - timedelta(days=1)),
            (cls._fetch_country_payload(country), today),
        ]
        for payload, record_date in payloads:
            cls._persist_snapshot_payload(payload, country, record_date=record_date)

    @classmethod
    def fetch_historical_data(cls, country=None, history_days=None):
        country = country or cls.get_country()
        history_days = history_days or cls.get_history_days()

        response = requests.get(
            cls.HISTORICAL_URL.format(country=country),
            params={'lastdays': history_days},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        timeline = payload.get('timeline', {})
        cases = timeline.get('cases', {})
        deaths = timeline.get('deaths', {})
        recovered = timeline.get('recovered', {})

        if not cases:
            return 0

        sorted_case_dates = sorted(cases.keys(), key=lambda value: datetime.strptime(value, '%m/%d/%y').date())
        latest_history_date = datetime.strptime(sorted_case_dates[-1], '%m/%d/%y').date()
        if latest_history_date < (timezone.now().date() - timedelta(days=60)):
            return 0

        previous_cases = None
        previous_deaths = None
        previous_recovered = None
        records_written = 0

        for date_key in sorted_case_dates:
            record_date = datetime.strptime(date_key, '%m/%d/%y').date()
            total_cases = max(cases.get(date_key) or 0, 0)
            total_deaths = max(deaths.get(date_key) or 0, 0)
            total_recovered = max(recovered.get(date_key) or 0, 0)

            if total_recovered == 0 and previous_recovered is not None:
                total_recovered = previous_recovered

            daily_cases = total_cases if previous_cases is None else max(total_cases - previous_cases, 0)
            daily_deaths = total_deaths if previous_deaths is None else max(total_deaths - previous_deaths, 0)
            daily_recovered = total_recovered if previous_recovered is None else max(total_recovered - previous_recovered, 0)

            EpidemicData.objects.update_or_create(
                date=record_date,
                region=payload.get('country', country),
                disease_name='COVID-19',
                defaults={
                    'daily_cases': daily_cases,
                    'total_cases': total_cases,
                    'daily_deaths': daily_deaths,
                    'total_deaths': total_deaths,
                    'daily_recovered': daily_recovered,
                    'total_recovered': total_recovered,
                    'positivity_rate': round((daily_cases / total_cases) * 100, 6) if total_cases else 0.0,
                    'reproduction_rate': 1.0,
                    'source': 'gov',
                },
            )
            records_written += 1
            previous_cases = total_cases
            previous_deaths = total_deaths
            previous_recovered = total_recovered

        return records_written