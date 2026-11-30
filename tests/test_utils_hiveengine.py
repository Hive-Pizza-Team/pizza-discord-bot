"""Tests for utils_hiveengine.py."""
from unittest.mock import MagicMock, patch

from utils_hiveengine import (
    get_market_history,
    get_token_holders,
    get_wallet_balances,
    get_hiveengine_instance,
    get_hiveengine_market_instance,
)


class TestDefaultInstances:
    @patch('utils_hiveengine.get_hiveengine_market_instance')
    def test_market_history_uses_default_market(self, mock_market_fn):
        market = MagicMock()
        mock_market_fn.return_value = market
        market.get_trades_history.return_value = []
        assert get_market_history('PIZZA') == []
        mock_market_fn.assert_called_once()

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_wallet_balances_uses_default_api(self, mock_api_fn):
        api = MagicMock()
        mock_api_fn.return_value = api
        api.find.return_value = []
        assert get_wallet_balances('alice') == []
        mock_api_fn.assert_called_once()


class TestGetMarketHistory:
    def test_single_page(self):
        mock_market = MagicMock()
        mock_market.get_trades_history.return_value = [
            {'price': '0.01'}, {'price': '0.02'}
        ]
        result = get_market_history('PIZZA', market=mock_market)
        assert len(result) == 2
        mock_market.get_trades_history.assert_called_once_with(
            'PIZZA', limit=1000, offset=0)

    def test_multi_page(self):
        mock_market = MagicMock()
        page1 = [{'price': str(i)} for i in range(1000)]
        page2 = [{'price': '999'}]
        mock_market.get_trades_history.side_effect = [page1, page2]

        result = get_market_history('PIZZA', market=mock_market)
        assert len(result) == 1001
        assert mock_market.get_trades_history.call_count == 2

    def test_empty(self):
        mock_market = MagicMock()
        mock_market.get_trades_history.return_value = []
        result = get_market_history('PIZZA', market=mock_market)
        assert result == []


class TestGetTokenHolders:
    @patch('utils_hiveengine.Token')
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_single_page(self, mock_get_api, mock_token_cls):
        mock_token = MagicMock()
        mock_token_cls.return_value = mock_token
        mock_token.get_holder.return_value = [
            {'account': 'user1', 'balance': '100'},
            {'account': 'user2', 'balance': '200'},
        ]
        result = get_token_holders('PIZZA')
        assert len(result) == 2

    @patch('utils_hiveengine.Token')
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_multi_page(self, mock_get_api, mock_token_cls):
        mock_token = MagicMock()
        mock_token_cls.return_value = mock_token
        page1 = [{'account': f'user{i}'} for i in range(1000)]
        page2 = [{'account': 'userlast'}]
        mock_token.get_holder.side_effect = [page1, page2]

        result = get_token_holders('PIZZA')
        assert len(result) == 1001


class TestGetWalletBalances:
    def test_single_page(self):
        mock_api = MagicMock()
        mock_api.find.return_value = [
            {'symbol': 'PIZZA', 'balance': '10'},
            {'symbol': 'BEE', 'balance': '5'},
        ]
        result = get_wallet_balances('alice', api=mock_api)
        assert len(result) == 2
        mock_api.find.assert_called_once_with(
            'tokens', 'balances',
            query={'account': 'alice'}, limit=1000, offset=0)

    def test_multi_page(self):
        mock_api = MagicMock()
        page1 = [{'symbol': f'TOK{i}', 'balance': '1'} for i in range(1000)]
        page2 = [{'symbol': 'PAKX', 'balance': '42'}]
        mock_api.find.side_effect = [page1, page2]
        result = get_wallet_balances('alice', api=mock_api)
        assert len(result) == 1001
        assert result[-1]['symbol'] == 'PAKX'

    def test_single_result_dict_unwrap(self):
        """Api.find() returns a dict when there is exactly one result."""
        mock_api = MagicMock()
        mock_api.find.return_value = {'symbol': 'PAKX', 'balance': '42'}
        result = get_wallet_balances('alice', api=mock_api)
        assert len(result) == 1
        assert result[0]['symbol'] == 'PAKX'

    def test_last_page_single_dict_unwrap(self):
        """Last page has 1 result; Api.find() returns a dict."""
        mock_api = MagicMock()
        page1 = [{'symbol': f'TOK{i}', 'balance': '1'} for i in range(1000)]
        page2 = {'symbol': 'PAKX', 'balance': '42'}  # dict, not list
        mock_api.find.side_effect = [page1, page2]
        result = get_wallet_balances('alice', api=mock_api)
        assert len(result) == 1001
        assert result[-1]['symbol'] == 'PAKX'

    def test_empty_wallet(self):
        mock_api = MagicMock()
        mock_api.find.return_value = []
        result = get_wallet_balances('newaccount', api=mock_api)
        assert result == []


class TestGetInstances:
    def test_hiveengine_instance(self):
        assert get_hiveengine_instance() is not None

    def test_market_instance(self):
        assert get_hiveengine_market_instance() is not None


class TestGetHeTokenBalance:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_empty(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find_one.return_value = None
        from utils_hiveengine import get_he_token_balance
        result = get_he_token_balance('alice', 'PIZZA')
        assert result == {
            'balance': 0, 'staked': 0,
            'delegation_in': 0, 'delegation_out': 0,
        }

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_values(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find_one.return_value = [{
            'balance': '10.5',
            'stake': '20',
            'delegationsIn': '1',
            'delegationsOut': '2',
        }]
        from utils_hiveengine import get_he_token_balance
        result = get_he_token_balance('alice', 'PIZZA')
        assert result['balance'] == 10.5
        assert result['staked'] == 20.0
        assert result['delegation_in'] == 1.0
        assert result['delegation_out'] == 2.0


class TestGetHeWitnessRank:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_rank(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = [
            {'account': 'a', 'approvalWeight': {'$numberDecimal': '3'}},
            {'account': 'pizza-engine',
             'approvalWeight': {'$numberDecimal': '1'}},
        ]
        from utils_hiveengine import get_he_witness_rank
        assert get_he_witness_rank('pizza-engine') == 2

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_missing(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = []
        from utils_hiveengine import get_he_witness_rank
        assert get_he_witness_rank('nobody') is None


class TestBuildTokenomicsEmbed:
    @patch('utils_hiveengine.get_token_holders')
    def test_counts(self, mock_holders):
        mock_holders.return_value = [
            {'balance': '0', 'stake': '0'},
            {'balance': '25', 'stake': '0'},
            {'balance': '0', 'stake': '250'},
            {'balance': '1500', 'stake': '0'},
        ]
        from utils_hiveengine import build_tokenomics_embed
        embed = build_tokenomics_embed('pizza')
        assert 'PIZZA' in embed.title
        assert '0003 wallets hold >' in embed.description
