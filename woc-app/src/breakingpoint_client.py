"""Read-only client for the Breaking Point (breakingpoint.gg) stats API.

Breaking Point exposes its Postgres tables directly through PostgREST, so
this client is auth headers, pagination, and filters on top of plain HTTP
GETs. Callers may request specific player tags or paginate through an entire
season; the management command filters bulk results before writing them.
"""
from __future__ import annotations

import requests
from django.conf import settings

PAGE_SIZE = 1000


class BreakingPointError(RuntimeError):
    pass


class BreakingPointClient:
    def __init__(self, *, base_url=None, api_key=None, access_token=None, session=None):
        self.base_url = (base_url or settings.BREAKINGPOINT_BASE_URL).rstrip('/')
        self.api_key = api_key or settings.BREAKINGPOINT_API_KEY
        self.access_token = access_token or settings.BREAKINGPOINT_ACCESS_TOKEN
        self.session = session or requests.Session()

        if not self.api_key or not self.access_token:
            raise BreakingPointError(
                'BREAKINGPOINT_API_KEY and BREAKINGPOINT_ACCESS_TOKEN must be set in '
                '.env. The access token expires roughly hourly — grab a fresh one '
                'from the site before each run.'
            )

    def _headers(self):
        return {
            'apikey': self.api_key,
            'Authorization': f'Bearer {self.access_token}',
        }

    def fetch_all(self, table: str, params: dict) -> list[dict]:
        rows = []
        start = 0
        while True:
            headers = self._headers()
            headers['Range-Unit'] = 'items'
            headers['Range'] = f'{start}-{start + PAGE_SIZE - 1}'
            try:
                response = self.session.get(
                    f'{self.base_url}/{table}',
                    params=params,
                    headers=headers,
                    timeout=30,
                )
            except requests.RequestException as exc:
                raise BreakingPointError(f'Could not reach Breaking Point: {exc}') from exc
            if response.status_code == 416:
                # PostgREST: the requested range starts past the last row, which
                # happens when the previous page was exactly PAGE_SIZE long.
                break
            if response.status_code == 401:
                raise BreakingPointError(
                    'Breaking Point rejected the access token (401). It likely '
                    'expired — grab a fresh one from the site and update '
                    'BREAKINGPOINT_ACCESS_TOKEN in .env.'
                )
            if not 200 <= response.status_code < 300:
                raise BreakingPointError(
                    f'Breaking Point returned HTTP {response.status_code} for {table}.'
                )
            try:
                page = response.json()
            except ValueError as exc:
                raise BreakingPointError(
                    f'Breaking Point returned invalid JSON for {table}.'
                ) from exc
            if not isinstance(page, list):
                raise BreakingPointError(
                    f'Breaking Point returned an unexpected response for {table}.'
                )
            rows.extend(page)
            if len(page) < PAGE_SIZE:
                break
            start += PAGE_SIZE
        return rows

    def latest_player_season(self, *, season, player_tags, max_season):
        # Other esports share this table and can have non-year IDs like 10000.
        if season >= max_season:
            return season
        tags = ','.join(f'"{tag}"' for tag in player_tags)
        rows = self.fetch_all('player_stats', {
            'select': 'season_id',
            'and': f'(season_id.gt.{season},season_id.lte.{max_season})',
            'player_tag': f'in.({tags})',
            'order': 'season_id.desc',
            'limit': 1,
        })
        return rows[0]['season_id'] if rows else season

    def fetch_player_stats(
        self,
        *,
        season_id: int,
        player_tags: list[str] | None = None,
    ) -> list[dict]:
        params = {
            'season_id': f'eq.{season_id}',
            'select': ','.join([
                'game_id', 'player_id', 'player_tag', 'team_id', 'match_id',
                'event_id', 'mode_id', 'map_id', 'datetime', 'event_type',
                'season_id', 'kills', 'deaths', 'damage', 'assists',
            ]),
        }
        if player_tags:
            tags = ','.join(f'"{tag}"' for tag in player_tags)
            params['player_tag'] = f'in.({tags})'
        return self.fetch_all('player_stats', params)

    def fetch_modes(self) -> dict[int, dict]:
        rows = self.fetch_all('modes', {'select': 'id,name,short_name'})
        return {row['id']: row for row in rows}

    def fetch_maps(self) -> dict[int, dict]:
        rows = self.fetch_all('maps', {'select': 'id,name'})
        return {row['id']: row for row in rows}

    def fetch_events(self, event_ids) -> dict[int, dict]:
        if not event_ids:
            return {}
        ids = ','.join(str(i) for i in sorted(set(event_ids)))
        rows = self.fetch_all(
            'events',
            {'id': f'in.({ids})', 'select': 'id,name,start_date,end_date'},
        )
        return {row['id']: row for row in rows}

    def fetch_matches(self, match_ids) -> dict[int, dict]:
        if not match_ids:
            return {}
        ids = ','.join(str(i) for i in sorted(set(match_ids)))
        rows = self.fetch_all(
            'matches',
            {'id': f'in.({ids})', 'select': 'id,team_1_id,team_2_id'},
        )
        return {row['id']: row for row in rows}

    def fetch_teams(self, team_ids) -> dict[int, dict]:
        if not team_ids:
            return {}
        ids = ','.join(str(i) for i in sorted(set(team_ids)))
        rows = self.fetch_all(
            'teams',
            {'id': f'in.({ids})', 'select': 'id,name'},
        )
        return {row['id']: row for row in rows}
