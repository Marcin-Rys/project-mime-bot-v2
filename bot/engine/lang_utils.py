import json
import logging
from pathlib import Path
from typing import Any

import asyncpg

log = logging.getLogger("mime_bot.lang_utils")

class LanguageManager:
    def __init__(self, default_language: str = "en") -> None:
        self.default_language = default_language        # "en" - global fallback, loaded from json file.
        self._base: dict[str, dict[str, str]] = {}      #{"pl": {"key":"value"} - loaded from json files.
        self._guild_cache: dict[int, dict[str, Any]] = {} 
        self._user_pref_cache: dict[int, dict[str, Any]] = {}        #{guild_id: {"lang": "changed_language", "overrides": {key: value}}} loaded from database on demand and cached

    def load_from_directory(self, lang_dir: Path) -> None:
        # Loading language files at bot startup from .json. For each file, "lang_code" - file name without extension, self._base[lang_code] - content of json(flat dict)
        loaded = 0
        if not lang_dir.exists():
            log.warning("Language directory does not exist: %s", lang_dir)
            return
        for file_path in sorted(lang_dir.glob("*.json")):
            lang_code = file_path.stem
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("JSON root must be an object")
                
                normalized: dict[str, str] = {}
                for key, value in data.items():
                    if isinstance(key, str):
                        normalized[key] = str(value)
                
                self._base[lang_code] = normalized
                loaded += 1
            except Exception as e:
                log.error(f"Failed to load language file {file_path}: {e}")
        log.info("Loaded %d language file(s)", loaded)

    def invalidate_guild_cache(self, guild_id: int) -> None:
        # Clearing cache after language keys update for specific guild.
        self._guild_cache.pop(guild_id, None)

    def invalidate_user_cache(self, user_id: int) -> None:
        self._user_pref_cache.pop(user_id, None)

    async def _load_user_pref(self, db_pool: asyncpg.Pool, user_id: int) -> dict[str, Any] | None:
        if user_id in self._user_pref_cache:
            return self._user_pref_cache[user_id]
        
        query = """
            SELECT language, prefer_own_lang
            FROM user_language_preferences
            WHERE user_id = $1
        """

        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(query, user_id)
        if not row:
            return None

        pref = {
            "language": row["language"],
            "prefer_own_lang": bool(row["prefer_own_lang"]),
        }
        self._user_pref_cache[user_id] = pref
        return pref

    async def _load_guild_data(self, db_pool: asyncpg.Pool, guild_id: int) -> dict[str, Any]:
        query_guild = """
            SELECT language, iso_language
            FROM guilds
            WHERE guild_id = $1
        """

        query_overrides = """
            SELECT language, translation_key, translation_value
            FROM guild_translations
            WHERE guild_id = $1
        """

        async with db_pool.acquire() as conn:
            guild_row = await conn.fetchrow(query_guild, guild_id)
            override_rows = await conn.fetch(query_overrides, guild_id)

        if guild_row:
            guild_lang = guild_row["language"] or self.default_language
            iso_lang = guild_row["iso_language"] or self.default_language
        else:
            guild_lang = self.default_language
            iso_lang = self.default_language
        
        overrides_by_lang: dict[str, dict[str, str]] = {}
        for row in override_rows:
            lang = row["language"]
            key = row["translation_key"]
            value = row["translation_value"]
            overrides_by_lang.setdefault(lang, {})[key] = value

        data = {
            "lang": guild_lang,
            "iso_lang": iso_lang,
            "overrides": overrides_by_lang,
        }
        self._guild_cache[guild_id] = data
        return data

    async def get(
        self,
        key: str,
        db_pool: asyncpg.Pool | None = None,
        guild_id: int | None = None,
        user_id: int | None = None,
        is_dm: bool = False,
        **fmt: Any,
    ) -> str: # Main method, downloads translations from fallback chain
        effective_lang = self.default_language
        effective_iso = self.default_language
        overrides: dict[str, dict[str, str]] = {}
        
        #Load guild context if available
        if db_pool is not None and guild_id is not None:
            if guild_id not in self._guild_cache:
                await self._load_guild_data(db_pool, guild_id)

            guild_data = self._guild_cache[guild_id]
            effective_lang = guild_data["lang"]
            effective_iso = guild_data["iso_lang"]
            overrides = guild_data["overrides"]
        
        # Resolving optional user preferences
        user_pref = None
        if db_pool and user_id is not None:
            user_pref = await self._load_user_pref(db_pool, user_id)

        if is_dm:
            if user_pref:
                effective_lang = user_pref["language"]
                effective_iso = user_pref["language"]
        else:
            if user_pref and user_pref["prefer_own_lang"]:
                effective_lang = user_pref["language"]
                #ISO is staying guild one, so fallback will be for guild
        
        # 1) Guild override for effective language
        value = overrides.get(effective_lang, {}).get(key)
        # 2) Base JSON for effective language
        if value is None:
            value = self._base.get(effective_lang, {}).get(key)
        # 3) Base JSON for guild iso language
        if value is None:
            value = self._base.get(effective_iso, {}).get(key)
        # 4) Base JSON for global default language (en)
        if value is None:
            value = self._base.get(self.default_language, {}).get(key)
        # 5) Fallback to key itself if nothing found
        if value is None:
            value = key

        if fmt:
            try:
                return value.format(**fmt)
            except KeyError as exc:
                log.warning("Missing placeholder %s for translation key '%s'", exc, key)
                return value
            except Exception as exc:
                log.warning("Failed formatting key '%s': %s", key, exc)
                return value
        return value