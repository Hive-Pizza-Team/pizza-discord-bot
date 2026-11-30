"""Coverage tests for extracted embed builders."""
from unittest.mock import MagicMock, patch

from utils_hive import build_rc_embed, build_witness_embed
from utils_hiveengine import (
    build_bals_embed,
    build_hewitness_embed,
    build_history_embed,
    build_orderbook_embed,
    build_pool_embed,
    build_poolrewards_embed,
    build_pools_embed,
    build_top10_embed,
)


class TestBuildWitnessEmbed:
    @patch('utils_hive.WitnessesRankedByVote')
    @patch('utils_hive.Witness')
    @patch('utils_hive.get_hive_instance')
    def test_builds_embed(self, mock_get_hive, mock_witness_cls, mock_ranked):
        hive = MagicMock()
        mock_get_hive.return_value = hive
        hive.get_config.return_value = {
            'HIVE_VIRTUAL_SCHEDULE_LAP_LENGTH2': '1000',
        }
        hive.get_witness_schedule.return_value = {
            'num_scheduled_witnesses': 21,
            'current_virtual_time': '0',
        }

        witness = MagicMock()
        witness.__getitem__.side_effect = lambda k: 'pizza.witness'
        witness.json.return_value = {
            'running_version': '1.27.0',
            'total_missed': 2,
            'virtual_scheduled_time': '100',
        }
        mock_witness_cls.return_value = witness

        w = MagicMock(is_active=True)
        w.__getitem__.side_effect = lambda k: 'pizza.witness'
        ranked = MagicMock()
        ranked.__iter__.return_value = iter([w])
        ranked.get_votes_sum.return_value = 100
        mock_ranked.return_value = ranked

        embed = build_witness_embed('Pizza.Witness')
        names = [f.name for f in embed.fields]
        assert 'Version' in names
        assert 'Missed' in names
        assert 'Rank' in names

    def _embed_with_eta(self, config, virtual_time, active_before=21):
        hive = MagicMock()
        hive.get_config.return_value = config
        hive.get_witness_schedule.return_value = {
            'num_scheduled_witnesses': 1,
            'current_virtual_time': '0',
        }
        witness = MagicMock()
        witness.__getitem__.side_effect = lambda k: 'slow.witness'
        witness.json.return_value = {
            'running_version': '1.0',
            'total_missed': 0,
            'virtual_scheduled_time': str(virtual_time),
        }
        others = []
        for _ in range(active_before):
            w = MagicMock(is_active=True)
            w.__getitem__.side_effect = lambda k: 'other'
            others.append(w)
        target = MagicMock(is_active=True)
        target.__getitem__.side_effect = lambda k: 'slow.witness'
        ranked = MagicMock()
        ranked.__iter__.return_value = iter(others + [target])
        ranked.get_votes_sum.return_value = 0
        return hive, witness, ranked

    @patch('utils_hive.WitnessesRankedByVote')
    @patch('utils_hive.Witness')
    @patch('utils_hive.get_hive_instance')
    def test_eta_days(self, mock_get_hive, mock_witness_cls, mock_ranked):
        hive, witness, ranked = self._embed_with_eta(
            {'VIRTUAL_SCHEDULE_LAP_LENGTH2': '1'}, 30000)
        mock_get_hive.return_value = hive
        mock_witness_cls.return_value = witness
        mock_ranked.return_value = ranked
        embed = build_witness_embed('slow.witness')
        eta = next(
            f for f in embed.fields
            if f.name == 'Next block')
        assert 'days' in eta.value

    @patch('utils_hive.WitnessesRankedByVote')
    @patch('utils_hive.Witness')
    @patch('utils_hive.get_hive_instance')
    def test_eta_hours(self, mock_get_hive, mock_witness_cls, mock_ranked):
        hive, witness, ranked = self._embed_with_eta(
            {'STEEM_VIRTUAL_SCHEDULE_LAP_LENGTH2': '1'}, 2000)
        mock_get_hive.return_value = hive
        mock_witness_cls.return_value = witness
        mock_ranked.return_value = ranked
        embed = build_witness_embed('slow.witness')
        eta = next(
            f for f in embed.fields
            if f.name == 'Next block')
        assert 'hours' in eta.value

    @patch('utils_hive.WitnessesRankedByVote')
    @patch('utils_hive.Witness')
    @patch('utils_hive.get_hive_instance')
    def test_eta_minutes_and_seconds(
            self, mock_get_hive, mock_witness_cls, mock_ranked):
        hive, witness, ranked = self._embed_with_eta(
            {'HIVE_VIRTUAL_SCHEDULE_LAP_LENGTH2': '1'}, 100)
        mock_get_hive.return_value = hive
        mock_witness_cls.return_value = witness
        mock_ranked.return_value = ranked
        embed = build_witness_embed('slow.witness')
        eta = next(
            f for f in embed.fields
            if f.name == 'Next block')
        assert 'minutes' in eta.value

        hive, witness, ranked = self._embed_with_eta(
            {'HIVE_VIRTUAL_SCHEDULE_LAP_LENGTH2': '1'}, 1)
        mock_get_hive.return_value = hive
        mock_witness_cls.return_value = witness
        mock_ranked.return_value = ranked
        embed = build_witness_embed('slow.witness')
        eta = next(
            f for f in embed.fields
            if f.name == 'Next block')
        assert 'seconds' in eta.value


class TestBuildRcEmbed:
    @patch('utils_hive.beem.account.Account')
    @patch('utils_hive.beem.rc.RC')
    @patch('utils_hive.get_hive_instance')
    def test_builds_embed(self, mock_get_hive, mock_rc_cls, mock_account_cls):
        rc = MagicMock()
        mock_rc_cls.return_value = rc
        rc.comment.return_value = 10
        rc.vote.return_value = 5
        rc.custom_json.return_value = 1
        rc.claim_account.return_value = 100

        acc = MagicMock()
        mock_account_cls.return_value = acc
        acc.get_rc_manabar.return_value = {
            'current_mana': 1000,
            'current_pct': 55.5,
        }

        embed = build_rc_embed('alice')
        names = [f.name for f in embed.fields]
        assert 'Votes' in names
        assert 'Custom JSON' in names


class TestBuildBalsEmbed:
    @patch('utils_hiveengine.get_wallet_balances')
    @patch('utils_hiveengine.beem.account.Account')
    @patch('utils_hiveengine.get_hive_instance')
    def test_builds_table(self, _hive, _account, mock_balances):
        mock_balances.return_value = [
            {
                'symbol': 'PIZZA',
                'balance': '10',
                'stake': '20',
                'delegationsIn': '0',
                'delegationsOut': '0',
            },
            {
                'symbol': 'ZERO',
                'balance': '0',
                'stake': '0',
                'delegationsIn': '0',
                'delegationsOut': '0',
            },
        ]
        embed = build_bals_embed('alice')
        assert 'alice' in embed.title
        assert 'PIZZA' in embed.description
        assert 'ZERO' not in embed.description


class TestBuildTop10Embed:
    @patch('utils_hiveengine.get_token_holders')
    def test_three_columns(self, mock_holders):
        mock_holders.return_value = [
            {'account': 'a', 'stake': '30', 'balance': '1'},
            {'account': 'b', 'stake': '10', 'balance': '50'},
        ]
        embed = build_top10_embed('pizza')
        names = [f.name for f in embed.fields]
        assert any('Staked' in n for n in names)
        assert any('Liquid' in n for n in names)
        assert any('Total' in n for n in names)


class TestBuildHistoryEmbed:
    @patch('utils_hiveengine.get_market_history')
    def test_formats_trades(self, mock_history):
        mock_history.return_value = [{
            'quantity': '1',
            'price': '0.5',
            'seller': 's',
            'buyer': 'b',
        }]
        embed = build_history_embed('PIZZA')
        assert 'peakd.com/@s' in embed.description
        assert '->' in embed.description


class TestBuildHewitnessEmbed:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_found(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = [{
            'account': 'pizza-engine',
            'approvalWeight': {'$numberDecimal': '9'},
            'enabled': True,
            '_id': 'skip',
        }]
        embed = build_hewitness_embed('pizza-engine')
        names = [f.name for f in embed.fields]
        assert 'Rank' in names
        assert 'Enabled' in names

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_skips_other_accounts(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = [
            {'account': 'other',
             'approvalWeight': {'$numberDecimal': '9'}},
            {'account': 'pizza-engine',
             'approvalWeight': {'$numberDecimal': '1'},
             'enabled': True},
        ]
        embed = build_hewitness_embed('pizza-engine')
        assert embed.fields[0].name == 'Rank'
        assert embed.fields[0].value == '2'

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_empty(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = []
        embed = build_hewitness_embed('missing')
        assert embed.description == 'Witness not found.'


class TestBuildPoolsEmbed:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_fields(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = [{
            'tokenPair': 'PIZZA:ONEUP',
            'shares': '12.5',
        }]
        embed = build_pools_embed('alice')
        assert embed.fields[0].name == 'PIZZA:ONEUP'

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_no_positions(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = []
        embed = build_pools_embed('alice')
        assert embed.description == 'No pool positions.'


class TestBuildPoolEmbed:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_not_found(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = []
        embed = build_pool_embed('NOPE:PAIR')
        assert embed.description == 'Pool not found.'

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_with_lps(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.side_effect = [
            [{'baseQuantity': '1', '_id': 'x', 'precision': 3,
              'creator': 'c'}],
            [{'account': 'lp1', 'shares': '9'}],
        ]
        embed = build_pool_embed('pizza:oneup')
        names = [f.name for f in embed.fields]
        assert 'Base' in names
        assert 'lp1' in names


class TestBuildPoolrewardsEmbed:
    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_not_found(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = []
        embed = build_poolrewards_embed('NOPE:PAIR')
        assert embed.description == 'Pool not found.'

    @patch('utils_hiveengine.get_hiveengine_instance')
    def test_rewards(self, mock_get_api):
        mock_api = MagicMock()
        mock_get_api.return_value = mock_api
        mock_api.find.return_value = [{
            'numTicks': 10,
            'numTicksLeft': 2,
            'lastTickTime': 0,
            'tokenBalances': [{'symbol': 'PIZZA', 'quantity': '1.5'}],
        }]
        embed = build_poolrewards_embed('PIZZA:ONEUP')
        names = [f.name for f in embed.fields]
        assert 'Payouts' in names
        assert 'PIZZA' in names


class TestBuildOrderbookEmbed:
    @patch('utils_hiveengine.get_hiveengine_market_instance')
    def test_buy(self, mock_market_fn):
        market = MagicMock()
        mock_market_fn.return_value = market
        market.get_buy_book.return_value = [
            {'account': 'buyer', 'quantity': '1', 'price': '0.2'},
        ]
        embed = build_orderbook_embed('PIZZA', 'buy')
        assert embed.description == 'Buy book'
        assert embed.fields[0].name == 'buyer'

    @patch('utils_hiveengine.get_hiveengine_market_instance')
    def test_sell(self, mock_market_fn):
        market = MagicMock()
        mock_market_fn.return_value = market
        market.get_sell_book.return_value = [
            {'account': 'seller', 'quantity': '2', 'price': '0.3'},
        ]
        embed = build_orderbook_embed('PIZZA', 'sell')
        assert embed.description == 'Sell book'

    @patch('utils_hiveengine.get_hiveengine_market_instance')
    def test_empty_book(self, mock_market_fn):
        market = MagicMock()
        mock_market_fn.return_value = market
        market.get_buy_book.return_value = []
        embed = build_orderbook_embed('PIZZA', 'buy')
        assert 'No open orders.' in embed.description
