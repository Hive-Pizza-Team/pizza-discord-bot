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
        assert 'Guild' not in names

    @patch('utils_games.requests.get')
    def test_truncates_long_fields(self, mock_get):
        mock_get.return_value.json.return_value = {
            'a_very_long_field_name_here': 'x' * 40,
        }
        embed = build_splinterlands_embed('alice')
        assert embed.fields[0].name.endswith('..')
        assert embed.fields[0].value.endswith('..')

    @patch('utils_games.requests.get')
    def test_stops_at_field_limit(self, mock_get):
        mock_get.return_value.json.return_value = {
            'field_%02d' % i: i for i in range(30)
        }
        embed = build_splinterlands_embed('alice')
        assert len(embed.fields) == 25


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
        assert by_name['Card count'] == '2'
        assert by_name['Elite card count'] == '1'
        assert by_name['Packs count'] == '1'
        assert by_name['Total market value'] == '$4.000'


class TestBuildRisingStarEmbed:
    def test_deprecation_notice(self):
        embed = build_rising_star_embed('carol')
        assert 'unavailable' in embed.title.lower()
        assert 'deprecated' in embed.description.lower()
        by_name = {f.name: f.value for f in embed.fields}
        assert by_name['Play Rising Star'].startswith('https://')
        assert by_name['Requested player'] == 'carol'

    def test_deprecation_without_player(self):
        embed = build_rising_star_embed()
        names = [f.name for f in embed.fields]
        assert 'Requested player' not in names
