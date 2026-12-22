import re
from datetime import date

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from league.models import Fixture, Player
from league.services import scorers, standings as standings_service
from league.utils import dates

from . import factories as f


class PublicPagesTests(TestCase):
    def setUp(self):
        cache.clear()
        self.home, self.away = f.team("Yaba Ballers", short_name="YAB"), f.team("Lekki Lions", short_name="LEK")
        f.player(self.home, "Tunde Bakare", shirt_number=4)
        self.fixture = f.fixture(self.home, self.away)

    def test_pages_render(self):
        for name, args in [
            ("standings", []), ("fixtures", []), ("fixture_detail", [self.fixture.pk]), ("scorers", []),
            ("discipline", []), ("teams", []), ("team_detail", [self.home.pk]), ("players", []),
        ]:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200)

    def test_fixtures_page_shows_requested_matchday(self):
        response = self.client.get(reverse("fixtures"), {"matchday": 1})
        self.assertContains(response, "Matchday 1")
        self.assertContains(response, "Yaba Ballers")

    def test_scorers_more_returns_json(self):
        data = self.client.get(reverse("scorers_more"), {"offset": 0}).json()
        self.assertEqual(set(data), {"html", "has_more"})

    def test_scorer_pages_do_not_overlap(self):
        for i in range(scorers.PAGE_SIZE + 3):
            f.player(self.away, f"Scorer {i}", shirt_number=i + 10)
        fixture = f.played(self.home, self.away, 0, 0)
        for player in Player.objects.filter(name__startswith="Scorer"):
            fixture.goals.create(player=player, minute=5)
        first, more = scorers.page(0)
        second, more_after = scorers.page(scorers.PAGE_SIZE)
        self.assertTrue(more)
        self.assertFalse(more_after)
        self.assertEqual(len(first) + len(second), scorers.PAGE_SIZE + 3)
        self.assertFalse({r.player.pk for r in first} & {r.player.pk for r in second})


class FixtureDayDisplayTests(TestCase):
    def setUp(self):
        cache.clear()
        self.home = f.team("Yaba Ballers", short_name="YAB")
        self.away = f.team("Lekki Lions", short_name="LEK")
        other_home = f.team("Ikeja Rovers", short_name="IKR")
        other_away = f.team("Ikorodu City", short_name="IKD")
        self.midnight = Fixture.objects.create(
            matchday=7,
            home_team=self.home,
            away_team=self.away,
            kickoff=dates.at_lagos_time(date(2026, 11, 7), 0, 30),
        )
        self.evening = Fixture.objects.create(
            matchday=7,
            home_team=other_home,
            away_team=other_away,
            kickoff=dates.at_lagos_time(date(2026, 11, 6), 22),
        )

    def _days(self, response):
        return {day: fixtures for day, fixtures in response.context["days"]}

    def test_fixtures_page_groups_midnight_kickoff_under_lagos_day(self):
        response = self.client.get(reverse("fixtures"), {"matchday": 7})
        days = self._days(response)
        self.assertIn(self.midnight, days[date(2026, 11, 7)])
        self.assertNotIn(self.midnight, days.get(date(2026, 11, 6), []))
        self.assertIn(self.evening, days[date(2026, 11, 6)])

    def test_fixture_detail_shows_lagos_day_for_midnight_kickoff(self):
        response = self.client.get(reverse("fixture_detail", args=[self.midnight.pk]))
        self.assertContains(response, "Saturday")
        self.assertNotContains(response, "Friday 6 November 2026")
        response = self.client.get(reverse("fixture_detail", args=[self.evening.pk]))
        self.assertContains(response, "Friday")

    def test_team_page_shows_lagos_day_for_midnight_kickoff(self):
        response = self.client.get(reverse("team_detail", args=[self.home.pk]))
        self.assertContains(response, "Saturday")
        self.assertNotContains(response, "Friday 6 November 2026")


class PermissionTests(TestCase):
    def setUp(self):
        self.home, self.away = f.team("Yaba Ballers", short_name="YAB"), f.team("Lekki Lions", short_name="LEK")
        self.fixture = f.fixture(self.home, self.away, days=-1)

    def test_result_entry_needs_login(self):
        response = self.client.get(reverse("enter_result", args=[self.fixture.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_home_captain_can_enter_and_post_result(self):
        captain = f.user("captain.yaba")
        self.home.captain = captain
        self.home.save()
        self.client.force_login(captain)
        url = reverse("enter_result", args=[self.fixture.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {
            "home_goals": "2",
            "away_goals": "1",
            "goals-TOTAL_FORMS": "0",
            "goals-INITIAL_FORMS": "0",
            "goals-MIN_NUM_FORMS": "0",
            "goals-MAX_NUM_FORMS": "1000",
            "cards-TOTAL_FORMS": "0",
            "cards-INITIAL_FORMS": "0",
            "cards-MIN_NUM_FORMS": "0",
            "cards-MAX_NUM_FORMS": "1000",
        })
        self.assertRedirects(response, reverse("fixture_detail", args=[self.fixture.pk]))
        self.fixture.refresh_from_db()
        self.assertTrue(self.fixture.is_played)
        self.assertEqual(self.fixture.home_goals, 2)
        self.assertEqual(self.fixture.away_goals, 1)
        table = standings_service.get_table()
        home_row = next(row for row in table if row.team.pk == self.home.pk)
        self.assertEqual((home_row.played, home_row.won, home_row.goals_for, home_row.goals_against), (1, 1, 2, 1))

    def test_away_captain_can_enter_and_post_result(self):
        captain = f.user("captain.lekki")
        self.away.captain = captain
        self.away.save()
        self.client.force_login(captain)
        url = reverse("enter_result", args=[self.fixture.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {
            "home_goals": "1",
            "away_goals": "3",
            "goals-TOTAL_FORMS": "0",
            "goals-INITIAL_FORMS": "0",
            "goals-MIN_NUM_FORMS": "0",
            "goals-MAX_NUM_FORMS": "1000",
            "cards-TOTAL_FORMS": "0",
            "cards-INITIAL_FORMS": "0",
            "cards-MIN_NUM_FORMS": "0",
            "cards-MAX_NUM_FORMS": "1000",
        })
        self.assertRedirects(response, reverse("fixture_detail", args=[self.fixture.pk]))
        self.fixture.refresh_from_db()
        self.assertTrue(self.fixture.is_played)
        self.assertEqual(self.fixture.home_goals, 1)
        self.assertEqual(self.fixture.away_goals, 3)
        response = self.client.get(reverse("fixture_detail", args=[self.fixture.pk]))
        self.assertContains(response, reverse("enter_result", args=[self.fixture.pk]))
        table = standings_service.get_table()
        away_row = next(row for row in table if row.team.pk == self.away.pk)
        self.assertEqual((away_row.played, away_row.won, away_row.goals_for, away_row.goals_against), (1, 1, 3, 1))

    def test_plain_authenticated_user_cannot_enter_result(self):
        user = f.user("plain.user")
        self.client.force_login(user)
        url = reverse("enter_result", args=[self.fixture.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_unrelated_captain_cannot_enter_results(self):
        other_team = f.team("Ajah Warriors", short_name="AJA")
        captain = f.user("captain.ajah")
        other_team.captain = captain
        other_team.save()
        self.client.force_login(captain)
        self.assertEqual(self.client.get(reverse("enter_result", args=[self.fixture.pk])).status_code, 403)

    def test_fixture_detail_shows_result_entry_to_home_captain(self):
        captain = f.user("captain.yaba")
        self.home.captain = captain
        self.home.save()
        self.client.force_login(captain)
        response = self.client.get(reverse("fixture_detail", args=[self.fixture.pk]))
        self.assertContains(response, reverse("enter_result", args=[self.fixture.pk]))

    def test_fixture_detail_hides_result_entry_from_unrelated_captain(self):
        other_team = f.team("Ajah Warriors", short_name="AJA")
        captain = f.user("captain.ajah")
        other_team.captain = captain
        other_team.save()
        self.client.force_login(captain)
        response = self.client.get(reverse("fixture_detail", args=[self.fixture.pk]))
        self.assertNotContains(response, reverse("enter_result", args=[self.fixture.pk]))

    def test_fixture_detail_hides_result_entry_from_anonymous_user(self):
        response = self.client.get(reverse("fixture_detail", args=[self.fixture.pk]))
        self.assertNotContains(response, reverse("enter_result", args=[self.fixture.pk]))

    def test_referee_can_enter_results(self):
        self.client.force_login(f.referee())
        self.assertEqual(self.client.get(reverse("enter_result", args=[self.fixture.pk])).status_code, 200)

    def test_captain_gets_403_for_nonexistent_result(self):
        captain = f.user("captain.yaba")
        self.home.captain = captain
        self.home.save()
        self.client.force_login(captain)
        url = reverse("enter_result", args=[self.fixture.pk + 1000])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_referee_gets_404_for_nonexistent_result(self):
        self.client.force_login(f.referee())
        url = reverse("enter_result", args=[self.fixture.pk + 1000])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_captain_adds_player_to_own_team_only(self):
        captain = f.user("captain.yaba")
        self.home.captain = captain
        self.home.save()
        self.client.force_login(captain)
        response = self.client.post(
            reverse("add_player", args=[self.home.pk]), {"name": "Segun  Adeyemi", "shirt_number": 7, "position": "MF"}
        )
        self.assertRedirects(response, reverse("team_detail", args=[self.home.pk]))
        self.assertTrue(self.home.players.filter(name="Segun Adeyemi").exists())
        other = self.client.get(reverse("add_player", args=[self.away.pk]))
        self.assertEqual(other.status_code, 403)

    def test_captain_adds_player_with_hyphenated_surname(self):
        team = f.team("Festac Stars", short_name="FES")
        captain = f.user("captain.festac")
        team.captain = captain
        team.save()
        self.client.force_login(captain)
        response = self.client.post(
            reverse("add_player", args=[team.pk]),
            {"name": "Tobi Ade-Bello", "shirt_number": 23, "position": "MF"},
        )
        self.assertRedirects(response, reverse("team_detail", args=[team.pk]))
        self.assertTrue(team.players.filter(name="Tobi Ade-Bello", shirt_number=23).exists())
        roster = self.client.get(reverse("team_detail", args=[team.pk]))
        self.assertContains(roster, "Tobi Ade-Bello")

    def test_add_player_form_accepts_hyphenated_names_and_numeric_shirt_numbers(self):
        team = f.team("Festac Stars", short_name="FES")
        captain = f.user("captain.festac")
        team.captain = captain
        team.save()
        self.client.force_login(captain)
        response = self.client.get(reverse("add_player", args=[team.pk]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        name_input = re.search(r'<input[^>]*\bname="name"[^>]*>', html)
        self.assertIsNotNone(name_input)
        name_pattern = re.search(r'pattern="([^"]*)"', name_input.group(0))
        self.assertIsNotNone(name_pattern)
        self.assertTrue(re.fullmatch(name_pattern.group(1), "Tobi Ade-Bello"))
        shirt_input = re.search(r'<input[^>]*\bname="shirt_number"[^>]*>', html)
        self.assertIsNotNone(shirt_input)
        shirt_pattern = re.search(r'pattern="([^"]*)"', shirt_input.group(0))
        if shirt_pattern is not None:
            self.assertTrue(re.fullmatch(shirt_pattern.group(1), "23"))

    def test_shirt_numbers_are_unique_per_squad(self):
        f.player(self.home, "Existing", shirt_number=7)
        self.client.force_login(f.secretary())
        response = self.client.post(
            reverse("add_player", args=[self.home.pk]), {"name": "New Boy", "shirt_number": 7, "position": "MF"}
        )
        self.assertContains(response, "already taken")

    def test_only_secretary_can_reschedule(self):
        self.client.force_login(f.referee())
        self.assertEqual(self.client.get(reverse("edit_fixture", args=[self.fixture.pk])).status_code, 403)

    def test_result_form_has_empty_form_templates_matching_formset_prefixes(self):
        self.client.force_login(f.referee())
        response = self.client.get(reverse("enter_result", args=[self.fixture.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="goals-rows"')
        self.assertContains(response, 'id="goals-empty-form"')
        self.assertContains(response, 'id="cards-rows"')
        self.assertContains(response, 'id="cards-empty-form"')
        self.assertContains(response, 'id_goals-TOTAL_FORMS')
        self.assertContains(response, 'id_cards-TOTAL_FORMS')
