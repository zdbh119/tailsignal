"""CoinGecko data client: Analyst (pro) primary, keyless GeckoTerminal fallback, mock offline."""
import json, os, urllib.request, urllib.error

PRO = "https://pro-api.coingecko.com/api/v3"
DEMO = "https://api.coingecko.com/api/v3"
GT = "https://api.geckoterminal.com/api/v2"  # CoinGecko's onchain DEX data, keyless

class CoinGeckoClient:
    def __init__(self, api_key=None, tier=None):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "")
        self.tier = tier or os.environ.get("COINGECKO_API_TIER", "pro" if self.api_key else "keyless")
        self.trail = []  # endpoint audit trail

    def _get(self, url, headers=None):
        req = urllib.request.Request(url, headers={"accept": "application/json", **(headers or {})})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())

    def pools(self, kind="trending_pools", page=1):
        """Solana DEX pools: kind = trending_pools | new_pools."""
        if self.api_key:
            base = PRO if self.tier == "pro" else DEMO
            hdr = {"x-cg-pro-api-key": self.api_key} if self.tier == "pro" else {"x-cg-demo-api-key": self.api_key}
            url = f"{base}/onchain/networks/solana/{kind}?page={page}"
            self.trail.append(url)
            try:
                return self._get(url, hdr)["data"], f"CoinGecko {self.tier} API"
            except urllib.error.HTTPError as e:
                self.trail.append(f"fallback after HTTP {e.code}")
        url = f"{GT}/networks/solana/{kind}?page={page}"
        self.trail.append(url)
        return self._get(url)["data"], "GeckoTerminal (CoinGecko onchain, keyless)"

    def token_info(self, mint):
        if self.api_key:
            base = PRO if self.tier == "pro" else DEMO
            hdr = {"x-cg-pro-api-key": self.api_key} if self.tier == "pro" else {"x-cg-demo-api-key": self.api_key}
            url = f"{base}/onchain/networks/solana/tokens/{mint}/info"
            self.trail.append(url)
            try:
                return self._get(url, hdr)["data"]["attributes"]
            except Exception:
                pass
        url = f"{GT}/networks/solana/tokens/{mint}/info"
        self.trail.append(url)
        try:
            return self._get(url)["data"]["attributes"]
        except Exception:
            return {}
