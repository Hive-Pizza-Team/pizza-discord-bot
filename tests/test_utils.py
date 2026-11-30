"""Tests for utils.py."""
from unittest.mock import MagicMock, patch

from utils import (
    determine_native_token,
    get_coin_price,
    get_hive_internal_hbd_price,
    get_token_price_he_cg,
    make_embed,
    normalize_ticker,
    BRAND_COLOR,
    FOOTER_TEXT,
    FOOTER_ICON,
    GUILD_DEFAULT_SYMBOLS,
)


# ---------------------------------------------------------------------------
# make_embed
# ---------------------------------------------------------------------------

class TestMakeEmbed:
    def test_default_color_and_footer(self):
        embed = make_embed(title='Test', description='desc')
        assert embed.title == 'Test'
        assert embed.description == 'desc'
        assert embed.color.value == BRAND_COLOR
        assert embed.footer.text == FOOTER_TEXT
        assert embed.footer.icon_url == FOOTER_ICON

    def test_custom_color(self):
        embed = make_embed(title='X', color=0xFF0000)
        assert embed.color.value == 0xFF0000

    def test_empty_defaults(self):
        embed = make_embed()
        assert embed.title == ''
        assert embed.description == ''
        assert embed.footer.text == FOOTER_TEXT


# ---------------------------------------------------------------------------
# determine_native_token
# ---------------------------------------------------------------------------

class TestDetermineNativeToken:
    HIVE_BLOCKCHAIN = 689265414714163208
    RISING_STAR = 687226016128696341
    THE_CARTEL = 975747909029093417
    HIVE_PIZZA = 818372276516683796

    def _make_ctx(
            self, guild_id=None, guild_name=None, use_guild_object=False):
        ctx = MagicMock()
        if use_guild_object:
            ctx.guild_id = None
            if guild_id is None:
                ctx.guild = None
            else:
                ctx.guild.id = guild_id
                ctx.guild.name = guild_name
        else:
            ctx.guild_id = guild_id
            if guild_id is None:
                ctx.guild = None
            else:
                ctx.guild.id = guild_id
                ctx.guild.name = guild_name
        return ctx

    def test_no_guild(self):
        ctx = self._make_ctx(None)
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_guild_id_from_guild_object(self):
        ctx = self._make_ctx(
            self.HIVE_BLOCKCHAIN, 'Hive Blockchain',
            use_guild_object=True)
        assert determine_native_token(ctx, 'PIZZA') == 'HIVE'

    def test_missing_guild_object(self):
        ctx = self._make_ctx(use_guild_object=True)
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_hive_blockchain_renamed(self):
        ctx = self._make_ctx(self.HIVE_BLOCKCHAIN, 'Hive Blockchain')
        assert determine_native_token(ctx, 'PIZZA') == 'HIVE'

    def test_old_hive_name_on_another_server(self):
        ctx = self._make_ctx(1, 'Hive')
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_hive_pizza_uses_default(self):
        ctx = self._make_ctx(self.HIVE_PIZZA, 'Hive Pizza | MOONSiege.com')
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_rising_star(self):
        ctx = self._make_ctx(self.RISING_STAR, 'Something Else')
        assert determine_native_token(ctx, 'PIZZA') == 'STARBITS'

    def test_the_cartel(self):
        ctx = self._make_ctx(self.THE_CARTEL, 'Renamed Cartel')
        assert determine_native_token(ctx, 'PIZZA') == 'ONEUP'

    def test_unknown_guild(self):
        ctx = self._make_ctx(42, 'Some Other Server')
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_invalid_guild_id(self):
        ctx = self._make_ctx('not-a-guild')
        assert determine_native_token(ctx, 'PIZZA') == 'PIZZA'

    def test_map_covers_known_symbols(self):
        assert GUILD_DEFAULT_SYMBOLS[self.HIVE_BLOCKCHAIN] == 'HIVE'
        assert GUILD_DEFAULT_SYMBOLS[self.RISING_STAR] == 'STARBITS'
        assert GUILD_DEFAULT_SYMBOLS[self.THE_CARTEL] == 'ONEUP'


# ---------------------------------------------------------------------------
# get_coin_price
# ---------------------------------------------------------------------------

class TestGetCoinPrice:
    @patch('utils.CoinGeckoAPI')
    def test_success(self, mock_cg_cls):
        mock_cg = MagicMock()
        mock_cg_cls.return_value = mock_cg
        mock_cg.get_price.return_value = {
            'hive': {
                'usd': 0.35,
                'usd_24h_change': 2.5,
                'usd_24h_vol': 1000000,
            }
        }
        price, change, vol = get_coin_price('hive')
        assert price == 0.35
        assert change == 2.5
        assert vol == 1000000

    @patch('utils.CoinGeckoAPI')
    def test_coin_not_in_response(self, mock_cg_cls):
        mock_cg = MagicMock()
        mock_cg_cls.return_value = mock_cg
        mock_cg.get_price.return_value = {}
        result = get_coin_price('fakecoin')
        assert result == (-1, -1, -1)

    @patch('utils.CoinGeckoAPI')
    def test_usd_not_in_subresponse(self, mock_cg_cls):
        mock_cg = MagicMock()
        mock_cg_cls.return_value = mock_cg
        mock_cg.get_price.return_value = {'hive': {}}
        result = get_coin_price('hive')
        assert result == (-1, -1, -1)

    @patch('utils.CoinGeckoAPI')
    def test_unbound_local_error(self, mock_cg_cls):
        mock_cg = MagicMock()
        mock_cg_cls.return_value = mock_cg
        mock_cg.get_price.side_effect = UnboundLocalError
        result = get_coin_price('hive')
        assert result == (-1, -1, -1)

    @patch('utils.CoinGeckoAPI')
    def test_default_coin_is_hive(self, mock_cg_cls):
        mock_cg = MagicMock()
        mock_cg_cls.return_value = mock_cg
        mock_cg.get_price.return_value = {
            'hive': {'usd': 0.30, 'usd_24h_change': 1.0, 'usd_24h_vol': 500000}
        }
        price, _, _ = get_coin_price()
        assert price == 0.30
        mock_cg.get_price.assert_called_once_with(
            ids='hive', vs_currencies='usd',
            include_24hr_change='true', include_24hr_vol='true')


# ---------------------------------------------------------------------------
# get_hive_internal_hbd_price
# ---------------------------------------------------------------------------

class TestGetHiveInternalHbdPrice:
    @patch('utils.get_hive_instance')
    def test_success(self, mock_get_hive):
        mock_hive = MagicMock()
        mock_get_hive.return_value = mock_hive
        mock_hive.get_median_price.return_value = 0.35

        mock_market = MagicMock()
        # ~2.857 HIVE per HBD
        mock_market.ticker.return_value = {'latest': 2.857}

        with patch('beem.market.Market', return_value=mock_market):
            result = get_hive_internal_hbd_price()

        assert result is not None
        assert result['hbd_hive_price'] == 2.857
        assert result['feed_price'] == 0.35

    @patch('utils.get_hive_instance')
    def test_exception_returns_none(self, mock_get_hive):
        mock_get_hive.side_effect = Exception('node down')
        result = get_hive_internal_hbd_price()
        assert result is None


# ---------------------------------------------------------------------------
# normalize_ticker
# ---------------------------------------------------------------------------

class TestNormalizeTicker:
    def test_double_leading_dollar(self):
        assert normalize_ticker('$$HIVE') == 'HIVE'

    def test_single_leading_dollar(self):
        assert normalize_ticker('$HIVE') == 'HIVE'

    def test_no_dollar(self):
        assert normalize_ticker('HIVE') == 'HIVE'

    def test_whitespace_and_dollars(self):
        assert normalize_ticker(' $$hive ') == 'hive'

    def test_trailing_dollar_preserved(self):
        assert normalize_ticker('HIVE$') == 'HIVE$'


# ---------------------------------------------------------------------------
# get_token_price_he_cg — coin alias mapping
# ---------------------------------------------------------------------------

class TestGetTokenPriceHeCgAliases:
    """Verify coin shorthand aliases resolve via CoinGecko."""

    def _patch_token_not_found(self):
        import hiveengine.exceptions
        return patch(
            'utils.Token',
            side_effect=hiveengine.exceptions.TokenDoesNotExists)

    @patch('utils.get_coin_price')
    def test_eth_alias(self, mock_price):
        mock_price.return_value = (3000.0, 1.0, 9999999)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('ETH')
        assert 'ETHEREUM' in embed.title.upper()

    @patch('utils.get_coin_price')
    def test_btc_alias(self, mock_price):
        mock_price.return_value = (60000.0, 0.5, 99999999)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('BTC')
        assert 'BITCOIN' in embed.title.upper()

    @patch('utils.get_coin_price')
    def test_hbd_alias(self, mock_price):
        mock_price.return_value = (0.99, 0.1, 50000)
        with self._patch_token_not_found(), \
             patch('utils.get_hive_internal_hbd_price', return_value=None):
            embed = get_token_price_he_cg('HBD')
        assert 'HIVE_DOLLAR' in embed.title.upper()

    @patch('utils.get_coin_price')
    def test_matic_alias(self, mock_price):
        mock_price.return_value = (0.80, -1.0, 300000)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('matic')
        assert 'MATIC-NETWORK' in embed.title.upper()

    @patch('utils.get_coin_price')
    def test_polygon_alias(self, mock_price):
        mock_price.return_value = (0.80, -1.0, 300000)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('polygon')
        assert 'MATIC-NETWORK' in embed.title.upper()

    @patch('utils.get_coin_price')
    def test_cro_alias(self, mock_price):
        mock_price.return_value = (0.10, 0.2, 100000)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('cro')
        assert 'CRYPTO-COM-CHAIN' in embed.title.upper()


# ---------------------------------------------------------------------------
# get_token_price_he_cg — CoinGecko path
# ---------------------------------------------------------------------------

class TestGetTokenPriceCoinGecko:
    def _patch_token_not_found(self):
        import hiveengine.exceptions
        return patch(
            'utils.Token',
            side_effect=hiveengine.exceptions.TokenDoesNotExists)

    @patch('utils.get_coin_price')
    def test_coingecko_embed_fields(self, mock_price):
        mock_price.return_value = (0.35, 2.5, 1000000)
        embed = get_token_price_he_cg('hive')
        assert 'CoinGecko' in embed.title
        assert '$0.35000' in embed.description

    @patch('utils.get_coin_price')
    def test_strips_leading_dollars_before_lookup(self, mock_price):
        mock_price.return_value = (0.35, 2.5, 1000000)
        for raw in ('$$HIVE', '$HIVE', 'HIVE', ' $$hive '):
            mock_price.reset_mock()
            embed = get_token_price_he_cg(raw)
            mock_price.assert_called_with('hive')
            assert embed.title == 'CoinGecko market info for $HIVE'

    @patch('utils.get_coin_price')
    def test_coin_not_found(self, mock_price):
        mock_price.return_value = (-1, -1, -1)
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('fakecoin')
        assert 'Failed to find' in embed.description

    @patch('utils.get_hive_internal_hbd_price')
    @patch('utils.get_coin_price')
    def test_hbd_includes_internal_market(self, mock_price, mock_internal):
        mock_price.return_value = (0.99, 0.1, 50000)
        mock_internal.return_value = {
            'hbd_hive_price': 2.857,
            'feed_price': 0.35,
        }
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('HBD')
        field_names = [f.name for f in embed.fields]
        assert 'Hive Internal Market' in field_names
        internal_field = next(
            f for f in embed.fields
            if f.name == 'Hive Internal Market')
        assert 'HBD price' in internal_field.value

    @patch('utils.get_hive_internal_hbd_price')
    @patch('utils.get_coin_price')
    def test_hbd_no_internal_when_none(self, mock_price, mock_internal):
        mock_price.return_value = (0.99, 0.1, 50000)
        mock_internal.return_value = None
        with self._patch_token_not_found():
            embed = get_token_price_he_cg('HBD')
        field_names = [f.name for f in embed.fields]
        assert 'Hive Internal Market' not in field_names


# ---------------------------------------------------------------------------
# get_token_price_he_cg — Hive-Engine path
# ---------------------------------------------------------------------------

class TestGetTokenPriceHiveEngine:
    @patch('utils.requests.get')
    @patch('utils.get_hiveengine_market_instance')
    @patch('utils.get_market_history')
    @patch('utils.get_coin_price')
    @patch('utils.Token')
    def test_hiveengine_token(self, mock_token, mock_price, mock_history,
                              mock_market, mock_requests):
        mock_token.return_value = MagicMock()  # Token exists
        mock_price.return_value = (0.35, 2.5, 1000000)
        mock_history.return_value = [{'price': '0.005'}]
        market = mock_market.return_value
        market.get_sell_book.return_value = [{'price': '0.006'}]
        market.get_buy_book.return_value = [{'price': '0.004'}]
        mock_requests.return_value.json.return_value = [
            {'volumeToken': '1000', 'symbol': 'PIZZA', 'volumeHive': '500'}
        ]

        embed = get_token_price_he_cg('PIZZA')
        assert 'Hive-Engine' in embed.title
        field_names = [f.name for f in embed.fields]
        assert 'Last' in field_names
        assert 'Ask' in field_names
        assert 'Bid' in field_names
        assert 'Today Volume' in field_names
