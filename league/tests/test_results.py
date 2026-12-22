from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from league import permissions
from league.forms import ResultEntry
from league.models import Card, Fixture
from league.services import discipline, results, scorers

from . import factories as f


class SaveResultTests(TestCase):
    def setUp(self):
        cache.clear()
        self.home, self.away = f.team("Home FC", short_name="HOM"), f.team("Away FC", short_name="AWY")
        self.striker = f.player(self.home, "Ade Striker", shirt_number=9)
        self.defender = f.player(self.away, "Bayo Defender", shirt_number=4)
        self.fixture = f.fixture(self.home, self.away, days=-1)

    def test_new_result_is_stored_with_scorers_and_cards(self):
        results.save_result(
            self.fixture, 2, 0,
            goals=[results.GoalEntry(self.striker, 10), results.GoalEntry(self.striker, 30)],
            cards=[results.CardEntry(self.defender, Card.Colour.YELLOW, 25)],
        )
        self.fixture.refresh_from_db()
        self.assertEqual(self.fixture.status, Fixture.Status.PLAYED)
        self.assertEqual(self.fixture.score, "2 - 0")
        self.assertEqual(self.fixture.goals.count(), 2)
        self.defender.refresh_from_db()
        self.assertEqual(self.defender.yellow_cards, 1)

    def test_clearing_a_result_puts_the_fixture_back(self):
        results.save_result(
            self.fixture, 1, 0,
            goals=[results.GoalEntry(self.striker, 5)],
            cards=[results.CardEntry(self.defender, Card.Colour.YELLOW, 25)],
        )
        results.clear_result(self.fixture)
        self.fixture.refresh_from_db()
        self.assertEqual(self.fixture.status, Fixture.Status.SCHEDULED)
        self.assertIsNone(self.fixture.home_goals)
        self.assertFalse(self.fixture.goals.exists())
        self.defender.refresh_from_db()
        self.assertEqual(self.defender.yellow_cards, 0)

    def test_correcting_a_result_replaces_its_cards_instead_of_counting_them_again(self):
        card = results.CardEntry(self.defender, Card.Colour.YELLOW, 25)
        results.save_result(self.fixture, 2, 0, [], [card])
        results.save_result(self.fixture, 1, 0, [], [card])

        yellows = Card.objects.filter(fixture=self.fixture, player=self.defender, colour=Card.Colour.YELLOW)
        self.assertEqual(yellows.count(), 1)
        self.defender.refresh_from_db()
        self.assertEqual(self.defender.yellow_cards, yellows.count())
        row = next(row for row in discipline.discipline_table() if row.player == self.defender)
        self.assertEqual(row.yellows, yellows.count())

    def test_correcting_a_result_without_the_card_removes_the_yellow(self):
        results.save_result(
            self.fixture, 2, 0, [],
            [results.CardEntry(self.defender, Card.Colour.YELLOW, 25)],
        )
        results.save_result(self.fixture, 1, 0, [], [])

        self.assertFalse(Card.objects.filter(fixture=self.fixture, player=self.defender).exists())
        self.defender.refresh_from_db()
        self.assertEqual(self.defender.yellow_cards, 0)
        rows = [row for row in discipline.discipline_table() if row.player == self.defender]
        self.assertTrue(all(row.yellows == 0 for row in rows))

    def test_result_without_cards_adds_no_yellows(self):
        results.save_result(self.fixture, 3, 0, [], [])

        self.assertFalse(Card.objects.filter(fixture=self.fixture).exists())
        self.striker.refresh_from_db()
        self.defender.refresh_from_db()
        self.assertEqual(self.striker.yellow_cards, 0)
        self.assertEqual(self.defender.yellow_cards, 0)


class ResultEntryFormTests(TestCase):
    def setUp(self):
        self.home, self.away = f.team("Home FC", short_name="HOM"), f.team("Away FC", short_name="AWY")
        self.striker = f.player(self.home, "Ade Striker", shirt_number=9)
        self.away_striker = f.player(self.away, "Bayo Away", shirt_number=11)
        self.fixture = f.fixture(self.home, self.away)

    def data(self, home, away, scorers=()):
        payload = {
            "home_goals": str(home), "away_goals": str(away),
            "goals-TOTAL_FORMS": str(len(scorers)), "goals-INITIAL_FORMS": "0",
            "cards-TOTAL_FORMS": "0", "cards-INITIAL_FORMS": "0",
        }
        for i, (player, minute) in enumerate(scorers):
            payload[f"goals-{i}-player"] = str(player.pk)
            payload[f"goals-{i}-minute"] = str(minute)
        return payload

    def test_valid_result(self):
        entry = ResultEntry(self.fixture, self.data(1, 0, [(self.striker, 12)]))
        self.assertTrue(entry.is_valid())
        self.assertEqual(entry.goal_entries()[0].player, self.striker)

    def test_fewer_scorers_than_goals_is_allowed(self):
        self.assertTrue(ResultEntry(self.fixture, self.data(3, 1, [(self.striker, 12)])).is_valid())

    def test_more_scorers_than_goals_is_refused(self):
        entry = ResultEntry(self.fixture, self.data(1, 0, [(self.striker, 12), (self.striker, 20)]))
        self.assertFalse(entry.is_valid())

    def test_away_scorer_when_away_team_has_zero_goals_is_refused(self):
        entry = ResultEntry(self.fixture, self.data(1, 0, [(self.away_striker, 12)]))
        self.assertFalse(entry.is_valid())
        self.assertTrue(entry.errors)
        self.assertTrue(any("scorer" in error.lower() for error in entry.errors))

    def test_home_scorer_when_home_team_has_zero_goals_is_refused(self):
        entry = ResultEntry(self.fixture, self.data(0, 1, [(self.striker, 12)]))
        self.assertFalse(entry.is_valid())
        self.assertTrue(entry.errors)
        self.assertTrue(any("scorer" in error.lower() for error in entry.errors))

    def test_team_with_more_scorers_than_its_goals_is_refused_even_when_total_fits(self):
        entry = ResultEntry(self.fixture, self.data(2, 1, [(self.away_striker, 12), (self.away_striker, 20)]))
        self.assertFalse(entry.is_valid())
        self.assertTrue(entry.errors)
        self.assertTrue(any("scorer" in error.lower() for error in entry.errors))

    def test_scorers_within_each_teams_goals_are_allowed(self):
        entry = ResultEntry(self.fixture, self.data(2, 1, [(self.striker, 12), (self.away_striker, 20)]))
        self.assertTrue(entry.is_valid())

    def test_failed_view_post_does_not_save_or_credit_the_scorer(self):
        user = User.objects.create_user("referee", password="test-pass")
        group, _ = Group.objects.get_or_create(name=permissions.REFEREE_GROUP)
        user.groups.add(group)
        self.client.force_login(user)

        response = self.client.post(
            reverse("enter_result", args=[self.fixture.pk]),
            self.data(1, 0, [(self.away_striker, 12)]),
        )
        self.assertEqual(response.status_code, 200)

        self.fixture.refresh_from_db()
        self.assertEqual(self.fixture.status, Fixture.Status.SCHEDULED)
        self.assertFalse(self.fixture.goals.exists())

        match_page = self.client.get(reverse("fixture_detail", args=[self.fixture.pk]))
        self.assertNotContains(match_page, self.away_striker.name)

        top = scorers.top_scorers()
        self.assertNotIn(self.away_striker, [row.player for row in top])

    def test_negative_score_is_refused(self):
        self.assertFalse(ResultEntry(self.fixture, self.data(-1, 0)).is_valid())

    def test_player_from_another_team_is_refused(self):
        stranger = f.player(f.team("Other FC", short_name="OTH"), "Stranger")
        self.assertFalse(ResultEntry(self.fixture, self.data(1, 0, [(stranger, 12)])).is_valid())


class DisciplineTests(TestCase):
    def setUp(self):
        self.home, self.away = f.team("Home FC", short_name="HOM"), f.team("Away FC", short_name="AWY")
        self.hothead = f.player(self.home, "Hot Head", shirt_number=5)

    def test_red_card_bans_player_for_next_fixture(self):
        last = f.fixture(self.home, self.away, days=-2)
        results.save_result(last, 0, 0, [], [results.CardEntry(self.hothead, Card.Colour.RED, 30)])
        upcoming = f.fixture(self.away, self.home, days=5, matchday=2)
        row = discipline.discipline_table()[0]
        self.assertTrue(row.suspended)
        self.assertEqual(row.misses, upcoming)

    def test_two_yellows_is_a_warning(self):
        for days_ago, md in ((9, 1), (2, 2)):
            fixture = f.fixture(self.home, self.away, days=-days_ago, matchday=md)
            results.save_result(fixture, 1, 1, [], [results.CardEntry(self.hothead, Card.Colour.YELLOW, 10)])
        row = discipline.discipline_table()[0]
        self.assertEqual(row.yellows, 2)
        self.assertFalse(row.suspended)
        self.assertTrue(row.warning)
