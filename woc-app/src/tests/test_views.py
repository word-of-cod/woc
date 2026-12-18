from datetime import date, datetime, timedelta

from axes.utils import reset as axes_reset

from config.client_ip import client_ip
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from src.breakingpoint_client import BreakingPointError
from src.services.breakingpoint import BreakingPointSyncResult
from src.pro_teams import PRO_TEAM_NAMES
from src.models import (
    BettingLine,
    BettingMarket,
    CompetitionStage,
    Game,
    GameMap,
    GameMode,
    GameSource,
    Player,
    PlayerGameStat,
    ProfessionalRoster,
    StageMapPoolEntry,
    UnderdogMarket,
)


@override_settings(
    STORAGES={
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class MatchesViewTests(TestCase):
    def setUp(self):
        player = Player.objects.create(name='Example Player')
        opponent_player = Player.objects.create(name='Opponent Player')
        game_map = GameMap.objects.create(name='Hacienda')
        mode = GameMode.objects.create(name='Hardpoint')
        stage = CompetitionStage.objects.create(
            name='Major 1',
            season=2026,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 2, 28),
        )
        pool_entry = StageMapPoolEntry.objects.create(
            stage=stage,
            game_map=game_map,
            mode=mode,
        )
        game = Game.objects.create(
            pool_entry=pool_entry,
            source=GameSource.LAN,
            opponent='OpTic Texas',
            source_id='breakingpoint-game-1',
            event_date=timezone.make_aware(
                datetime(2026, 1, 15, 19, 30)
            ),
        )
        PlayerGameStat.objects.create(
            player=player,
            game=game,
            kills=24,
            deaths=16,
            team='Atlanta FaZe',
        )
        PlayerGameStat.objects.create(
            player=opponent_player,
            game=game,
            kills=18,
            deaths=20,
            team='OpTic Texas',
        )
        BettingLine.objects.create(
            player=player,
            game=game,
            market=BettingMarket.MAP_1_KILLS,
            line=Decimal('22.500'),
        )
        UnderdogMarket.objects.create(
            external_id='underdog-line-1',
            external_player_id='underdog-player-1',
            external_match_id='underdog-match-1',
            player=player,
            game=game,
            player_name='Example Player',
            team_name='Atlanta FaZe',
            opponent_name='OpTic Texas',
            title='CoD: Example Player Kills on Game 1 O/U',
            display_stat='Kills on Game 1',
            series_game_number=1,
            stat_type='KILLS',
            line=Decimal('23.500'),
            status='ACTIVE',
            resolution_status='RESOLVED',
            scheduled_at=timezone.make_aware(datetime(2026, 1, 15, 19, 30)),
        )

    def test_matches_page_displays_game_stats_and_line(self):
        response = self.client.get(reverse('matches'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'matches.html')
        self.assertContains(response, 'Hacienda')
        self.assertContains(response, 'Hardpoint')
        self.assertContains(response, 'OpTic Texas')
        self.assertContains(response, 'Atlanta FaZe')
        self.assertContains(response, 'OpTic Texas')
        self.assertContains(response, 'Example Player')
        self.assertContains(response, 'Opponent Player')
        self.assertContains(response, 'Map 1 kills')
        self.assertContains(response, '22.5')
        self.assertContains(response, '24')
        self.assertContains(response, 'OVER')
        self.assertContains(response, 'Underdog')
        self.assertContains(response, 'Game 1 Kills')

    def test_matches_page_handles_imported_game_without_betting_lines(self):
        BettingLine.objects.all().delete()
        UnderdogMarket.objects.all().delete()

        response = self.client.get(reverse('matches'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Player performance')
        self.assertNotContains(response, '<th class="px-4 py-3 font-medium">Market</th>', html=True)


@override_settings(
    STORAGES={
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class DashboardViewTests(TestCase):
    def setUp(self):
        player = Player.objects.create(name='Example Player')
        game_map = GameMap.objects.create(name='Hacienda')
        mode = GameMode.objects.create(name='Hardpoint')
        stage = CompetitionStage.objects.create(
            name='Major 1',
            season=2026,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 2, 28),
        )
        pool_entry = StageMapPoolEntry.objects.create(
            stage=stage,
            game_map=game_map,
            mode=mode,
        )
        self.game = Game.objects.create(
            pool_entry=pool_entry,
            source=GameSource.LAN,
            opponent='Team B',
            source_id='breakingpoint-game-1',
            event_date=timezone.make_aware(datetime(2026, 1, 15, 19, 30)),
        )
        PlayerGameStat.objects.create(
            player=player,
            game=self.game,
            kills=24,
            deaths=16,
            team='Team A',
        )
        opponent_player = Player.objects.create(name='Opponent Player')
        PlayerGameStat.objects.create(
            player=opponent_player,
            game=self.game,
            kills=18,
            deaths=20,
            team='Team B',
        )
        UnderdogMarket.objects.create(
            external_id='underdog-line-1',
            external_player_id='underdog-player-1',
            external_match_id='underdog-match-1',
            player=player,
            game=self.game,
            player_name='Example Player',
            team_name='Team A',
            opponent_name='Team B',
            title='CoD: Example Player Kills on Game 1 O/U',
            display_stat='Kills on Game 1',
            series_game_number=1,
            stat_type='KILLS',
            line=Decimal('20.500'),
            status='ACTIVE',
            resolution_status='RESOLVED',
            scheduled_at=timezone.make_aware(datetime(2026, 1, 15, 19, 30)),
        )
        UnderdogMarket.objects.create(
            external_id='underdog-line-upcoming',
            external_player_id='underdog-player-2',
            external_match_id='underdog-match-2',
            player_name='Someone Else',
            team_name='Team A',
            opponent_name='Team C',
            title='CoD: Someone Else Kills on Game 1 O/U',
            display_stat='Kills on Game 1',
            series_game_number=1,
            stat_type='KILLS',
            line=Decimal('19.500'),
            status='ACTIVE',
            resolution_status='PENDING',
            scheduled_at=timezone.now() + timedelta(days=2),
        )

    def test_dashboard_renders_upcoming_matches_and_hit_rate(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard.html')
        self.assertContains(response, 'Upcoming matches')
        self.assertContains(response, 'Team A vs. Team C')
        self.assertContains(response, 'Hit rate tracker')
        self.assertContains(response, 'Example Player')
        self.assertContains(response, 'Recent results')
        self.assertContains(response, 'Hacienda')
        self.assertNotContains(response, 'Update betting lines')  # staff-only
        self.assertContains(response, 'Team A vs. Team B')

    def test_dashboard_handles_no_data(self):
        UnderdogMarket.objects.all().delete()
        PlayerGameStat.objects.all().delete()
        Game.objects.all().delete()

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No upcoming matches scheduled.')
        self.assertContains(response, 'No resolved lines yet.')
        self.assertContains(response, 'No games have been recorded.')

    def test_dashboard_rejects_map_that_is_not_legal_for_slots_mode(self):
        raid = GameMap.objects.create(name='Raid')
        search = GameMode.objects.create(name='Search & Destroy')
        StageMapPoolEntry.objects.create(
            stage=self.game.stage,
            game_map=raid,
            mode=search,
        )

        response = self.client.get(reverse('dashboard'), {
            'team_a': 'Team A',
            'team_b': 'Team B',
            'map_1': 'Raid',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'That map is not valid for its series slot')
        self.assertEqual(response.context['edges'], [])
        map_one = response.context['map_slots'][0]
        map_two = response.context['map_slots'][1]
        self.assertNotIn('Raid', map_one['choices'])
        self.assertIn('Raid', map_two['choices'])

    def test_dashboard_team_dropdowns_list_pro_teams_without_market_data(self):
        UnderdogMarket.objects.all().delete()

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.context['team_choices'], list(PRO_TEAM_NAMES))
        self.assertContains(response, 'OpTic Texas')
        self.assertNotContains(response, '<option value="Team C"')

    def test_dashboard_matches_stage_when_underdog_spells_team_differently(self):
        other_stage = CompetitionStage.objects.create(
            name='Major 2',
            season=2026,
            start_date=date(2026, 3, 1),
            end_date=date(2026, 4, 30),
        )
        StageMapPoolEntry.objects.create(
            stage=other_stage,
            game_map=GameMap.objects.create(name='Vault'),
            mode=GameMode.objects.get(name='Hardpoint'),
        )
        UnderdogMarket.objects.filter(external_id='underdog-line-1').update(
            team_name='OPTIC-TEXAS',
            opponent_name='los angeles thieves',
        )

        response = self.client.get(reverse('dashboard'), {
            'team_a': 'OpTic Texas',
            'team_b': 'Los Angeles Thieves',
        })

        map_one = response.context['map_slots'][0]
        self.assertEqual(map_one['choices'], ['Hacienda'])

    def test_dashboard_shows_message_when_matchup_has_no_lines(self):
        response = self.client.get(reverse('dashboard'), {
            'team_a': 'Toronto KOI',
            'team_b': 'Miami Heretics',
        })

        self.assertEqual(response.context['edges'], [])
        self.assertContains(response, 'No Underdog lines for this matchup')

    def test_dashboard_ignores_same_team_in_both_slots(self):
        response = self.client.get(reverse('dashboard'), {
            'team_a': 'Toronto KOI',
            'team_b': 'Toronto KOI',
        })

        self.assertEqual(response.context['edges'], [])
        self.assertFalse(response.context['no_lines_for_selection'])


@override_settings(
    STORAGES={
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class TeamsViewTests(TestCase):
    def setUp(self):
        game_map = GameMap.objects.create(name='Hacienda')
        mode = GameMode.objects.create(name='Hardpoint')
        stage = CompetitionStage.objects.create(
            name='Major 1',
            season=2026,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 2, 28),
        )
        pool_entry = StageMapPoolEntry.objects.create(
            stage=stage,
            game_map=game_map,
            mode=mode,
        )
        game = Game.objects.create(
            pool_entry=pool_entry,
            source=GameSource.LAN,
            opponent='Los Angeles Thieves',
            source_id='breakingpoint-team-game-1',
            event_date=timezone.make_aware(datetime(2026, 1, 15, 19, 30)),
        )
        optic_player = Player.objects.create(name='OpTic Player')
        ProfessionalRoster.objects.create(
            season=2026,
            team_name='OpTic Texas',
            player=optic_player,
        )
        PlayerGameStat.objects.create(
            player=optic_player,
            game=game,
            kills=24,
            deaths=16,
            team='OpTic Texas',
        )
        PlayerGameStat.objects.create(
            player=Player.objects.create(name='Former OpTic Player'),
            game=game,
            kills=18,
            deaths=20,
            team='OpTic Texas',
        )

    def test_teams_page_ignores_new_season_without_roster(self):
        CompetitionStage.objects.create(
            name='Major 1',
            season=2027,
            start_date=date(2027, 1, 1),
            end_date=date(2027, 2, 28),
        )

        response = self.client.get(reverse('teams'))

        self.assertEqual(response.context['season'], 2026)
        self.assertTrue(response.context['has_team_stats'])

    def test_teams_page_displays_derived_team_stats(self):
        response = self.client.get(reverse('teams'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'teams.html')
        self.assertContains(response, 'Historical team performance')
        self.assertContains(response, 'OpTic Texas')
        self.assertContains(response, 'FaZe Vegas')
        self.assertNotContains(response, 'Former OpTic Player')
        self.assertContains(response, '24')
        self.assertContains(response, '1.50')
        self.assertContains(
            response,
            'href="/players/#team-optic-texas"',
            html=False,
        )

    def test_players_page_has_team_anchor_and_highlight_script(self):
        response = self.client.get(reverse('players'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="team-optic-texas"', html=False)
        self.assertContains(response, 'team-card-highlight')

    def test_teams_page_handles_no_data(self):
        PlayerGameStat.objects.all().delete()
        Game.objects.all().delete()

        response = self.client.get(reverse('teams'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No team statistics have been imported')


@override_settings(
    STORAGES={
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class RefreshBettingLinesViewTests(TestCase):
    def setUp(self):
        Player.objects.create(name='Huke')
        CompetitionStage.objects.create(
            name='Major 1',
            season=2026,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 2, 28),
        )
        self.staff_user = get_user_model().objects.create_user(
            username='staff', password='unused-password', is_staff=True,
        )
        self.client.force_login(self.staff_user)

    @patch('src.views.sync_breakingpoint_stats')
    def test_login_after_expired_session_returns_to_dashboard_not_405(self, mock_sync):
        # A staff member's session expires and they press the button on an
        # old page. After logging in they must land somewhere that works:
        # the sync URL only accepts POST, so redirecting back to it is a 405.
        self.client.logout()

        response = self.client.post(reverse('refresh_betting_lines'))
        login_url = response['Location']
        self.assertTrue(login_url.startswith(reverse('login')))

        login = self.client.post(login_url, {
            'username': 'staff',
            'password': 'unused-password',
            'next': self.client.get(login_url).context['next'],
        })

        self.assertRedirects(login, reverse('dashboard'), fetch_redirect_response=False)
        mock_sync.assert_not_called()

    @patch('src.views.sync_breakingpoint_stats')
    def test_anonymous_post_redirects_to_login_without_syncing(self, mock_sync):
        self.client.logout()

        response = self.client.post(reverse('refresh_betting_lines'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        mock_sync.assert_not_called()

    @patch('src.views.sync_breakingpoint_stats')
    def test_non_staff_post_redirects_to_login_without_syncing(self, mock_sync):
        regular_user = get_user_model().objects.create_user(
            username='regular', password='unused-password',
        )
        self.client.force_login(regular_user)

        response = self.client.post(reverse('refresh_betting_lines'))

        self.assertEqual(response.status_code, 302)
        mock_sync.assert_not_called()

    def test_dashboard_shows_refresh_button_only_to_staff(self):
        refresh_url = reverse('refresh_betting_lines')
        self.assertContains(self.client.get(reverse('dashboard')), refresh_url)

        self.client.logout()
        self.assertNotContains(self.client.get(reverse('dashboard')), refresh_url)

    def test_get_is_not_allowed(self):
        response = self.client.get(reverse('refresh_betting_lines'))
        self.assertEqual(response.status_code, 405)

    @patch('src.views.sync_breakingpoint_stats')
    def test_post_syncs_and_redirects_with_success_message(self, mock_sync):
        mock_sync.return_value = BreakingPointSyncResult(
            fetched_count=1, games_created=1, players_created=0, stats_written=1,
        )

        response = self.client.post(reverse('refresh_betting_lines'), follow=True)

        mock_sync.assert_called_once_with(season=2026, player_tags=['Huke'], discover_season=True)
        self.assertRedirects(response, reverse('dashboard'))
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertIn('Synced 1 new games', str(messages[0]))

    @patch('src.views.sync_breakingpoint_stats')
    def test_post_shows_warning_when_no_stats_found(self, mock_sync):
        mock_sync.return_value = BreakingPointSyncResult(fetched_count=0)

        response = self.client.post(reverse('refresh_betting_lines'), follow=True)

        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertIn('No Breaking Point stats found', str(messages[0]))

    @patch('src.views.sync_breakingpoint_stats')
    def test_post_shows_error_on_breakingpoint_failure(self, mock_sync):
        mock_sync.side_effect = BreakingPointError('token expired')

        response = self.client.post(reverse('refresh_betting_lines'), follow=True)

        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertIn('token expired', str(messages[0]))

    def test_post_without_players_shows_error(self):
        Player.objects.all().delete()

        response = self.client.post(reverse('refresh_betting_lines'), follow=True)

        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertIn('Add at least one competition stage and player', str(messages[0]))


@override_settings(
    SECURE_SSL_REDIRECT=True,
    SECURE_REDIRECT_EXEMPT=[r'^healthz/$'],
    ALLOWED_HOSTS=['healthcheck.railway.app', 'woc.example.com'],
)
class HealthcheckTests(TestCase):
    def test_healthcheck_answers_plain_http_without_redirect(self):
        response = self.client.get('/healthz/', HTTP_HOST='healthcheck.railway.app')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'ok')

    def test_other_pages_still_redirect_to_https(self):
        response = self.client.get(reverse('dashboard'), HTTP_HOST='woc.example.com')

        self.assertEqual(response.status_code, 301)
        self.assertTrue(response['Location'].startswith('https://'))


@override_settings(
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'
        },
    }
)
class LoginViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='staff', password='correct-horse-battery', is_staff=True,
        )

    def test_login_page_renders_and_nav_links_to_it(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        self.assertContains(response, f'href="{reverse("login")}"')

    def test_valid_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'staff', 'password': 'correct-horse-battery'},
        )

        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.pk)

    def test_valid_login_honors_next(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'staff',
                'password': 'correct-horse-battery',
                'next': reverse('teams'),
            },
        )

        self.assertRedirects(response, reverse('teams'), fetch_redirect_response=False)

    def test_login_ignores_offsite_next(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'staff',
                'password': 'correct-horse-battery',
                'next': 'https://evil.example.com/',
            },
        )

        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_staff_warning_only_shown_to_logged_in_non_staff(self):
        warning = "doesn't have staff access"
        url = reverse('login') + '?next=' + reverse('dashboard')

        self.client.force_login(self.user)  # staff
        self.assertNotContains(self.client.get(url), warning)

        regular = get_user_model().objects.create_user(username='regular', password='x')
        self.client.force_login(regular)
        self.assertContains(self.client.get(url), warning)

    def test_invalid_login_shows_error(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'staff', 'password': 'wrong'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct username and password')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_requires_post_and_logs_out(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('dashboard')), 'Log out')

        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)


@override_settings(
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'
        },
    },
    AXES_FAILURE_LIMIT=3,
    TRUST_X_FORWARDED_FOR=False,
)
class LoginLockoutTests(TestCase):
    password = 'correct-horse-battery'

    def setUp(self):
        get_user_model().objects.create_user(
            username='staff', password=self.password, is_staff=True,
        )

    def tearDown(self):
        axes_reset()

    def attempt(self, password, ip='203.0.113.10'):
        return self.client.post(
            reverse('login'),
            {'username': 'staff', 'password': password},
            REMOTE_ADDR=ip,
        )

    def test_locks_out_after_failure_limit_even_with_correct_password(self):
        for _ in range(2):
            self.assertEqual(self.attempt('wrong').status_code, 200)

        locked = self.attempt('wrong')
        self.assertEqual(locked.status_code, 429)
        self.assertTemplateUsed(locked, 'lockout.html')
        self.assertContains(locked, 'Too many failed attempts', status_code=429)
        self.assertContains(locked, 'Try again in 15 minutes', status_code=429)

        still_locked = self.attempt(self.password)
        self.assertEqual(still_locked.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_lockout_is_per_ip(self):
        for _ in range(3):
            self.attempt('wrong', ip='203.0.113.10')

        response = self.attempt(self.password, ip='198.51.100.20')

        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_successful_login_resets_failure_count(self):
        for _ in range(2):
            self.attempt('wrong')
        self.attempt(self.password)
        self.client.logout()

        for _ in range(2):
            self.assertEqual(self.attempt('wrong').status_code, 200)


class ClientIpTests(TestCase):
    def make_request(self, **meta):
        return RequestFactory().get('/', **meta)

    def test_ignores_forwarded_header_unless_trusted(self):
        request = self.make_request(
            REMOTE_ADDR='10.0.0.1', HTTP_X_FORWARDED_FOR='1.2.3.4',
        )

        with self.settings(TRUST_X_FORWARDED_FOR=False):
            self.assertEqual(client_ip(request), '10.0.0.1')

    def test_uses_rightmost_forwarded_entry_when_trusted(self):
        # A client can forge the left entries; the proxy appends the real one.
        request = self.make_request(
            REMOTE_ADDR='10.0.0.1', HTTP_X_FORWARDED_FOR='6.6.6.6, 203.0.113.10',
        )

        with self.settings(TRUST_X_FORWARDED_FOR=True):
            self.assertEqual(client_ip(request), '203.0.113.10')

    def test_falls_back_to_remote_addr_without_forwarded_header(self):
        request = self.make_request(REMOTE_ADDR='10.0.0.1')

        with self.settings(TRUST_X_FORWARDED_FOR=True):
            self.assertEqual(client_ip(request), '10.0.0.1')
