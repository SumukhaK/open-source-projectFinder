import math
import secrets
import time
from email.utils import parsedate_to_datetime

import httpx
from app.core.config import Settings


class ProviderError(Exception):
    def __init__(self, retry_after=None):
        super().__init__()
        # Whole seconds GitHub asked callers to wait, when its rate-limit signals say so.
        self.retry_after = retry_after


class GitHubProvider:
    def __init__(
        self,
        client_id,
        secret,
        callback,
        transport=None,
        sleep=time.sleep,
        settings=None,
    ):
        self.client_id, self.secret, self.callback = client_id, secret, callback
        self.transport, self.sleep = transport, sleep
        self.settings = settings or Settings(_env_file=None)

    def exchange(self, code, verifier):
        # A timeout may occur after GitHub consumes the code. Restart login instead of replaying it.
        try:
            with httpx.Client(
                transport=self.transport,
                timeout=self.settings.github_timeout,
                follow_redirects=False,
            ) as client:
                response = client.post(
                    "https://github.com/login/oauth/access_token",
                    headers={"Accept": "application/json"},
                    data={
                        "client_id": self.client_id,
                        "client_secret": self.secret,
                        "code": code,
                        "redirect_uri": self.callback,
                        "code_verifier": verifier,
                    },
                )
                response.raise_for_status()
                data = response.json()
                if (
                    not isinstance(data, dict)
                    or not isinstance(data.get("access_token"), str)
                    or not data["access_token"]
                    or data.get("error")
                ):
                    raise ProviderError()
                return data
        except (httpx.HTTPError, ValueError) as error:
            raise ProviderError() from error

    def user(self, token):
        data = self.read(token, "/user")
        if (
            not isinstance(data, dict)
            or type(data.get("id")) is not int
            or not isinstance(data.get("login"), str)
        ):
            raise ProviderError()
        return data

    def read(
        self,
        token,
        path,
        params=None,
        raw=False,
        optional=False,
        max_response_bytes=None,
    ):
        limit = (
            self.settings.max_github_response
            if max_response_bytes is None
            else max_response_bytes
        )
        with httpx.Client(
            transport=self.transport,
            timeout=self.settings.github_timeout,
            follow_redirects=False,
        ) as client:
            for attempt in range(self.settings.github_attempts):
                response = None
                try:
                    response = client.get(
                        "https://api.github.com" + path,
                        params=params,
                        headers={
                            "Authorization": "Bearer " + token,
                            "Accept": "application/vnd.github.raw+json"
                            if raw
                            else "application/vnd.github+json",
                            "X-GitHub-Api-Version": "2022-11-28",
                        },
                    )
                    if response.status_code == 404:
                        if optional:
                            return None
                        raise ProviderError()
                    if response.status_code == 200:
                        if len(response.content) > limit:
                            raise ProviderError()
                        return response.text if raw else response.json()
                    retryable = response.status_code in (429, 500, 502, 503, 504) or (
                        response.status_code == 403
                        and (
                            "Retry-After" in response.headers
                            or response.headers.get("X-RateLimit-Remaining") == "0"
                        )
                    )
                    if not retryable:
                        raise ProviderError()
                except (httpx.TimeoutException, httpx.NetworkError):
                    pass
                except (ValueError, httpx.HTTPError) as error:
                    raise ProviderError() from error
                if attempt == self.settings.github_attempts - 1:
                    raise ProviderError()
                requested_wait = False
                delay = (
                    self.settings.retry_base_delay * (2**attempt)
                    + secrets.randbelow(1001) / 1000 * self.settings.retry_jitter
                )
                if response is not None:
                    retry_after = response.headers.get("Retry-After")
                    reset = (
                        response.headers.get("X-RateLimit-Reset")
                        if response.headers.get("X-RateLimit-Remaining") == "0"
                        else None
                    )
                    if (
                        response.status_code in (403, 429)
                        and not retry_after
                        and not reset
                    ):
                        # GitHub requires at least a minute without usable rate-limit headers.
                        raise ProviderError(retry_after=60)
                    try:
                        if retry_after:
                            try:
                                requested = float(retry_after)
                            except ValueError:
                                requested = (
                                    parsedate_to_datetime(retry_after).timestamp()
                                    - time.time()
                                )
                            delay = max(delay, requested)
                        if reset:
                            delay = max(delay, float(reset) - time.time())
                        requested_wait = bool(retry_after or reset)
                    except (ValueError, TypeError, OverflowError):
                        raise ProviderError() from None
                if delay > self.settings.retry_max_delay:
                    raise ProviderError(math.ceil(delay) if requested_wait else None)
                self.sleep(delay)
        raise ProviderError()
