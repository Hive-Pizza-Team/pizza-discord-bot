"""Tests for newly extracted utils_hive helpers."""
from unittest.mock import MagicMock, patch

from utils_hive import (
    get_account_rc_pct,
    get_hive_wallet_balances,
    get_hive_witness_active_rank,
    get_latest_blog_link,
)
from utils import build_balance_embed


class TestGetHiveWalletBalances:
    @patch('utils_hive.get_hive_power_delegations', return_value=5.0)
    @patch('utils_hive.beem.account.Account')
    def test_computes_balances(self, mock_account_cls, _mock_deleg):
        mock_acc = MagicMock()
        mock_account_cls.return_value = mock_acc
        mock_acc.available_balances = [10.0]
        mock_acc.get_token_power.side_effect = [20.0, 30.0]
        # only_own_vests=True -> 20; full power -> 30
        # delegation_in = 30 + 5 - 20 = 15

        result = get_hive_wallet_balances('alice')
        assert result['balance'] == 10.0
        assert result['staked'] == 20.0
        assert result['delegation_out'] == 5.0
        assert result['delegation_in'] == 15.0


class TestGetAccountRcPct:
    @patch('utils_hive.get_hive_instance')
    @patch('utils_hive.beem.account.Account')
    def test_returns_pct(self, mock_account_cls, mock_get_hive):
        mock_acc = MagicMock()
        mock_account_cls.return_value = mock_acc
        mock_acc.get_rc_manabar.return_value = {'current_pct': 87.5}
        assert get_account_rc_pct('alice') == 87.5


class TestGetHiveWitnessActiveRank:
    @patch('utils_hive.get_hive_instance')
    @patch('utils_hive.WitnessesRankedByVote')
    def test_counts_active_rank(self, mock_ranked, _mock_hive):
        w1 = MagicMock(is_active=True)
        w1.__getitem__ = lambda self, k: 'other'
        w2 = MagicMock(is_active=True)
        w2.__getitem__ = lambda self, k: 'pizza.witness'
        w3 = MagicMock(is_active=False)
        w3.__getitem__ = lambda self, k: 'inactive'
        mock_ranked.return_value = [w1, w2, w3]

        assert get_hive_witness_active_rank('pizza.witness') == 2


class TestGetLatestBlogLink:
    @patch('utils_hive.beem.account.Account')
    def test_found(self, mock_account_cls):
        mock_acc = MagicMock()
        mock_account_cls.return_value = mock_acc
        mock_acc.get_blog.return_value = [{
            'author': 'hive.pizza',
            'permlink': 'hello',
        }]
        result = get_latest_blog_link('hive.pizza')
        assert 'peakd.com/@hive.pizza/hello' in result

    @patch('utils_hive.beem.account.Account')
    def test_not_found(self, mock_account_cls):
        mock_acc = MagicMock()
        mock_account_cls.return_value = mock_acc
        mock_acc.get_blog.return_value = [None]
        assert get_latest_blog_link('missing') == 'Blog not found'


class TestBuildBalanceEmbed:
    def test_includes_total(self):
        embed = build_balance_embed('alice', 'PIZZA', {
            'balance': 10,
            'staked': 20,
            'delegation_in': 5,
            'delegation_out': 2,
        })
        by_name = {f.name: f.value for f in embed.fields}
        assert by_name['Liquid'] == '10.000'
        assert by_name['Total'] == '33.000'
        assert '33.000' in embed.description
        assert 'Incoming' in by_name
        assert 'Outgoing' in by_name
