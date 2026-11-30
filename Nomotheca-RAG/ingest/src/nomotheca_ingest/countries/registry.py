"""Country adapter registry used by the pipeline and user interfaces."""

from __future__ import annotations

from nomotheca_ingest.core.ir import ContributedKinds
from nomotheca_ingest.countries.base import CountryAdapter, UrlSource
from nomotheca_ingest.countries.ee.adapter import EeAdapter
from nomotheca_ingest.countries.es.adapter import EsAdapter
from nomotheca_ingest.countries.fi.adapter import FiAdapter
from nomotheca_ingest.countries.fr.adapter import FrAdapter
from nomotheca_ingest.countries.ie.adapter import IeAdapter
from nomotheca_ingest.countries.it.adapter import ItAdapter
from nomotheca_ingest.countries.lt.adapter import LtAdapter
from nomotheca_ingest.countries.nl.adapter import NlAdapter

_ADAPTERS: dict[str, type[CountryAdapter]] = {
    "EE": EeAdapter,
    "ES": EsAdapter,
    "FI": FiAdapter,
    "FR": FrAdapter,
    "IE": IeAdapter,
    "IT": ItAdapter,
    "LT": LtAdapter,
    "NL": NlAdapter,
}


def url_sources() -> dict[str, UrlSource]:
    """Every registered adapter's official-portal descriptor, by jurisdiction.

    What the contributed-document router reads to recognise a URL. An adapter
    with no `url_source` simply never claims one.
    """
    return {
        code: adapter_type.url_source for code, adapter_type in _ADAPTERS.items() if adapter_type.url_source is not None
    }


def contributed_kinds() -> dict[str, ContributedKinds]:
    """Each adapter's contributed-document kinds, by jurisdiction (those that declare any)."""
    return {
        code: adapter_type.contributed_kinds
        for code, adapter_type in _ADAPTERS.items()
        if adapter_type.contributed_kinds
    }


def jurisdictions() -> list[str]:
    """Every jurisdiction with an adapter, sorted."""
    return sorted(_ADAPTERS)


def get_adapter(jurisdiction: str) -> CountryAdapter:
    """Return the adapter implementation for a jurisdiction code."""
    try:
        adapter_type = _ADAPTERS[jurisdiction.upper()]
    except KeyError as exc:
        supported = ", ".join(sorted(_ADAPTERS))
        msg = f"Unsupported jurisdiction {jurisdiction!r}. Supported: {supported}"
        raise ValueError(msg) from exc
    return adapter_type()
