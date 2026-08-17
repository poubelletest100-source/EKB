"""Client HTTP commun à toute la pipeline."""
from __future__ import annotations

from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import config


def build_session(proxies: Optional[dict] = None) -> requests.Session:
    """Construit une Session requests robuste et réutilisable."""
    session = requests.Session()
    session.headers.update(config.HTTP_HEADERS)

    retry = Retry(
        total=config.HTTP_MAX_RETRIES,
        connect=config.HTTP_MAX_RETRIES,
        read=config.HTTP_MAX_RETRIES,
        status=config.HTTP_MAX_RETRIES,
        backoff_factor=config.HTTP_BACKOFF_FACTOR,
        status_forcelist=tuple(
            dict.fromkeys(
                (*config.HTTP_RETRY_STATUS, 202)
            )
        ),
        allowed_methods=frozenset({"GET", "HEAD"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )

    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=20,
        pool_maxsize=20,
    )
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    # Requests continuera également à respecter HTTP_PROXY / HTTPS_PROXY
    # définis dans l'environnement Windows.
    session.trust_env = True

    effective_proxies = proxies if proxies is not None else config.PROXIES
    if effective_proxies:
        session.proxies.update(effective_proxies)

    if config.HTTP_CA_BUNDLE:
        session.verify = config.HTTP_CA_BUNDLE
    else:
        session.verify = config.HTTP_VERIFY_SSL

    return session


def get(
    url: str,
    *,
    session: Optional[requests.Session] = None,
    timeout=None,
    **kwargs,
) -> requests.Response:
    """GET standardisé."""
    own_session = session is None
    session = session or build_session()
    try:
        response = session.get(
            url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            **kwargs,
        )
        response.raise_for_status()
        return response
    finally:
        if own_session:
            session.close()
