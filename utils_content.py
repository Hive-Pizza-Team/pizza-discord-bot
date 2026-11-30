"""Helpers for Hive content search."""
import requests

from config import load_config
from utils import make_embed

HIVESEARCHER_URL = 'https://api.hivesearcher.com/search'


def build_search_embed(query: str, sort: str = 'relevance'):
    """Search HiveSearcher and return an embed of the first 10 hits."""
    cfg = load_config()
    response = requests.post(
        HIVESEARCHER_URL,
        json={"q": query, "sort": sort},
        headers={'Authorization': cfg.hivesearcher_api_key},
        timeout=10,
    ).json()
    results = response['results']

    embed = make_embed(
        title='Hive Content Search Results from HiveSearcher',
        description='Showing 10 results for %s, sorted by %s\n'
                    % (query, sort))
    for index, result in enumerate(results[0:10]):
        message = 'by %s. <https://peakd.com/@%s/%s>\n' % (
            result['author'], result['author'], result['permlink'])
        title = result['title'] if result['title'] else 'Comment'
        embed.add_field(
            name='%d. %s' % (index, title),
            value=message,
            inline=False)
    return embed
