"""Tests for utils_games.py."""
from unittest.mock import patch

from utils_games import (
    build_exode_cards_embed,
    build_rising_star_embed,
    build_splinterlands_embed,
)


class TestBuildSplinterlandsEmbed:
    @patch('utils_games.requests.get')
    def test_builds_fields(self, mock_get):
        mock_get.return_value.json.return_value = {
            'rating': 1500,
            'guild': {'name': 'skipme'},
            'battles': 42,
        }
        embed = build_splinterlands_embed('alice')
        names = [f.name for f in embed.fields]
        assert 'Rating' in names
        assert 'Battles' in names
        guild = next(f for f in embed.fields if f.name == 'Guild')
        assert guild.value == 'skipme'
        assert '1,500' in embed.description

    @patch('utils_games.requests.get')
    def test_ignores_unknown_keys(self, mock_get):
        mock_get.return_value.json.return_value = {
            'a_very_long_field_name_here': 'x' * 40,
        }
        embed = build_splinterlands_embed('alice')
        assert embed.fields == []


class TestBuildExodeCardsEmbed:
    @patch('utils_games.requests.get')
    def test_summarizes_collection(self, mock_get):
        cards = [
            {'market_price': 1.5, 'is_elite': True},
            {'market_price': 0.5, 'is_elite': False},
        ]
        packs = [{'market_price': 2.0}]
        mock_get.return_value.json.side_effect = [
            {'elements': cards},
            {'elements': packs},
        ]
        embed = build_exode_cards_embed('bob')
        by_name = {f.name: f.value for f in embed.fields}
        assert by_name['Cards'] == '2'
        assert by_name['Elite'] == '1'
        assert by_name['Packs'] == '1'
        assert '$4.00' in embed.description

    @patch('utils_games.requests.get')
    def test_counts_locked_and_listed(self, mock_get):
        cards = [{
            'market_price': 1,
            'is_elite': False,
            'is_locked': True,
            'is_on_market': True,
        }]
        mock_get.return_value.json.side_effect = [
            {'elements': cards},
            {'elements': []},
        ]
        embed = build_exode_cards_embed('bob')
        by_name = {f.name: f.value for f in embed.fields}
        assert by_name['Locked'] == '1'
        assert by_name['Listed'] == '1'


class TestBuildRisingStarEmbed:
    def test_deprecation_notice(self):
        embed = build_rising_star_embed('carol')
        assert 'unavailable' in embed.title.lower()
        assert 'deprecated' in embed.description.lower()
        assert 'https://www.risingstargame.com/' in embed.description
        assert 'carol' in embed.description

    def test_deprecation_without_player(self):
        embed = build_rising_star_embed()
        assert 'Requested player' not in embed.description
