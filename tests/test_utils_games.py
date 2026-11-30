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
    @patch('utils_games.requests.get')
    def test_success(self, mock_get):
        mock_get.return_value.json.return_value = [{
            'name': 'carol',
            'missionego': 10,
            'totalnfts': 3,
        }]
        embed = build_rising_star_embed('carol')
        names = [f.name for f in embed.fields]
        assert 'Mission Ego' in names
        assert 'Total NFTs' in names
        assert 'Name' not in names

    @patch('utils_games.requests.get')
    def test_invalid_json(self, mock_get):
        import json as json_lib
        mock_get.return_value.json.side_effect = (
            json_lib.decoder.JSONDecodeError('err', '', 0))
        assert build_rising_star_embed('nobody') is None
