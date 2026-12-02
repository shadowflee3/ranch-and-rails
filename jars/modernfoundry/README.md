# Modern Foundry 4.1.8 (built for Ranch & Rails)

Modern Foundry is an unofficial, independent NeoForge 1.21.1 port of Tinkers' Construct by Modern Mods
(https://github.com/Modern-Mods/ModernFoundry). Tinkers' Construct is by SlimeKnights. MIT license: see LICENSE.

This jar was built unchanged from the upstream release tag **v4.1.8** (commit 409de0199090295f888957396c94b339a3d7bb88), because 4.1.8 is not
published on Modrinth or CurseForge and 4.1.6 (the newest published build) lacks fixes for Crafting Station item
duplication, smeltery saving, and multi-block tools not firing BreakEvent (GriefLogger / claim protection).

- Built: 2026-12-02 with `./gradlew build` (Java 21, NeoForge 21.1.240), upstream tests: 195 passed, 0 failed.
- Only change to the build environment: Maven Central fetched from repo1.maven.org (rate limit), no source changes.
- Requires Hilt 1.13 or newer (installed separately from Modrinth).
- sha1 659738073979a86fa5d1a2093fc16098af3b59e0
