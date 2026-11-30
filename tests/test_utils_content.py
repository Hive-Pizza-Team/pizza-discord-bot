"""Tests for links, status, and search embed builders."""
from unittest.mock import patch

from utils import build_links_embed
from utils_content import build_search_embed
from utils_hive import build_status_embed


class TestBuildLinksEmbed:
    def test_referral_fields(self):
        embed = build_links_embed()
        assert 'Hive Signup (1)' in embed.description
        assert 'Terracore' in embed.description
        assert 'https://hive.pizza/terracore' in embed.description


class TestBuildSearchEmbed:
    @patch('utils_content.requests.post')
    @patch('utils_content.load_config')
    def test_posts_and_comments(self, mock_cfg, mock_post):
        mock_cfg.return_value.hivesearcher_api_key = 'key'
        mock_post.return_value.json.return_value = {
            'results': [
                {
                    'title': 'Hello',
                    'author': 'alice',
                    'permlink': 'hello',
                },
                {
                    'title': '',
                    'author': 'bob',
                    'permlink': 're-hello',
                },
            ],
        }
        embed = build_search_embed('pizza', 'relevance')
        names = [f.name for f in embed.fields]
        assert names[0].startswith('1. Hello')
        assert names[1].startswith('2. Comment')
        assert 'peakd.com/@alice/hello' in embed.fields[0].value
        mock_post.assert_called_once()
        assert mock_post.call_args.kwargs['headers'] == {
            'Authorization': 'key',
        }


class TestBuildStatusEmbed:
    @patch('utils_hiveengine.get_he_witness_rank', return_value=4)
    @patch('utils_hive.get_hive_witness_active_rank', return_value=30)
    @patch('utils_hive.get_account_rc_pct', return_value=80.0)
    def test_ranks(self, _rc, _hive_rank, _he_rank):
        embed = build_status_embed('PizzaBot', 3)
        by_name = {f.name: f.value for f in embed.fields}
        assert '3' in embed.description
        assert embed.author.name == 'PizzaBot'
        assert 'active rank 30' in by_name['pizza.witness']
        assert 'rank 4' in by_name['pizza-engine']

    @patch('utils_hiveengine.get_he_witness_rank', return_value=None)
    @patch('utils_hive.get_hive_witness_active_rank', return_value=1)
    @patch('utils_hive.get_account_rc_pct', return_value=10.0)
    def test_missing_he_rank(self, _rc, _hive_rank, _he_rank):
        embed = build_status_embed('PizzaBot', 1)
        by_name = {f.name: f.value for f in embed.fields}
        assert by_name['pizza-engine'].startswith('10%')
