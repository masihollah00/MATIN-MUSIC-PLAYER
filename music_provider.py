import aiohttp


class JamendoProvider:
    """Search and stream tracks that allow broad Creative Commons reuse."""

    API_URL = "https://api.jamendo.com/v3.0/tracks/"

    def __init__(self, client_id: str):
        self.client_id = client_id.strip()

    @staticmethod
    def _redistributable_license(url: str) -> bool:
        value = (url or "").lower()
        # Exclude non-commercial and no-derivatives licenses. Keep only
        # attribution licenses suitable for redistribution with attribution.
        return (
            "creativecommons.org/licenses/by/" in value
            or "creativecommons.org/licenses/by-sa/" in value
        )

    async def search(self, query: str, limit: int = 5) -> list[dict]:
        if not self.client_id:
            raise RuntimeError("JAMENDO_CLIENT_ID تنظیم نشده است.")
        params = {
            "client_id": self.client_id,
            "format": "json",
            "limit": str(max(1, min(limit, 10))),
            "search": query,
            "audioformat": "mp32",
            "include": "licenses",
            "ccnc": "false",
            "ccnd": "false",
        }
        timeout = aiohttp.ClientTimeout(total=18)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(self.API_URL, params=params) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

        headers = payload.get("headers", {})
        if headers.get("status") != "success":
            raise RuntimeError(headers.get("error_message") or "خطا در سرویس جست‌وجوی موسیقی")

        results = []
        for item in payload.get("results", []):
            license_url = item.get("license_ccurl", "")
            audio_url = item.get("audio", "")
            if not audio_url or not self._redistributable_license(license_url):
                continue
            results.append({
                "id": str(item.get("id", "")),
                "title": str(item.get("name", "بدون عنوان"))[:180],
                "artist": str(item.get("artist_name", "هنرمند نامشخص"))[:120],
                "duration": int(item.get("duration") or 0),
                "audio": audio_url,
                "license": license_url,
                "url": item.get("shareurl") or item.get("shorturl") or "https://www.jamendo.com/",
            })
        return results
