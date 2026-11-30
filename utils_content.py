"""Helpers for Hive content search."""
import requests

from config import load_config
from utils import make_embed, md_link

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
        title=query,
        description='Sorted by **%s**' % sort)
    embed.set_author(name='HiveSearcher')
    for index, result in enumerate(results[0:10], start=1):
        title = result['title'] if result['title'] else 'Comment'
        url = 'https://peakd.com/@%s/%s' % (
            result['author'], result['permlink'])
        embed.add_field(
            name='%d. %s' % (index, title),
            value=md_link(result['author'], url),
            inline=False)
    return embed
